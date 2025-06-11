# interviews/views.py
import logging
import os
import json
import subprocess
import tempfile
import requests
import azure.cognitiveservices.speech as speechsdk
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Interview, Question, Answer
from .serializers import InterviewSerializer, QuestionSerializer, AnswerSerializer
from interview_applications.models import Application
from azure.cognitiveservices.speech import SpeechConfig, SpeechSynthesizer
import io
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import time
import re
from django.db import models
from rest_framework.parsers import MultiPartParser, FormParser, FileUploadParser
from groq import Groq, APIError, APITimeoutError
from pydub import AudioSegment
import tensorflow as tf
import librosa
import numpy as np
import pickle
import cv2
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch

logger = logging.getLogger(__name__)
# --- Emotion Analysis Setup ---
# This is a simple in-memory cache for the models to avoid reloading on every request.
MODELS = {
    "audio_emotion": None,
    "label_encoder": None,
    "video_emotion": None,
    "face_cascade": None,
    "llama_model": None,
    "llama_tokenizer": None
}

def load_emotion_models():
    """Loads all emotion detection models if they haven't been loaded yet."""
    if MODELS["audio_emotion"] is None:
        try:
            # Assumes SER.h5 and label_encoder.pkl are in the project's root directory
            MODELS["audio_emotion"] = tf.keras.models.load_model("SER.h5")
            with open('label_encoder.pkl', 'rb') as f:
                MODELS["label_encoder"] = pickle.load(f)
            logger.info("Successfully loaded audio emotion model and label encoder.")
        except Exception as e:
            logger.error(f"Could not load audio emotion model: {e}")

    if MODELS["video_emotion"] is None:
        try:
            # Assumes emotiondetector.json and .h5 are in the project's root directory
            with open("emotiondetector.json", 'r') as json_file:
                model_json = json_file.read()
            MODELS["video_emotion"] = tf.keras.models.model_from_json(model_json)
            MODELS["video_emotion"].load_weights("emotiondetector.h5")
            haar_file = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            MODELS["face_cascade"] = cv2.CascadeClassifier(haar_file)
            logger.info("Successfully loaded video emotion model and Haar cascade.")
        except Exception as e:
            logger.error(f"Could not load video emotion model: {e}")

def load_llama_model():
    """Load Llama3 model and tokenizer"""
    if MODELS["llama_model"] is None or MODELS["llama_tokenizer"] is None:
        try:
            # Login to Hugging Face
            login(token=settings.HUGGINGFACE_TOKEN)
            
            model_id = "meta-llama/Llama-3.1-8B"
            MODELS["llama_tokenizer"] = AutoTokenizer.from_pretrained(model_id)
            MODELS["llama_model"] = AutoModelForCausalLM.from_pretrained(
                model_id,
                torch_dtype=torch.float16,
                device_map="auto",
                attn_implementation="sdpa"
            )
            logger.info("Successfully loaded Llama3 model and tokenizer.")
        except Exception as e:
            logger.error(f"Could not load Llama3 model: {e}")

# Load models at Django startup
load_emotion_models()
load_llama_model()

def extract_audio_feature(data, sr, **kwargs):
    """
    Extracts features from audio data. This should match the feature
    extraction process used to train the SER model.
    """
    mfcc = kwargs.get("mfcc")
    chroma = kwargs.get("chroma")
    mel = kwargs.get("mel")
    result = np.array([])
    if mfcc:
        mfccs = np.mean(librosa.feature.mfcc(y=data, sr=sr, n_mfcc=40).T, axis=0)
        result = np.hstack((result, mfccs))
    if chroma:
        chroma_feat = np.mean(librosa.feature.chroma_stft(y=data, sr=sr).T,axis=0)
        result = np.hstack((result, chroma_feat))
    if mel:
        mel_feat = np.mean(librosa.feature.melspectrogram(y=data, sr=sr).T,axis=0)
        result = np.hstack((result, mel_feat))
    return result

