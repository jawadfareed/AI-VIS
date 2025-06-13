import logging
import os
import json
import tempfile
from io import BytesIO
import pickle
import numpy as np
import librosa
from pydub import AudioSegment

# 0 = all logs, 1 = filter out INFO, 2 = filter out INFO & WARNING, 3 = filter out INFO/WARNING/ERROR
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

# disable oneDNN custom ops if you want to force TensorFlow to use its default kernels
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import tensorflow as tf
from tensorflow.keras.utils import load_img, img_to_array
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch
import cv2

import azure.cognitiveservices.speech as speechsdk
from azure.cognitiveservices.speech import SpeechConfig, SpeechSynthesizer

from django.conf import settings
from django.utils import timezone
from django.http import HttpResponse
from django.db import models

from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.views import APIView
import time
from .models import Interview, Question, Answer
from .serializers import InterviewSerializer, QuestionSerializer, AnswerSerializer
from interview_applications.models import Application
from groq import Groq, APIError, APITimeoutError

logger = logging.getLogger(__name__)

# In-memory caches
MODELS = {
    "audio_emotion": None,
    "label_encoder": None,
    "face_emotion_model": None,
    "face_label_encoder": None,
    "llm_model": None,
    "llm_tokenizer": None
}

# Audio-emotion constants
TARGET_SR   = 22050
N_MFCC      = 40
MAX_PAD_LEN = 173
AUDIO_LABELS = {
    0: "Neutral", 1: "Calm", 2: "Happy", 3: "Sad",
    4: "Angry", 5: "Fearful", 6: "Disgust", 7: "Surprised"
}

# Video-emotion labels
VIDEO_LABELS = {
    0: "Angry", 1: "Disgust", 2: "Fear",
    3: "Happy", 4: "Sad", 5: "Surprise", 6: "Neutral"
}


def load_llm_model():
    """Load Llama3 model & tokenizer once."""
    if MODELS["llm_model"] is None or MODELS["llm_tokenizer"] is None:
        login(token=settings.HF_TOKEN)
        model_id = "meta-llama/Llama-3.1-8B"
        MODELS["llm_tokenizer"] = AutoTokenizer.from_pretrained(model_id)
        MODELS["llm_model"]     = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=torch.float16,
            device_map="auto",
            attn_implementation="sdpa"
        )
        logger.info("Loaded Llama-3.1-8B for question generation.")

def extract_feature(data, sr, mfcc=True, chroma=False, mel=False):
    """
    exactly the same helper you used in your notebook to build X.npy
    returns a 1-D numpy array of features
    """
    features = np.array([])
    if mfcc:
        mfccs = librosa.feature.mfcc(y=data, sr=sr, n_mfcc=N_MFCC)
        mfccs = np.mean(mfccs.T, axis=0)
        features = np.hstack((features, mfccs))
    # if you trained with chroma or mel, re-add those here exactly as in your Run.ipynb
    return features


def predict_audio_emotion(uploaded_file):
    """
    Predict emotion from incoming .webm using your SER.h5 + label_encoder.pkl.
    """
    try:
        # 1) lazy-load the model & encoder once
        if MODELS["audio_emotion"] is None:
            ser_path = os.path.join(settings.BASE_DIR,
                                    "models","SER","SER.h5")
            enc_path = os.path.join(settings.BASE_DIR,
                                    "models","SER","label_encoder.pkl")
            MODELS["audio_emotion"] = tf.keras.models.load_model(ser_path)
            with open(enc_path, "rb") as f:
                MODELS["label_encoder"] = pickle.load(f)
            logger.info("✅ Loaded SER.h5 & label_encoder.pkl")

        model = MODELS["audio_emotion"]
        expected_len = model.input_shape[1]  # e.g. 2816

        # —2) write upload to .webm & convert to wav—
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
            for chunk in uploaded_file.chunks():
                tmp.write(chunk)
            webm_path = tmp.name

        audio = AudioSegment.from_file(webm_path)
        os.remove(webm_path)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name
            audio.export(wav_path, format="wav")

        # —3) load + compute MFCC matrix—
        y, sr = librosa.load(wav_path, sr=TARGET_SR)
        os.remove(wav_path)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=N_MFCC)  # shape: (40, T)

        # —4) flatten & pad/truncate to expected length—
        flat = mfcc.flatten()  # length = 40 * T
        if flat.size < expected_len:
            flat = np.pad(flat, (0, expected_len - flat.size), mode="constant")
        else:
            flat = flat[:expected_len]

        # —5) reshape into (1, expected_len, 1) & predict—
        x = flat.reshape(1, expected_len, 1).astype("float32")
        preds = model.predict(x)[0]
        idx   = int(np.argmax(preds))
        label = MODELS["label_encoder"].inverse_transform([idx])[0]
        conf  = float(preds[idx])
        return label, conf

    except Exception as e:
        logger.error(f"Audio emotion prediction failed: {e}")
        return None, 0.0


