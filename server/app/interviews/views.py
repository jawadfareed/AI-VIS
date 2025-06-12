import logging
import os
import json
import tempfile
from io import BytesIO

import numpy as np
import librosa
from pydub import AudioSegment
import tensorflow as tf
from tensorflow.keras.utils import load_img, img_to_array
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch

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
    "video_emotion": None,
    "llama_model": None,
    "llama_tokenizer": None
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
    if MODELS["llama_model"] is None or MODELS["llama_tokenizer"] is None:
        login(token=settings.HF_TOKEN)
        model_id = "valhalla/t5-small-qa-qg-hl"
        MODELS["llama_tokenizer"] = AutoTokenizer.from_pretrained(model_id)
        MODELS["llama_model"]     = AutoModelForCausalLM.from_pretrained(
            model_id,
            torch_dtype=torch.float16,
            device_map="auto",
            attn_implementation="sdpa"
        )
        logger.info("Loaded Llama-3.1-8B for question generation.")


def predict_audio_emotion(audio_file):
    """Predict emotion from audio using audio_model.h5 + MFCCs."""
    try:
        # Load model once
        if MODELS["audio_emotion"] is None:
            MODELS["audio_emotion"] = tf.keras.models.load_model("server\models\SER\SER.h5")
            logger.info("Loaded audio emotion model from audio_model.h5")

        # write upload to temp webm
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tf_webm:
            for chunk in audio_file.chunks():
                tf_webm.write(chunk)
            webm_path = tf_webm.name

        # convert to wav
        audio = AudioSegment.from_file(webm_path)
        os.remove(webm_path)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf_wav:
            wav_path = tf_wav.name
            audio.export(wav_path, format="wav")

        # load, extract MFCC
        y, sr = librosa.load(wav_path, sr=TARGET_SR)
        os.remove(wav_path)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=N_MFCC)
        if mfcc.shape[1] < MAX_PAD_LEN:
            pad = MAX_PAD_LEN - mfcc.shape[1]
            mfcc = np.pad(mfcc, ((0, 0), (0, pad)), mode="constant")
        else:
            mfcc = mfcc[:, :MAX_PAD_LEN]
        x = mfcc[np.newaxis, ..., np.newaxis]

        preds = MODELS["audio_emotion"].predict(x)[0]
        idx = int(np.argmax(preds))
        return AUDIO_LABELS.get(idx, f"Class_{idx}"), float(preds[idx])

    except Exception as e:
        logger.error(f"Audio emotion prediction failed: {e}")
        return None, None


def preprocess_image(image_path, target_size=(48, 48)):
    """Load & preprocess image for video-emotion model."""
    img = load_img(image_path, color_mode="grayscale", target_size=target_size)
    arr = img_to_array(img).astype("float32") / 255.0
    if arr.ndim == 3 and arr.shape[2] != 1:
        arr = arr[..., :1]
    return np.expand_dims(arr, axis=0)


def predict_video_emotion(video_frame_file):
    """Predict emotion from a single frame image via model.h5."""
    try:
        # save upload
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tf_img:
            for chunk in video_frame_file.chunks():
                tf_img.write(chunk)
            img_path = tf_img.name

        # load model once
        if MODELS["video_emotion"] is None:
            MODELS["video_emotion"] = tf.keras.models.load_model("server\models\FER\emotiondetector.h5")
            logger.info("Loaded video emotion model from model.h5")

        x = preprocess_image(img_path)
        preds = MODELS["video_emotion"].predict(x)[0]
        idx = int(np.argmax(preds))
        os.remove(img_path)
        return VIDEO_LABELS.get(idx, f"Class_{idx}"), float(preds[idx])

    except Exception as e:
        logger.error(f"Video emotion prediction failed: {e}")
        return None, None


def emotion_to_score(label):
    """Map emotion label → numeric score 0–10."""
    score_map = {
        "Happy": 9, "Neutral": 8, "Surprise": 7,
        "Sad": 4, "Fear": 3, "Angry": 2, "Disgust": 1, "Calm": 8
    }
    return score_map.get(label, 5)


