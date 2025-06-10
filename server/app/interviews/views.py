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
from rest_framework.parsers   import MultiPartParser, FormParser, FileUploadParser
from groq import Groq, APIError, APITimeoutError
from pydub import AudioSegment
import tensorflow as tf
import librosa
import numpy as np
import pickle
import cv2

logger = logging.getLogger(__name__)

# --- Emotion Analysis Setup ---
# This is a simple in-memory cache for the models to avoid reloading on every request.
MODELS = {
    "audio_emotion": None,
    "label_encoder": None,
    "video_emotion": None,
    "face_cascade": None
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

# Load models at Django startup
load_emotion_models()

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


class GroqQuestionGenerator:
    """
    Generates questions using the Groq SDK, loading the API key from Django settings.
    """
    def __init__(self):
        # This line reads the key from settings.py.
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set in settings.py")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model = "llama3-70b-8192"

    def generate_question(self, job_description, difficulty, previous_questions, **kwargs):
        previous_qs_str = "\n- ".join(previous_questions[-3:])
        prompt = f"""
        You are an expert technical interviewer. Generate the next question in JSON format.
        Job Context: {job_description[:1000]}
        Difficulty: {difficulty}
        Previously Asked Questions (do not repeat): - {previous_qs_str}
        Respond with a single key "question".
        """
        try:
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert interviewer. Respond in JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8, max_tokens=200, response_format={"type": "json_object"}
            )
            content = chat_completion.choices[0].message.content
            return json.loads(content).get("question", self._generate_fallback_question(difficulty))
        except (APIError, APITimeoutError, json.JSONDecodeError, KeyError) as e:
            logger.error(f"Groq API error during question generation: {e}")
            return self._generate_fallback_question(difficulty)

    def _generate_fallback_question(self, difficulty):
        templates = {"medium": "Describe a challenging technical problem you recently solved."}
        return templates.get(difficulty, templates["medium"])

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
            "total_questions": 15,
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
            answer_text = request.data.get('answer_text', '').strip()
            audio_file = request.FILES.get('answer_audio')
            video_frame = request.FILES.get('video_frame')
            question_index = int(request.data.get('question_index', 0))
            
            logger.debug(f"Received answer for question {question_index}: {answer_text[:50]}...")
            logger.debug(f"Audio file received: {bool(audio_file)}, Video frame received: {bool(video_frame)}")

            if not answer_text or len(answer_text) < 5:
                logger.warning("Answer too short")
                return Response({"error": "Answer is too short (minimum 5 characters)"}, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                interview = Interview.objects.get(id=interview_id, user=request.user)
            except Interview.DoesNotExist:
                logger.error(f"Interview not found: {interview_id}")
                return Response({"error": "Interview not found"}, status=status.HTTP_404_NOT_FOUND)
            
            current_question = interview.questions.filter(order=question_index).first()
            if not current_question:
                logger.error(f"Question not found at index {question_index}")
                return Response({"error": f"Question at index {question_index} not found"}, status=status.HTTP_404_NOT_FOUND)
            
            answer = Answer.objects.create(question=current_question, text=answer_text, created_at=timezone.now())
            logger.info(f"Created answer ID: {answer.id}")
            
            # --- Emotion Analysis Logic ---
            audio_emotion, video_emotion = None, None
            if audio_file:
                answer.audio.save(f"answer_{answer.id}.webm", audio_file)
                audio_emotion, audio_err = predict_audio_emotion(answer.audio)
                if audio_err:
                    logger.warning(f"Could not analyze audio emotion: {audio_err}")
            
            if video_frame:
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
                video_emotion, video_err = predict_video_emotion(answer.video_frame)
                if video_err:
                    logger.warning(f"Could not analyze video emotion: {video_err}")

            answer.audio_score = emotion_to_score(audio_emotion)
            answer.video_score = emotion_to_score(video_emotion)
            answer.save()
            logger.info(f"Answer media analysis complete. Audio Emotion: {audio_emotion}, Video Emotion: {video_emotion}")
            # --- End of Emotion Analysis Logic ---
            
            try:
                scorer = EnhancedGroqScorer()
                scoring_result = scorer.score_answer(
                    question=current_question.text, answer=answer_text,
                    job_description=interview.application.job_description, difficulty=current_question.difficulty
                )
                logger.debug(f"Scoring result: {scoring_result}")
                
                if 'overall_score' in scoring_result:
                    answer.score = scoring_result['overall_score']
                    answer.feedback = json.dumps({k: v for k, v in scoring_result.items() if k != 'answer_analysis'})
                    answer.save()
                    logger.info(f"Answer text scored: {answer.score}")
                    
                    all_answers = Answer.objects.filter(question__interview=interview, score__isnull=False)
                    if all_answers.exists():
                        avg_score = all_answers.aggregate(avg_score=models.Avg('score'))['avg_score'] or 0
                        interview.total_score = avg_score
                        interview.questions_completed = all_answers.count()
                        interview.save()
                        logger.debug(f"Updated interview score: {avg_score}")
                    
                    if question_index >= 14:
                        interview.status = 'completed'; interview.end_time = timezone.now(); interview.save()
                        logger.info("Interview completed")
                        return Response({"score": answer.score, "completed": True})
                    
                    next_question = self._generate_next_question(interview, scoring_result, question_index)
                    return Response({
                        "score": answer.score,
                        "feedback": scoring_result.get('reason', ''),
                        "next_question": next_question,
                        "completed": False
                    })
                else:
                    logger.error(f"Scoring failed: {scoring_result}")
                    return Response({"error": "Failed to score the answer."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
            except Exception as scoring_error:
                logger.exception(f"Scoring service failed: {str(scoring_error)}")
                return Response({"error": "Scoring service unavailable. Your answer has been saved."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except Exception as e:
            logger.exception(f"Answer submission error: {str(e)}")
            return Response({"error": "An internal server error occurred."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _generate_next_question(self, interview, scoring_result, current_index):
        try:
            previous_scores = list(Answer.objects.filter(question__interview=interview, score__isnull=False).order_by('question__order').values_list('score', flat=True))
            
            if not previous_scores: difficulty = "medium"
            else:
                avg_recent = sum(previous_scores[-3:]) / len(previous_scores[-3:])
                if avg_recent >= 8: difficulty = "hard"
                elif avg_recent >= 5: difficulty = "medium"
                else: difficulty = "easy"
            
            previous_questions = list(interview.questions.values_list('text', flat=True))
            generator = GroqQuestionGenerator()
            question_text = generator.generate_question(
                job_description=interview.application.job_description,
                difficulty=difficulty, previous_questions=previous_questions, previous_scores=previous_scores
            )
            
            if not question_text or len(question_text) < 10: raise ValueError("Generated question is invalid")
                
            order = current_index + 1
            question = Question.objects.create(
                interview=interview, text=question_text, difficulty=difficulty, order=order, is_predefined=False
            )
            return QuestionSerializer(question).data
            
        except Exception as e:
            logger.exception(f"Question generation failed: {str(e)}")
            order = current_index + 1
            fallback_text = "Describe a challenging situation you faced at work and how you handled it."
            question = Question.objects.create(
                interview=interview, text=fallback_text, difficulty="medium", order=order, is_predefined=False
            )
            return QuestionSerializer(question).data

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