def load_facial_model():
    """Lazy-load the FER model and its label encoder, with file checks."""
    if MODELS["face_emotion_model"] is None:
        # build paths
        model_path = os.path.join(settings.BASE_DIR, "models", "FER", "emotiondetector.h5")
        enc_path   = os.path.join(settings.BASE_DIR, "models", "FER", "label_encoder.pkl")

        # 1) existence
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"No FER model found at {model_path}")
        if not os.path.isfile(enc_path):
            raise FileNotFoundError(f"No label-encoder found at {enc_path}")

        # 2) non-empty
        if os.path.getsize(enc_path) == 0:
            raise ValueError(f"Label-encoder pickle at {enc_path} is empty — re‐export it from your training script")

        # 3) load
        MODELS["face_emotion_model"] = tf.keras.models.load_model(model_path)
        with open(enc_path, "rb") as f:
            MODELS["face_label_encoder"] = pickle.load(f)

        logger.info("✅ Loaded FER.h5 & label_encoder.pkl")


def predict_facial_emotion(video_frame_file):
    """
    Predict emotion from a single uploaded frame image
    using your FER.h5 + label_encoder.pkl.
    """
    try:
        load_facial_model()
        model       = MODELS["face_emotion_model"]
        label_enc   = MODELS["face_label_encoder"]
        target_size = (48, 48)

        # 1) write incoming upload to a temp JPEG
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            for chunk in video_frame_file.chunks():
                tmp.write(chunk)
            img_path = tmp.name

        # 2) Read via OpenCV (so we can detect / crop if you wish)
        img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
        os.remove(img_path)

        # (optional) run a face detector to crop the face box here…
        # e.g.
        # faces = face_cascade.detectMultiScale(img, ...)
        # if faces: x,y,w,h = faces[0]; img = img[y:y+h, x:x+w]

        # 3) Resize & normalize
        img = cv2.resize(img, target_size)
        img = img.astype("float32") / 255.0
        img = np.expand_dims(img, axis=(0, -1))  # shape (1,48,48,1)

        # 4) Predict
        preds = model.predict(img)[0]
        idx   = int(np.argmax(preds))
        label = label_enc.inverse_transform([idx])[0]
        conf  = float(preds[idx])

        return label, conf

    except Exception as e:
        logger.error(f"Facial emotion prediction failed: {e}")
        return None, 0.0

SCORE_MAP = {
    "neutral": 9,
    "calm":    10,
    "happy":   10,
    "surprise":7,
    "sad":     5,
    "fear":    4,
    "angry":   6,
    "disgust": 5
}

def emotion_to_score(label):
    return SCORE_MAP.get(label.lower(), 5)