class EnhancedGroqScorer:
    """Invoke Groq to score answer; fallback on error."""
    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set")
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model  = "llama3-70b-8192"

    def score_answer(self, question, answer, job_description, difficulty):
        prompt = (
            f"You are an expert technical interviewer. Evaluate strictly in JSON.\n"
            f"Job: {job_description[:300]}\nQ: {question}\nA: {answer}\n"
            "Return keys: overall_score, detailed_scores, strengths, weaknesses, suggestions, reason."
        )
        try:
            res = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a fair technical hiring expert."},
                    {"role": "user",   "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1024,
                response_format={"type": "json_object"}
            )
            return json.loads(res.choices[0].message.content)
        except (APIError, APITimeoutError, json.JSONDecodeError) as e:
            logger.error(f"Groq scoring failed: {e}")
            score = 5 if len(answer.split()) > 10 else 2
            return {
                "overall_score": score,
                "detailed_scores": dict.fromkeys(
                    ["relevance","completeness","clarity","technical_depth"], score),
                "strengths": [], "weaknesses": [], "suggestions": [], "reason": "fallback"
            }


class LLMQuestionGenerator:
    """Generate one question with Llama-3.1-8B, fallback on error."""
    def __init__(self):
        load_llm_model()
        self.tokenizer = MODELS["llama_tokenizer"]
        self.model     = MODELS["llama_model"]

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
            out = self.model.generate(
                **inputs,
                max_new_tokens=200,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
                legacy=False       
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

            # 3) Create Answer record
            answer = Answer.objects.create(
                question=current_q,
                text=answer_text
            )

            # 4) Save media and compute emotion scores
            if audio_file:
                answer.audio.save(f"audio_{answer.id}.webm", audio_file)
                emo_label, _ = predict_audio_emotion(answer.audio)
                answer.audio_score = emotion_to_score(emo_label)

            if video_frame:
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
                emo_label, _ = predict_video_emotion(answer.video_frame)
                answer.video_score = emotion_to_score(emo_label)

            answer.save()

            # 5) Score with Groq
            scorer   = EnhancedGroqScorer()
            jd       = getattr(interview.application, "job_details", {}) or {}
            job_desc = jd.get("description", "")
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

            # 6) Update Interview aggregates
            all_ans = Answer.objects.filter(
                question__interview=interview,
                score__isnull=False
            )
            interview.total_score         = all_ans.aggregate(avg=models.Avg("score"))["avg"] or 0
            interview.questions_completed = all_ans.count()

            # 7) Completion check (12 questions: indexes 0–11)
            if question_index >= 11:
                interview.status   = "completed"
                interview.end_time = timezone.now()
                interview.save()
                return Response({"completed": True})

            # 8) Determine next question
            PREDEF_COUNT = 2
            if question_index < PREDEF_COUNT - 1:
                # Still have predefined questions left
                nxt = interview.questions.get(order=question_index + 1)
                next_data = {"text": nxt.text, "difficulty": nxt.difficulty}
            else:
                # AI-driven questions
                is_first_ai = (question_index == PREDEF_COUNT - 1)
                diff = "easy" if is_first_ai else self._adjust_difficulty(answer.score)

                gen = LLMQuestionGenerator()
                prev_texts = list(
                    interview.questions
                    .order_by("order")
                    .values_list("text", flat=True)
                )
                try:
                    txt = gen.generate_question(
                        job_title          = jd.get("title", ""),
                        job_description    = job_desc,
                        difficulty         = diff,
                        previous_questions = prev_texts
                    )
                except Exception:
                    logger.exception("Llama3 generation failed, using fallback")
                    fallback_map = {
                        "easy":   "Tell me about your experience with the main technologies required for this role.",
                        "medium": "Describe a challenging technical problem you solved and your approach.",
                        "hard":   "How would you design a scalable solution for a high-traffic application?"
                    }
                    txt = fallback_map.get(diff, fallback_map["easy"])

                q = Question.objects.create(
                    interview     = interview,
                    text          = txt,
                    difficulty    = diff,
                    is_predefined = False,
                    order         = question_index + 1
                )
                next_data = {"text": q.text, "difficulty": q.difficulty}

            # 9) Save and respond
            interview.status = "in_progress"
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
