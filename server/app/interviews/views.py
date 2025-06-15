import logging
import os
import json
import tempfile
from io import BytesIO
import pickle
import numpy as np
import librosa
from pydub import AudioSegment
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"
import tensorflow as tf
from tensorflow.keras.utils import load_img, img_to_array
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch
import cv2
from django.core.files.uploadedfile import SimpleUploadedFile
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
from rest_framework.permissions import AllowAny
import time
from .models import Interview, Question, Answer, InterviewResult
from .serializers import InterviewResultSerializer, InterviewSerializer, QuestionSerializer, AnswerSerializer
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

MOUTH_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_mcs_mouth.xml"
)

FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
SMILE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_smile.xml"
)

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

    # 1) Load as grayscale
    data = video_frame_file.read()
    arr  = np.frombuffer(data, dtype=np.uint8)
    img  = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return "neutral", 0.0

    # 2) Detect face
    faces = FACE_CASCADE.detectMultiScale(img, scaleFactor=1.1, minNeighbors=5)
    if len(faces) == 0:
        return "neutral", 0.0

    # pick largest face
    x, y, w, h = max(faces, key=lambda r: r[2]*r[3])
    face = img[y:y+h, x:x+w]

    # 3) Look first for a smile
    smiles = SMILE_CASCADE.detectMultiScale(
        face, scaleFactor=1.2, minNeighbors=15, minSize=(int(w*0.2), int(h*0.1))
    )
    if len(smiles) > 0:
        # confidence = min(number of smiles detected / 3, 1.0)
        conf = min(len(smiles) / 3.0, 1.0)
        return "happy", conf

    # 4) If no smile, check for an open mouth (surprise)
    mouths = MOUTH_CASCADE.detectMultiScale(
        face, scaleFactor=1.3, minNeighbors=10, minSize=(int(w*0.3), int(h*0.2))
    )
    # only consider mouths in lower half of the face
    mouth_ars = []
    for mx, my, mw, mh in mouths:
        if my > h * 0.5:
            mouth_ars.append(mh / float(mw))

    if mouth_ars:
        max_ar = max(mouth_ars)
        # if mouth height/width ratio > 0.25, flag surprise
        if max_ar > 0.25:
            # map ratio [0.25–0.5+] to confidence [0.5–1.0]
            conf = min((max_ar - 0.25) * 2, 1.0)
            return "surprised", conf

    # 5) Default to neutral
    return "neutral", 1.0