def predict_audio_emotion(audio_file):
    """Predicts emotion from an audio file."""
    if MODELS["audio_emotion"] is None or MODELS["label_encoder"] is None:
        return None, "Audio model not loaded"

    try:
        # Use a temporary file to work with librosa
        with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
            for chunk in audio_file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        # Librosa needs ffmpeg to be installed to read webm
        data, sr = librosa.load(tmp_path, sr=22050)
        os.remove(tmp_path)

        feature = extract_audio_feature(data, sr, mfcc=True, chroma=True, mel=True)
        
        # Reshape for model input
        feature = np.expand_dims(feature, axis=0)
        feature = np.expand_dims(feature, axis=2)

        prediction = MODELS["audio_emotion"].predict(feature)
        predicted_class = np.argmax(prediction, axis=1)[0]
        emotion = MODELS["label_encoder"].inverse_transform([predicted_class])[0]
        return emotion, None
    except Exception as e:
        logger.error(f"Audio emotion prediction failed: {e}")
        return None, str(e)


def predict_video_emotion(video_frame_file):
    """Predicts emotion from a video frame (image file)."""
    if MODELS["video_emotion"] is None or MODELS["face_cascade"] is None:
        return None, "Video model not loaded"

    try:
        image_data = video_frame_file.read()
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        gray_image = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = MODELS["face_cascade"].detectMultiScale(gray_image, 1.3, 5)

        if len(faces) == 0:
            return "no_face_detected", None

        (p, q, r, s) = faces[0]
        face_image = gray_image[q:q + s, p:p + r]
        face_image_resized = cv2.resize(face_image, (48, 48))

        feature = np.array(face_image_resized)
        feature = feature.reshape(1, 48, 48, 1)
        feature = feature / 255.0

        predictions = MODELS["video_emotion"].predict(feature)
        labels = {0: 'angry', 1: 'disgust', 2: 'fear', 3: 'happy', 4: 'neutral', 5: 'sad', 6: 'surprise'}
        prediction_label = labels[predictions.argmax()]

        return prediction_label, None
    except Exception as e:
        logger.error(f"Video emotion prediction failed: {e}")
        return None, str(e)

def emotion_to_score(emotion):
    """Converts an emotion label to a numerical score between 0 and 10."""
    if not emotion:
        return None
    score_map = {
        'happy': 9, 'neutral': 8, 'surprise': 7,
        'sad': 4, 'fear': 3, 'angry': 2, 'disgust': 1,
        'no_face_detected': 5
    }
    return score_map.get(emotion.lower(), 5)

class EnhancedGroqScorer:
    """
    Scores answers using the Groq SDK, loading the API key from Django settings.
    """
    def __init__(self):
        # This line reads the key from settings.py. It's why Step 1 is crucial.
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set in settings.py")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model = "llama3-70b-8192"

    def score_answer(self, question, answer, job_description="", difficulty="medium"):
        if not answer or len(answer.strip()) < 5:
            return {"overall_score": 0, "reason": "Answer is too short."}

        prompt = f"""
        You are an expert technical interviewer. Evaluate the candidate's response in a strict JSON format.

        Job Context: {job_description[:500] if job_description else "General position"}
        Question: "{question}"
        Answer: "{answer}"

        The JSON object must contain these keys: "overall_score" (0-10), "detailed_scores" (relevance, completeness, clarity, technical_depth), "strengths" (list), "weaknesses" (list), "suggestions" (list), "reason" (string).
        """
        try:
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a fair technical hiring expert. Your response must be in JSON format."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1024,
                response_format={"type": "json_object"}
            )
            content = chat_completion.choices[0].message.content
            return json.loads(content)
        except (APIError, APITimeoutError) as e:
            logger.error(f"Groq API error during scoring: {e}")
            return self._fallback_scoring(answer)
        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse Groq's scoring response: {e}")
            return self._fallback_scoring(answer)

    def _fallback_scoring(self, answer):
        """Fallback scoring when the Groq API fails."""
        score = 5 if len(answer.split()) > 10 else 2
        return {
            "overall_score": score,
            "detailed_scores": {"relevance": score, "completeness": score, "clarity": score, "technical_depth": score},
            "strengths": ["Answer was recorded."], "weaknesses": ["Automated scoring was unavailable."],
            "suggestions": ["Please proceed."], "reason": "Fallback scoring used due to API error."
        }