class GroqAnswerScorer:
    """Very simple Groq‐based answer scorer: returns a float 0–10."""
    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model  = "llama3-70b-8192"

    def score_answer(self, question: str, answer: str) -> float:
        scoring_prompt = (
            "Evaluate the relevance and correctness of the following answer to the given question.\n\n"
            f"Question: {question}\n"
            f"Answer: {answer}\n\n"
            "Provide a score between 0 and 10 (10 being highly relevant and correct). "
            "Respond only with the number, no explanation."
        )

        try:
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert evaluator that scores answers to questions."},
                    {"role": "user",   "content": scoring_prompt}
                ],
                temperature=0.0,
                max_tokens=5
            )
            raw = chat_completion.choices[0].message.content.strip()
            logger.info(f"Groq scoring result: {raw!r}")  # log the raw string
            return float(raw)
        except ValueError:
            logger.error(f"Invalid score received from Groq: {raw!r}, defaulting to 5.0")
            return 5.0
        except Exception as e:
            # use a plain ASCII hyphen here so the Windows console won't choke
            logger.error(f"Groq answer-scoring failed ({e}), falling back to 5.0")
            return 5.0
        
class GroqQuestionGenerator:
    """Generate interview questions using Groq LLaMA model."""
    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model  = "llama3-70b-8192"

    def generate_question(self, job_title: str, job_description: str, difficulty: str, previous_questions=None) -> str:
        prompt = (
            f"You are a technical interviewer for the role of '{job_title}'.\n"
            f"Job Description: {job_description[:300]}\n"
            f"Difficulty: {difficulty.capitalize()}\n\n"
            f"Generate one clear and concise technical interview question for this role. "
            f"Do not repeat previous questions if any.\n"
            "Return only the question, do not include numbering or greetings."
        )
        logger.info("Question generation is about to start")
        try:
            chat_completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that creates interview questions."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=100
            )
            return chat_completion.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"Groq question generation failed: {e}")
            return "Describe a challenge you’ve faced in a previous role and how you handled it."

class LLMQuestionGenerator:
    """Generate one question with Llama-3.1-8B, fallback on error."""
    def __init__(self):
        load_llm_model()
        self.tokenizer = MODELS["llm_tokenizer"]
        self.model     = MODELS["llm_model"]

    def generate_question(self, job_title, job_description, difficulty, previous_questions):
        prompt = (
            "<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n"
            "You are a technical interviewer. Generate a single numbered question.\n"
            f"Role: {job_title}\nDesc: {job_description[:300]}\nDiff: {difficulty}\n\n"
            "Return only “1. …”\n<|eot_id|>\n"
            "<|start_header_id|>assistant<|end_header_id|>\n1. "
        )
        try:
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
            out    = self.model.generate(
                **inputs, max_new_tokens=200,
                temperature=0.7, top_p=0.9, do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id
            )
            text = self.tokenizer.decode(out[0], skip_special_tokens=True)
            for line in text.splitlines():
                if line.strip().startswith("1."):
                    return line.strip()[2:].strip()
            return text.split("1.",1)[-1].splitlines()[0].strip()
        except Exception as e:
            logger.error(f"Llama generation failed: {e}")
            return "Tell me about your experience with the key technologies."


class EnhancedSpeechService:
    """Azure-based speech→text"""
    def __init__(self):
        cfg = SpeechConfig(
            subscription=settings.AZURE_SPEECH_KEY,
            region=settings.AZURE_SPEECH_REGION
        )
        cfg.speech_recognition_language = "en-US"
        cfg.request_word_level_timestamps()
        cfg.enable_dictation()
        self.cfg = cfg

    def _to_wav(self, data):
        audio = AudioSegment.from_file(BytesIO(data), format="webm")
        tf_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        audio.export(tf_wav.name, format="wav", parameters=["-ar","16000"])
        return tf_wav.name

    def safe_remove_file(self, path, max_retries=5, delay=0.2):
            """Safely remove a file on Windows by retrying if it’s locked."""
            for i in range(max_retries):
                try:
                    if os.path.exists(path):
                        os.remove(path)
                    return
                except PermissionError:
                    time.sleep(delay)
                except Exception as e:
                    logger.warning(f"Could not remove {path}: {e}")
                    return
    
    def speech_to_text(self, audio_file):
        data = audio_file.read()
        wav  = self._to_wav(data)
        try:
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.cfg,
                audio_config=speechsdk.audio.AudioConfig(filename=wav)
            )
            res = recognizer.recognize_once()
            if res.reason == speechsdk.ResultReason.RecognizedSpeech:
                return {"text": res.text}
            return {"text": ""}
        finally:
            self.safe_remove_file(wav)