SCORE_MAP = {
    "neutral": 9,
    "calm":    10,
    "happy":   10,
    "surprise":7,
    "sad":     8,
    "fear":    6,
    "angry":   6,
    "disgust": 7,
    "surprised":8,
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

class EnhancedLLMQuestionGenerator:
    """Use Phi-2 model (offline) to generate progressively harder questions."""
    def __init__(self):
        model_id = "microsoft/phi-2"
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"Using device: {self.device}")

        self.tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        self.tokenizer.pad_token = self.tokenizer.eos_token  # Fix pad error

        self.model = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=torch.float16 if self.device.type == "cuda" else torch.float32,
            trust_remote_code=True
        ).to(self.device)

    def generate_question(self, job_title, job_description, difficulty, previous_questions=None):
        prompt = f"""Generate 1 technical interview question for a Python developer based on the following job description:

{job_description}

Difficulty: {difficulty.capitalize()}

Only return the question, starting with '1.'
1."""

        inputs = self.tokenizer(prompt, return_tensors="pt", padding=True, truncation=True).to(self.device)

        outputs = self.model.generate(
            **inputs,
            max_new_tokens=150,
            do_sample=True,
            temperature=0.7,
            top_p=0.95,
            pad_token_id=self.tokenizer.pad_token_id
        )

        text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        for line in text.splitlines():
            if line.strip().startswith("1."):
                return line.strip()[2:].strip()

        return "Describe a time you solved a difficult bug in a Python project."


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
            "total_questions": 12,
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
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, interview_id):
        try:
            # 1) Parse request data
            answer_text    = request.data.get("answer_text", "").strip()
            audio_file     = request.FILES.get("answer_audio")
            video_blob     = request.FILES.get("answer_video")  # new field
            question_index = int(request.data.get("question_index", 0))

            if len(answer_text) < 5:
                return Response({"error": "Answer must be at least 5 characters"},
                                status=status.HTTP_400_BAD_REQUEST)

            # 2) Fetch interview & question
            interview = Interview.objects.get(id=interview_id, user=request.user)
            current_q = interview.questions.filter(order=question_index).first()
            if not current_q:
                return Response({"error": f"Question #{question_index} not found"},
                                status=status.HTTP_404_NOT_FOUND)

            # 3) Create Answer record
            answer = Answer.objects.create(
                question=current_q,
                text=answer_text
            )

            # 4) Audio emotion scoring
            try:
                if audio_file:
                    label, conf = predict_audio_emotion(audio_file)
                    answer.audio_score = emotion_to_score(label)
                    answer.audio.save(f"audio_{answer.id}.webm", audio_file)
                    logger.info(f"Audio emotion detected: {label} (confidence: {conf}) score: {answer.audio_score})")
                else:
                    answer.audio_score = 5.0
            except Exception as e:
                logger.warning(f"Audio emotion prediction failed: {e}")
                answer.audio_score = 8.0

           # 5) Facial emotion scoring via the OpenCV cascades
            try:
                # pull from the "video_frame" key (matches your frontend .append("video_frame", blob))
                video_blob = request.FILES.get("video_frame")
                if video_blob:
                    label, conf = predict_facial_emotion(video_blob)
                    answer.video_score = emotion_to_score(label)
                    logger.info(f"Facial emotion detected: {label} (confidence: {conf}) score: {answer.video_score})")

                    # save the uploaded frame directly
                    answer.video_frame.save(
                        video_blob.name or f"frame_{answer.id}.jpg",
                        video_blob,
                        save=False
                    )
                else:
                    answer.video_score = 5.0
            except Exception as e:
                logger.warning(f"Facial emotion detection failed: {e}")
                answer.video_score = 5.0

            # 6) Content scoring via Groq
            try:
                scorer = GroqAnswerScorer()
                answer.score = scorer.score_answer(current_q.text, answer_text)
            except Exception:
                answer.score = 5.0

            answer.save()

            # 7) Check completion (12 questions)
            if question_index >= 11:
                interview.status   = "completed"
                interview.end_time = timezone.now()

                # Gather all valid answers
                answers = Answer.objects.filter(
                    question__interview=interview,
                    score__isnull=False,
                    audio_score__isnull=False,
                    video_score__isnull=False
                ).order_by('question__order')

                # Compute averages
                total_content = sum(a.score for a in answers)
                total_audio   = sum(a.audio_score for a in answers)
                total_video   = sum(a.video_score for a in answers)
                count         = answers.count() or 1

                avg_content = total_content / count
                avg_audio   = total_audio   / count
                avg_video   = total_video   / count
                combined_avg= (avg_content + avg_audio + avg_video) / 3

                interview.total_score = round(combined_avg, 2)
                interview.save(update_fields=["status", "end_time", "total_score"])

                # Build per-question breakdown
                question_results = []
                for ans in answers:
                    question_results.append({
                        "order": ans.question.order,
                        "question": ans.question.text,
                        "answer": ans.text,
                        "content_score": round(ans.score or 0, 2),
                        "audio_score":   round(ans.audio_score or 0, 2),
                        "video_score":   round(ans.video_score or 0, 2),
                    })

                # Upsert InterviewResult
                InterviewResult.objects.update_or_create(
                    interview=interview,
                    defaults={
                        "application": interview.application,
                        "user": request.user,
                        "question_results": question_results,
                        "avg_content_score": round(avg_content, 2),
                        "avg_voice_score":   round(avg_audio, 2),
                        "avg_facial_score":  round(avg_video, 2),
                        "final_combined_score": round(combined_avg, 2),
                    }
                )

                return Response({"completed": True})

            # 8) Otherwise generate next question
            PREDEF_COUNT = 2
            if question_index < PREDEF_COUNT - 1:
                nxt = interview.questions.get(order=question_index + 1)
                next_data = {"text": nxt.text, "difficulty": nxt.difficulty}
            else:
                diff = self._adjust_difficulty(answer.score)
                generator = EnhancedLLMQuestionGenerator()
                txt = generator.generate_question(
                    interview.application.job.title,
                    interview.application.job.description,
                    diff
                )
                q = Question.objects.create(
                    interview=interview,
                    text=txt,
                    difficulty=diff,
                    is_predefined=False,
                    order=question_index + 1
                )
                next_data = {"text": q.text, "difficulty": q.difficulty}

            interview.save()
            return Response({
                "completed": False,
                "next_question": next_data,
                "current_question": question_index + 1,
                "total_questions": 12,
            })

        except Interview.DoesNotExist:
            return Response({"error": "Interview not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.exception("Unhandled error in SubmitAnswerView")
            return Response({"error": "Internal server error"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    def _adjust_difficulty(self, score: float) -> str:
        if score >= 8:
            return "hard"
        elif score >= 5:
            return "medium"
        return "easy"


class InterviewResultView(APIView):
    permission_classes = [AllowAny]
    serializer_class   = InterviewResultSerializer

    def get(self, request, interview_id):
        try:
            # no longer scoping by user → anyone can fetch once it exists
            result = InterviewResult.objects.get(interview__id=interview_id)
        except InterviewResult.DoesNotExist:
            return Response(
                {"error": "Interview result not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        # serialize all of question_results, avg_*_score, final_combined_score, etc.
        serializer = self.serializer_class(result)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

class AllInterviewResultsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        # remove the user filter so *every* result is returned
        results = InterviewResult.objects.all().order_by('-created_at')

        serializer = InterviewResultSerializer(results, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    

class CandidateResultsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, user_id):

        results = InterviewResult.objects.filter(user__id=user_id).order_by('-created_at')
        serializer = InterviewResultSerializer(results, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
class CompanyResultsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, company_id):
        results = InterviewResult.objects.filter(
            application__job__company__id=company_id
        ).order_by('-created_at')
        serializer = InterviewResultSerializer(results, many=True)
        return Response(serializer.data, status=200)