class LlamaQuestionGenerator:
    """
    Generates one question using Hugging Face Llama-3.1-8B.
    Falls back only if the generation call itself errors.
    """
    def __init__(self):
        # ensure logged in & model loaded exactly once
        if MODELS["llama_model"] is None or MODELS["llama_tokenizer"] is None:
            login(token=settings.HF_TOKEN)
            model_id = "meta-llama/Llama-3.1-8B"
            MODELS["llama_tokenizer"] = AutoTokenizer.from_pretrained(model_id)
            MODELS["llama_model"]     = AutoModelForCausalLM.from_pretrained(
                model_id,
                torch_dtype=torch.float16,
                device_map="auto",
                attn_implementation="sdpa"
            )
            logger.info("Loaded Llama-3.1-8B for question generation.")

        self.tokenizer = MODELS["llama_tokenizer"]
        self.model     = MODELS["llama_model"]

    def generate_question(self, job_title: str, job_description: str,
                          difficulty: str, previous_questions: list) -> str:
        """
        Returns a single generated question string.
        """
        # Build the numbered prompt exactly like your reference code
        prompt = (
            "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n"
            "You are a technical interviewer. Generate a specific interview question for the following role.\n"
            f"Role: {job_title}\n"
            f"Description: {job_description[:500]}\n"
            f"Difficulty: {difficulty}\n\n"
            "Return ONLY the question, prefixed with “1.” and no other text.\n"
            "<|eot_id|>\n"
            "<|start_header_id|>assistant<|end_header_id|>\n"
            "1. "
        )

        try:
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=200,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                num_return_sequences=1,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )
            generated = self.tokenizer.decode(outputs[0], skip_special_tokens=True)

            # Extract the “1. …” line
            for line in generated.splitlines():
                if line.strip().startswith("1."):
                    return line.strip()[2:].strip()
            # If nothing matched, return everything after “1.”
            if "1." in generated:
                return generated.split("1.",1)[1].splitlines()[0].strip()

            raise ValueError("Could not parse generated question.")

        except Exception as e:
            logger.exception(f"Llama3 generation failed: {e}")
            # final fallback if the model call itself throws:
            return "Tell me about your experience with the key technologies mentioned."