class InterviewViewSet(viewsets.ModelViewSet):
    queryset = Interview.objects.all()
    serializer_class = InterviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @action(detail=False, methods=["post"])
    def start(self, request):
        app_id = request.data.get("application_id")
        try:
            app = Application.objects.get(id=app_id, user=request.user)
        except Application.DoesNotExist:
            return Response({"error":"Application not found"}, status=404)

        interview = Interview.objects.create(
            user=request.user, application=app, status="in_progress"
        )
        predefined = [
            {"text":"Please introduce yourself...", "difficulty":"easy", "order":0},
            {"text":"What interests you most...",  "difficulty":"easy", "order":1}
        ]
        qs = []
        for q in predefined:
            qs.append(Question.objects.create(
                interview=interview, **q
            ))
        serializer = QuestionSerializer(qs, many=True)
        return Response({
            "interview_id": str(interview.id),
            "questions": serializer.data,
            "total_questions": 4,
            "current_question": 0
        }, status=201)


class TextToSpeechView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = request.data.get("text","")
        if not text:
            return Response({"error":"Text required"}, status=400)
        cfg = SpeechConfig(
            subscription=settings.AZURE_SPEECH_KEY,
            region=settings.AZURE_SPEECH_REGION
        )
        cfg.set_speech_synthesis_output_format(
            speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3
        )
        synth = SpeechSynthesizer(speech_config=cfg, audio_config=None)
        result = synth.speak_text_async(text).get()
        if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
            return HttpResponse(result.audio_data, content_type="audio/mpeg")
        return Response({"error":"TTS failed"}, status=500)


class SpeechToTextView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes   = [MultiPartParser, FormParser]

    def post(self, request):
        audio = request.FILES.get("audio")
        if not audio:
            return Response({"error":"No audio"}, status=400)
        service = EnhancedSpeechService()
        res = service.speech_to_text(audio)
        return Response(res)


class SubmitAnswerView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes   = [MultiPartParser, FormParser]

    def post(self, request, interview_id):
        logger.info(f"SubmitAnswerView started for interview {interview_id}")
        try:
            # 1) Pull in data
            answer_text    = request.data.get("answer_text", "").strip()
            audio_file     = request.FILES.get("answer_audio")
            video_frame    = request.FILES.get("video_frame")
            question_index = int(request.data.get("question_index", 0))

            if len(answer_text) < 5:
                return Response(
                    {"error": "Answer must be at least 5 characters"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # 2) Load Interview and Question
            interview = Interview.objects.get(id=interview_id, user=request.user)
            current_q = interview.questions.filter(order=question_index).first()
            if current_q is None:
                return Response(
                    {"error": f"Question #{question_index} not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            job_title = interview.application.job.title
            job_desc  = interview.application.job.description

            # 3) Create Answer record
            answer = Answer.objects.create(
                question=current_q,
                text=answer_text
            )

            if audio_file:
                # 1) score it from the raw upload blob
                label, conf = predict_audio_emotion(audio_file)
                answer.audio_score = emotion_to_score(label)
                logger.info(f"audio score {answer.audio_score}")
                # 2) now save the actual file in your Answer.audio field
                answer.audio.save(f"audio_{answer.id}.webm", audio_file)

            if video_frame:
                # 1) score before saving
                label, conf = predict_facial_emotion(video_frame)
                if label:
                    answer.video_score = emotion_to_score(label)
                    logger.info(f"Facial emotion: {label} (score: {answer.video_score})")
                else:
                    answer.video_score = 0.0
                    logger.info(f"Facial emotion (score: {answer.video_score})")

                # 2) now save the frame on disk
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
                
            answer.save()

            # 5) Score answer with simple GroqAnswerScorer → single float
            answer_scorer = GroqAnswerScorer()
            try:
                numeric_score = answer_scorer.score_answer(
                    question = current_q.text,
                    answer   = answer_text
                )
            except Exception:
                numeric_score = 5.0
            answer.score = numeric_score
            answer.save()

            # 6) Update Interview aggregates
            all_ans = Answer.objects.filter(
                question__interview=interview,
                score__isnull=False
            )
            interview.total_score         = all_ans.aggregate(avg=models.Avg("score"))["avg"] or 0
            interview.questions_completed = all_ans.count()

            # 7) Completion check (12 questions: indexes 0–11)
            if question_index >= 3:
                interview.status   = "completed"
                interview.end_time = timezone.now()
                interview.save()
                return Response({"completed": True})

            # 8) Determine next question
            PREDEF_COUNT = 2
            if question_index < PREDEF_COUNT - 1:
                # still have a predefined question
                nxt = interview.questions.get(order=question_index + 1)
                next_data = {"text": nxt.text, "difficulty": nxt.difficulty}
            else:
                # AI‐generated question via Groq
                is_first_ai = (question_index == PREDEF_COUNT - 1)
                diff = "easy" if is_first_ai else self._adjust_difficulty(answer.score)

                gen = GroqQuestionGenerator()
                try:
                    txt = gen.generate_question(
                        job_title=job_title,
                        job_description=job_desc,
                        difficulty=diff,
                        previous_questions=[
                            q.text for q in interview.questions.order_by("order")
                        ]
                    )
                except Exception:
                    logger.exception("Groq question generation failed, falling back")
                    fallback_map = {
                        "easy":   "Tell me about your experience with the main technologies required for this role.",
                        "medium": "Describe a challenging technical problem you solved and your approach.",
                        "hard":   "How would you design a scalable solution for a high-traffic application?"
                    }
                    txt = fallback_map[diff]

                q = Question.objects.create(
                    interview=interview,
                    text=txt,
                    difficulty=diff,
                    is_predefined=False,
                    order=question_index + 1
                )
                next_data = {"text": q.text, "difficulty": q.difficulty}

            # 9) Persist and respond
            interview.status = "in_progress"
            interview.save()
            return Response({
                "score": answer.score,
                "next_question": next_data,
                "completed": False
            })

        except Interview.DoesNotExist:
            return Response({"error": "Interview not found"},
                            status=status.HTTP_404_NOT_FOUND)
        except Exception:
            logger.exception("Unhandled error in SubmitAnswerView")
            return Response({"error": "Internal server error"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _adjust_difficulty(self, score: float) -> str:
        if score >= 8:
            return "hard"
        if score >= 5:
            return "medium"
        return "easy"

class InterviewResultView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, interview_id):
        try:
            interview = Interview.objects.get(id=interview_id, user=request.user)
            answers   = Answer.objects.filter(
                question__interview=interview
            ).select_related("question").order_by("question__order")

            result = {
                "interview_id": str(interview.id),
                "total_score": interview.total_score or 0,
                "status": interview.status,
                "duration": (
                    (interview.end_time - interview.start_time).total_seconds() / 60
                    if interview.end_time else 0
                ),
                "questions_data": []
            }

            for ans in answers:
                fb = {}
                try:
                    fb = json.loads(ans.feedback or "{}")
                except:
                    pass
                result["questions_data"].append({
                    "question": ans.question.text,
                    "answer": ans.text,
                    "score": ans.score or 0,
                    "audio_score": ans.audio_score or 0,
                    "video_score": ans.video_score or 0,
                    "detailed_scores": fb.get("detailed_scores", {}),
                    "strengths": fb.get("strengths", []),
                    "weaknesses": fb.get("weaknesses", []),
                    "suggestions": fb.get("suggestions", []),
                    "difficulty": ans.question.difficulty
                })

            return Response(result)

        except Interview.DoesNotExist:
            return Response({"error":"Interview not found"}, status=404)
        except Exception as e:
            logger.error(f"Error in InterviewResultView: {e}")
            return Response({"error":"Failed to retrieve results"}, status=500)