class EnhancedSpeechService:
    def __init__(self):
        self.speech_config = speechsdk.SpeechConfig(
            subscription=settings.AZURE_SPEECH_KEY,
            region=settings.AZURE_SPEECH_REGION
        )
        self.speech_config.speech_recognition_language = "en-US"
        self.speech_config.request_word_level_timestamps()
        self.speech_config.enable_dictation()

    def _convert_webm_to_wav(self, webm_file_data):
        """
        Converts webm audio data (from blob) to wav format in-memory.
        Returns the path to a temporary WAV file.
        """
        try:
            webm_audio = AudioSegment.from_file(io.BytesIO(webm_file_data), format="webm")
            temp_wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            webm_audio.export(temp_wav_file.name, format="wav", parameters=["-ar", "16000"])
            return temp_wav_file.name
        except Exception as e:
            logger.error(f"Failed to convert webm to wav: {e}")
            raise e

    def speech_to_text_enhanced(self, audio_file):
        temp_wav_path = None
        try:
            audio_data = audio_file.read()
            temp_wav_path = self._convert_webm_to_wav(audio_data)
            audio_config = speechsdk.audio.AudioConfig(filename=temp_wav_path)
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            result = recognizer.recognize_once()

            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return {"text": result.text, "status": "success"}
            elif result.reason == speechsdk.ResultReason.NoMatch:
                return {"text": "", "error": "No speech could be recognized", "status": "no_speech"}
            else:
                cancellation_details = result.cancellation_details
                logger.error(f"Speech recognition canceled: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    logger.error(f"Error details: {cancellation_details.error_details}")
                return {"text": "", "error": "Speech recognition failed", "status": "error"}

        except Exception as e:
            logger.error(f"An error occurred in speech_to_text_enhanced: {e}")
            return {"text": "", "error": str(e), "status": "error"}
        finally:
            if temp_wav_path and os.path.exists(temp_wav_path):
                self.safe_remove_file(temp_wav_path)

    def safe_remove_file(self, path, max_retries=3, delay=0.1):
        """Safely remove file with retries"""
        for i in range(max_retries):
            try:
                os.remove(path)
                return
            except Exception as e:
                if i < max_retries - 1:
                    time.sleep(delay)
                else:
                    logger.warning(f"Could not remove {path}: {str(e)}")

class InterviewViewSet(viewsets.ModelViewSet):
    queryset = Interview.objects.all()
    serializer_class = InterviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Interview.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def start(self, request):
        application_id = request.data.get('application_id')
        try:
            application = Application.objects.get(id=application_id, user=request.user)
        except Application.DoesNotExist:
            return Response(
                {"error": "Application not found"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        interview = Interview.objects.create(
            user=request.user,
            application=application,
            status='in_progress'
        )
        
        predefined_questions = [
            {
                "text": "Please introduce yourself and tell me about your background.",
                "difficulty": "easy",
                "order": 0
            },
            {
                "text": "What interests you most about this position and our company?",
                "difficulty": "easy", 
                "order": 1
            }
        ]
        
        questions = []
        for q_data in predefined_questions:
            question = Question.objects.create(
                interview=interview,
                text=q_data["text"],
                difficulty=q_data["difficulty"],
                is_predefined=True,
                order=q_data["order"]
            )
            questions.append(question)
        
        return Response({
            "interview_id": str(interview.id),
            "questions": QuestionSerializer(questions, many=True).data,
            "total_questions": 12,
            "current_question": 0
        }, status=status.HTTP_201_CREATED)

class TextToSpeechView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = request.data.get('text')
        if not text:
            return Response({'error': 'Text is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            speech_config = SpeechConfig(
                subscription=settings.AZURE_SPEECH_KEY,
                region=settings.AZURE_SPEECH_REGION
            )
            speech_config.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3)
            synthesizer = SpeechSynthesizer(speech_config=speech_config, audio_config=None)
            
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                return HttpResponse(result.audio_data, content_type='audio/mpeg')
            else:
                return Response({'error': 'Speech synthesis failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except Exception as e:
            logger.error(f"TTS Error: {str(e)}")
            return Response({'error': 'Internal server error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SpeechToTextView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        audio_file = request.FILES.get('audio')
        if not audio_file:
            return Response({"error": "Missing audio file"}, status=400)
        
        if audio_file.size == 0:
            return Response({"error": "Audio file is empty"}, status=400)
        
        service = EnhancedSpeechService()
        result = service.speech_to_text_enhanced(audio_file)
        
        if result['status'] == 'success':
            return Response({"text": result['text']})
        else:
            return Response({"error": result.get('error', 'STT failed')}, status=400)

class SubmitAnswerView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, interview_id):
        logger.info(f"SubmitAnswerView started for interview {interview_id}")
        try:
            # 1) pull in the data
            answer_text    = request.data.get('answer_text', '').strip()
            audio_file     = request.FILES.get('answer_audio')
            video_frame    = request.FILES.get('video_frame')
            question_index = int(request.data.get('question_index', 0))

            if len(answer_text) < 5:
                return Response(
                    {"error": "Answer must be at least 5 characters"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 2) load the interview + question
            interview = Interview.objects.get(id=interview_id, user=request.user)
            current_q = interview.questions.filter(order=question_index).first()
            if current_q is None:
                return Response(
                    {"error": f"Question #{question_index} not found"}, 
                    status=status.HTTP_404_NOT_FOUND
                )

            # 3) save the answer record
            answer = Answer.objects.create(
                question=current_q,
                text=answer_text
            )

            # 4) attach blobs & emotion scores
            if audio_file:
                answer.audio.save(f"audio_{answer.id}.webm", audio_file)
                emo, _ = predict_audio_emotion(answer.audio)
                answer.audio_score = emotion_to_score(emo)
            if video_frame:
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
                emo, _ = predict_video_emotion(answer.video_frame)
                answer.video_score = emotion_to_score(emo)
            answer.save()

            # 5) score with Groq (with fallback)
            scorer   = EnhancedGroqScorer()
            jd       = getattr(interview.application, 'job_details', {}) or {}
            job_title = jd.get('title', '')
            job_desc  = jd.get('description', '')
            try:
                scoring = scorer.score_answer(
                    question        = current_q.text,
                    answer          = answer_text,
                    job_description = job_desc,
                    difficulty      = current_q.difficulty
                )
            except Exception:
                logger.exception("Groq scoring failed, using fallback")
                scoring = scorer._fallback_scoring(answer_text)

            answer.score    = scoring.get("overall_score", 0)
            answer.feedback = json.dumps(scoring)
            answer.save()

            # 6) update interview aggregates
            all_ans = Answer.objects.filter(
                question__interview=interview,
                score__isnull=False
            )
            interview.total_score         = all_ans.aggregate(avg=models.Avg('score'))['avg'] or 0
            interview.questions_completed = all_ans.count()

            # 7) if we've now done 12 questions (0..11), finish
            if question_index >= 11:
                interview.status   = 'completed'
                interview.end_time = timezone.now()
                interview.save()
                return Response({"completed": True})

            # 8) otherwise pick the next question
            PREDEF_COUNT = 2
            if question_index < PREDEF_COUNT - 1:
                # still have one more predefined left
                next_q = interview.questions.get(order=question_index + 1)
                next_data = {"text": next_q.text, "difficulty": next_q.difficulty}

            else:
                # for the first AI‐driven (question_index == 1) we want "easy",
                # thereafter we adjust by score
                is_first_ai = (question_index == PREDEF_COUNT - 1)
                diff = "easy" if is_first_ai else self._adjust_difficulty(scoring.get("overall_score", 0))

                gen = LlamaQuestionGenerator()
                prev_texts = list(
                    interview.questions
                    .order_by("order")
                    .values_list("text", flat=True)
                )
                try:
                    txt = gen.generate_question(
                        job_title        = job_title,
                        job_description  = job_desc,
                        difficulty       = diff,
                        previous_questions = prev_texts
                    )
                except Exception:
                    logger.exception("Llama3 failed, using fallback")
                    txt = gen._generate_fallback_question(diff)

                # persist and return
                q = Question.objects.create(
                    interview     = interview,
                    text          = txt,
                    difficulty    = diff,
                    is_predefined = False,
                    order         = question_index + 1
                )
                next_data = {"text": q.text, "difficulty": q.difficulty}

            # 9) save & reply
            interview.status = 'in_progress'
            interview.save()
            return Response({
                "score": answer.score,
                "next_question": next_data,
                "completed": False
            })

        except Interview.DoesNotExist:
            return Response(
                {"error": "Interview not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception:
            logger.exception("Unhandled error in SubmitAnswerView")
            return Response(
                {"error": "Internal server error"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _adjust_difficulty(self, score: float) -> str:
        if score >= 8:   return "hard"
        if score >= 5:   return "medium"
        return "easy"
class InterviewResultView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, interview_id):
        try:
            interview = Interview.objects.get(id=interview_id, user=request.user)
            answers = Answer.objects.filter(question__interview=interview).select_related('question').order_by('question__order')
            
            result = {
                "interview_id": str(interview.id),
                "total_score": interview.total_score or 0,
                "status": interview.status,
                "duration": (interview.end_time - interview.start_time).total_seconds() / 60 if interview.end_time else 0,
                "questions_data": [],
            }
            
            for answer in answers:
                try:
                    feedback_data = json.loads(answer.feedback) if answer.feedback else {}
                except:
                    feedback_data = {}
                
                result["questions_data"].append({
                    "question": answer.question.text,
                    "answer": answer.text,
                    "score": answer.score or 0,
                    "audio_score": answer.audio_score or 0,
                    "video_score": answer.video_score or 0,
                    "detailed_scores": feedback_data.get('detailed_scores', {}),
                    "strengths": feedback_data.get('strengths', []),
                    "weaknesses": feedback_data.get('weaknesses', []),
                    "suggestions": feedback_data.get('suggestions', []),
                    "difficulty": answer.question.difficulty
                })
            
            return Response(result)
            
        except Interview.DoesNotExist:
            return Response({"error": "Interview not found"}, status=404)
        except Exception as e:
            logger.error(f"Result retrieval error: {e}")
            return Response({"error": "Failed to retrieve results"}, status=500)