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
from tensorflow.keras.preprocessing import image
from tensorflow.keras.models import load_model
from transformers import AutoTokenizer, AutoModelForCausalLM
from huggingface_hub import login
import torch
import google.generativeai as genai
import cv2
from django.core.files.uploadedfile import SimpleUploadedFile
import azure.cognitiveservices.speech as speechsdk
from azure.cognitiveservices.speech import SpeechConfig, SpeechSynthesizer

# Import enhanced face analyzer
from .enhanced_face_analyzer import get_enhanced_analyzer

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

EMOTION_CLASSES = ['Angry', 'Disgusted', 'Fear', 'Happy', 'Sad', 'Surprise', 'Neutral']
FACE_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

FER_MODEL = None

def load_fer_model(model_path):
    global FER_MODEL
    if FER_MODEL is None:
        FER_MODEL = load_model(model_path)
    return FER_MODEL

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
    cv2.data.haarcascades + "haarcascade_smile.xml"
)

FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
SMILE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_smile.xml"
)

def predict_audio_emotion(uploaded_file):

    try:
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
        expected_len = model.input_shape[1]  

        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
            for chunk in uploaded_file.chunks():
                tmp.write(chunk)
            webm_path = tmp.name

        audio = AudioSegment.from_file(webm_path)
        os.remove(webm_path)
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wav_path = tmp.name
            audio.export(wav_path, format="wav")

        y, sr = librosa.load(wav_path, sr=TARGET_SR)
        os.remove(wav_path)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=N_MFCC)  

        flat = mfcc.flatten() 
        if flat.size < expected_len:
            flat = np.pad(flat, (0, expected_len - flat.size), mode="constant")
        else:
            flat = flat[:expected_len]

        x = flat.reshape(1, expected_len, 1).astype("float32")
        preds = model.predict(x)[0]
        idx   = int(np.argmax(preds))
        label = MODELS["label_encoder"].inverse_transform([idx])[0]
        conf  = float(preds[idx])
        logger.info(f"Audio emotion detected: {label} (confidence: {conf})")
        return label, conf

    except Exception as e:
        logger.error(f"Audio emotion prediction failed: {e}")
        return None, 0.0


def predict_facial_emotion_enhanced(frame_files, model_path=None, question_id=None):
    """
    Enhanced facial emotion prediction using advanced computer vision techniques with question-specific tracking
    
    Args:
        frame_files: List of uploaded frame files
        model_path: Optional path to legacy model (for backward compatibility)
        question_id: Optional question ID for tracking
    
    Returns:
        Tuple of (average_score, dominant_emotion, detailed_analysis)
    """
    try:
        # Get enhanced analyzer
        analyzer = get_enhanced_analyzer()
        
        all_scores = []
        all_emotions = []
        detailed_analyses = []
        
        for frame in frame_files:
            try:
                # Load frame as image
                data = frame.read()
                frame.seek(0)
                arr = np.frombuffer(data, dtype=np.uint8)
                img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                
                if img is None:
                    continue
                
                # Use enhanced real-time analyzer with question tracking
                analysis_result = analyzer.analyze_frame_realtime(img, question_id)
                
                if analysis_result['success']:
                    all_scores.append(analysis_result['score'])
                    detailed_analyses.append(analysis_result)
                    
                    # Extract dominant emotion from analysis
                    landmark_analysis = analysis_result.get('landmark_analysis', {})
                    micro_expressions = landmark_analysis.get('micro_expressions', [])
                    
                    # Determine emotion based on analysis
                    if 'eyebrow_raise' in micro_expressions:
                        emotion = 'surprise'
                    elif 'wide_eyes' in micro_expressions:
                        emotion = 'fear'
                    elif 'squinting' in micro_expressions:
                        emotion = 'angry'
                    elif 'mouth_asymmetry' in micro_expressions:
                        emotion = 'sad'
                    else:
                        # Use attention and engagement levels to determine emotion
                        attention = landmark_analysis.get('attention_level', 0.5)
                        eye_contact = landmark_analysis.get('eye_contact', 0.5)
                        
                        if attention > 0.7 and eye_contact > 0.6:
                            emotion = 'happy'
                        elif attention < 0.3:
                            emotion = 'sad'
                        else:
                            emotion = 'neutral'
                    
                    all_emotions.append(emotion)
                
            except Exception as e:
                logger.warning(f"Frame analysis failed: {e}")
                continue
        
        # Fallback to legacy method if enhanced analysis fails
        if not all_scores and model_path and os.path.exists(model_path):
            logger.info("Falling back to legacy facial emotion detection")
            return predict_facial_emotion_legacy(frame_files, model_path)
        
        if not all_scores:
            return 5.0, "neutral", {}
        
        # Calculate results
        avg_score = sum(all_scores) / len(all_scores)
        
        from collections import Counter
        emotion_counts = Counter(all_emotions)
        dominant_emotion = emotion_counts.most_common(1)[0][0] if emotion_counts else "neutral"
        
        # Combine detailed analyses
        combined_analysis = {
            'total_frames_analyzed': len(detailed_analyses),
            'avg_confidence': np.mean([a.get('confidence', 0.5) for a in detailed_analyses]),
            'performance_metrics': analyzer.get_performance_metrics(),
            'detailed_results': detailed_analyses,
            'question_id': question_id
        }
        
        return round(avg_score, 2), dominant_emotion, combined_analysis
        
    except Exception as e:
        logger.error(f"Enhanced facial emotion prediction failed: {e}")
        # Fallback to legacy method
        if model_path and os.path.exists(model_path):
            return predict_facial_emotion_legacy(frame_files, model_path)
        return 5.0, "neutral", {}


def predict_facial_emotion_legacy(frame_files, model_path):
    """
    Legacy facial emotion prediction (fallback method)
    """
    global FER_MODEL
    if FER_MODEL is None:
        FER_MODEL = load_model(model_path)

    emotion_labels = []
    emotion_scores = []

    for frame in frame_files:
        try:
            # Load frame as image
            data = frame.read()
            frame.seek(0)
            arr = np.frombuffer(data, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)

            if img is None:
                continue

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = FACE_CASCADE.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5, minSize=(30, 30))

            for (x, y, w, h) in faces:
                face_roi = img[y:y+h, x:x+w]
                face_image = cv2.resize(face_roi, (48, 48))
                face_image = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
                face_image = image.img_to_array(face_image)
                face_image = np.expand_dims(face_image, axis=0).astype("float32") / 255.0

                predictions = FER_MODEL.predict(face_image)[0]
                idx = int(np.argmax(predictions))
                label = EMOTION_CLASSES[idx].lower()
                score = SCORE_MAP.get(label, 5)

                emotion_labels.append(label)
                emotion_scores.append(score)

                break 
        except Exception as e:
            continue

    if not emotion_scores:
        return 5.0, "neutral", {}

    from collections import Counter
    dominant_emotion = Counter(emotion_labels).most_common(1)[0][0]
    avg_score = sum(emotion_scores) / len(emotion_scores)

    return round(avg_score, 2), dominant_emotion, {}


# Backward compatibility
def predict_facial_emotion(frame_files, model_path):
    """Backward compatible function that uses enhanced analysis"""
    return predict_facial_emotion_enhanced(frame_files, model_path)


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
    def __init__(self):
        """Initialize Gemini API client for fast question generation"""
        api_key = settings.GEMINI_API_KEY
        logger.info(f"🔑 Attempting to initialize Gemini API...")
        logger.info(f"🔑 GEMINI_API_KEY present: {bool(api_key)}")
        logger.info(f"🔑 GEMINI_API_KEY length: {len(api_key) if api_key else 0}")
        
        if not api_key:
            error_msg = "GEMINI_API_KEY not set in settings. Please add it to .enviroment.env file"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)
        
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-pro')
            logger.info("✅ Successfully initialized Gemini API for question generation")
            print("✅ [GEMINI] API initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini API: {e}")
            print(f"❌ [GEMINI] Initialization failed: {e}")
            raise

    def generate_question(self, job_title, job_description, difficulty, previous_questions=None):
        """Generate interview question using Gemini API - much faster than local models"""
        try:
            logger.info(f"🚀 [GEMINI] Starting question generation...")
            print(f"🚀 [GEMINI] Starting question generation for {job_title} ({difficulty})")
            
            # Build context about previous questions to avoid repetition
            previous_context = ""
            if previous_questions:
                previous_context = f"\n\nPreviously asked questions (avoid repetition):\n"
                for i, q in enumerate(previous_questions[-3:], 1):  # Last 3 questions
                    previous_context += f"{i}. {q}\n"
                logger.info(f"📝 [GEMINI] Previous questions context: {len(previous_questions)} questions")
                print(f"📝 [GEMINI] Using {len(previous_questions)} previous questions for context")
            
            prompt = f"""You are an expert technical interviewer. Generate exactly ONE high-quality interview question based on the following job details.

Job Title: {job_title}

Job Description:
{job_description}

Difficulty Level: {difficulty.capitalize()}
{previous_context}

Requirements:
- Generate ONLY the question text, no numbering, no prefixes
- Make it specific to the job role and requirements
- Match the difficulty level ({difficulty})
- Ensure the question is clear, professional, and relevant
- Focus on technical skills, problem-solving, or role-specific knowledge

Question:"""

            logger.info(f"📤 [GEMINI] Sending request to Gemini API...")
            logger.info(f"📤 [GEMINI] Job: {job_title}, Difficulty: {difficulty}")
            print(f"📤 [GEMINI] Sending API request...")
            print(f"   Job Title: {job_title}")
            print(f"   Difficulty: {difficulty}")
            
            # Generate question with optimized parameters for speed
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.8,
                    top_p=0.95,
                    top_k=40,
                    max_output_tokens=200,
                )
            )
            
            logger.info(f"📥 [GEMINI] Received response from Gemini API")
            print(f"📥 [GEMINI] Received response from API")
            print(f"📥 [GEMINI] Response type: {type(response)}")
            print(f"📥 [GEMINI] Response attributes: {dir(response)}")
            
            # Extract text from response - handle different response formats
            question_text = None
            
            # Method 1: Direct text attribute
            if hasattr(response, 'text') and response.text:
                question_text = response.text.strip()
                logger.info(f"📝 [GEMINI] Extracted from response.text, length: {len(question_text)} characters")
                print(f"📝 [GEMINI] Extracted from response.text: {question_text[:100]}...")
            
            # Method 2: From candidates
            elif hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                    if candidate.content.parts:
                        question_text = candidate.content.parts[0].text.strip()
                        logger.info(f"📝 [GEMINI] Extracted from candidates[0].content.parts[0], length: {len(question_text)}")
                        print(f"📝 [GEMINI] Extracted from candidates: {question_text[:100]}...")
            
            # Method 3: Try to get text from any available method
            if not question_text:
                try:
                    # Try to convert response to string
                    question_text = str(response).strip()
                    logger.info(f"📝 [GEMINI] Extracted from string conversion, length: {len(question_text)}")
                    print(f"📝 [GEMINI] Extracted from string conversion: {question_text[:100]}...")
                except:
                    pass
            
            if not question_text:
                error_msg = "No text found in Gemini response. Response structure may have changed."
                logger.error(f"❌ [GEMINI] {error_msg}")
                logger.error(f"❌ [GEMINI] Response object: {response}")
                print(f"❌ [GEMINI] {error_msg}")
                raise ValueError(error_msg)
            
            # Clean up the response (remove any numbering or prefixes)
            original_text = question_text
            question_text = question_text.lstrip('1234567890. ').strip()
            
            if original_text != question_text:
                logger.info(f"🧹 [GEMINI] Cleaned question text (removed numbering)")
                print(f"🧹 [GEMINI] Cleaned question text")
            
            # Validate question length
            if len(question_text) < 10:
                logger.warning(f"⚠️ [GEMINI] Generated question too short: {question_text}, using fallback")
                print(f"⚠️ [GEMINI] Question too short, using fallback")
                return self._get_fallback_question(difficulty)
            
            logger.info(f"✅ [GEMINI] Successfully generated {difficulty} question: {question_text[:50]}...")
            print(f"✅ [GEMINI] Question generated successfully!")
            print(f"   Question: {question_text}")
            return question_text
            
        except Exception as e:
            error_msg = f"Gemini API question generation failed: {e}"
            logger.error(f"❌ [GEMINI] {error_msg}")
            logger.exception("Full error traceback:")
            print(f"❌ [GEMINI] Error: {error_msg}")
            print(f"❌ [GEMINI] Using fallback question")
            return self._get_fallback_question(difficulty)
    
    def _get_fallback_question(self, difficulty):
        """Fallback questions if API fails"""
        fallback_questions = {
            "easy": "What programming languages are you most comfortable with, and why?",
            "medium": "Describe a time when you had to optimize code for better performance. What was your approach?",
            "hard": "Explain a complex system architecture you've designed or worked with. What were the key challenges?"
        }
        return fallback_questions.get(difficulty, fallback_questions["medium"])


class EnhancedSpeechService:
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
            {"text":"Walk me through your background and highlight the experiences that make you a strong fit for this role.", "difficulty":"easy", "order":0},
            {"text":"What specifically about our company and this role aligns with your career goals and values?",  "difficulty":"easy", "order":1}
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
            "total_questions": 4, #jawad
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


class DetailedFacialAnalysisView(APIView):
    """
    Enhanced facial analysis endpoint for detailed interview scoring
    
    POST /interviews/facial-analysis/
    Body:
    {
        "video_frames": [file1, file2, ...],
        "analysis_type": "comprehensive" | "quick" | "behavioral"
    }
    
    Response:
    {
        "success": bool,
        "overall_score": float,
        "confidence": float,
        "detailed_analysis": {...},
        "recommendations": [...],
        "performance_metrics": {...}
    }
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        try:
            # Get frame files
            frame_files = [f for k, f in request.FILES.items() if k.startswith("video_frame")]
            analysis_type = request.data.get('analysis_type', 'comprehensive')
            
            if not frame_files:
                return Response({
                    "success": False,
                    "error": "No video frames provided"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get enhanced analyzer
            analyzer = get_enhanced_analyzer()
            
            all_analyses = []
            all_scores = []
            all_confidences = []
            
            # Analyze each frame
            for frame in frame_files:
                try:
                    # Load frame as image
                    data = frame.read()
                    frame.seek(0)
                    arr = np.frombuffer(data, dtype=np.uint8)
                    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    
                    if img is None:
                        continue
                    
                    # Perform analysis
                    analysis_result = analyzer.analyze_frame(img)
                    
                    if analysis_result['success']:
                        all_analyses.append(analysis_result)
                        all_scores.append(analysis_result['score'])
                        all_confidences.append(analysis_result['confidence'])
                
                except Exception as e:
                    logger.warning(f"Frame analysis failed: {e}")
                    continue
            
            if not all_analyses:
                return Response({
                    "success": False,
                    "error": "No frames could be analyzed"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Calculate overall metrics
            overall_score = np.mean(all_scores)
            overall_confidence = np.mean(all_confidences)
            
            # Generate detailed analysis
            detailed_analysis = self._generate_detailed_analysis(all_analyses)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(detailed_analysis)
            
            # Get performance metrics
            performance_metrics = analyzer.get_performance_metrics()
            
            return Response({
                "success": True,
                "overall_score": round(overall_score, 2),
                "confidence": round(overall_confidence, 2),
                "detailed_analysis": detailed_analysis,
                "recommendations": recommendations,
                "performance_metrics": performance_metrics,
                "frames_analyzed": len(all_analyses)
            })
            
        except Exception as e:
            logger.error(f"Detailed facial analysis failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _generate_detailed_analysis(self, analyses):
        """Generate comprehensive analysis from multiple frames"""
        try:
            # Aggregate metrics
            engagement_scores = [a.get('landmark_analysis', {}).get('engagement_level', 0.5) for a in analyses]
            eye_contact_scores = [a.get('landmark_analysis', {}).get('eye_contact', 0.5) for a in analyses]
            attention_scores = [a.get('landmark_analysis', {}).get('attention_level', 0.5) for a in analyses]
            posture_scores = [a.get('behavioral_analysis', {}).get('posture_score', 0.5) for a in analyses]
            
            # Calculate statistics
            analysis = {
                'engagement': {
                    'average': np.mean(engagement_scores),
                    'consistency': 1.0 - np.std(engagement_scores),
                    'trend': 'improving' if len(engagement_scores) > 5 and np.mean(engagement_scores[-3:]) > np.mean(engagement_scores[:3]) else 'stable'
                },
                'eye_contact': {
                    'average': np.mean(eye_contact_scores),
                    'consistency': 1.0 - np.std(eye_contact_scores),
                    'quality': 'excellent' if np.mean(eye_contact_scores) > 0.7 else 'good' if np.mean(eye_contact_scores) > 0.5 else 'needs_improvement'
                },
                'attention': {
                    'average': np.mean(attention_scores),
                    'consistency': 1.0 - np.std(attention_scores),
                    'level': 'high' if np.mean(attention_scores) > 0.7 else 'medium' if np.mean(attention_scores) > 0.4 else 'low'
                },
                'posture': {
                    'average': np.mean(posture_scores),
                    'consistency': 1.0 - np.std(posture_scores),
                    'quality': 'excellent' if np.mean(posture_scores) > 0.8 else 'good' if np.mean(posture_scores) > 0.6 else 'needs_improvement'
                },
                'overall_quality': {
                    'professionalism': np.mean([a.get('behavioral_analysis', {}).get('professional_appearance', 0.5) for a in analyses]),
                    'confidence_indicators': len([a for a in analyses if a.get('behavioral_analysis', {}).get('confidence_indicators')]),
                    'stress_indicators': len([a for a in analyses if a.get('behavioral_analysis', {}).get('stress_indicators')])
                }
            }
            
            return analysis
            
        except Exception as e:
            logger.warning(f"Detailed analysis generation failed: {e}")
            return {}
    
    def _generate_recommendations(self, analysis):
        """Generate improvement recommendations based on analysis"""
        recommendations = []
        
        try:
            # Eye contact recommendations
            eye_contact_avg = analysis.get('eye_contact', {}).get('average', 0.5)
            if eye_contact_avg < 0.6:
                recommendations.append({
                    'category': 'eye_contact',
                    'priority': 'high',
                    'message': 'Try to maintain more consistent eye contact with the camera',
                    'tip': 'Look directly at the camera lens, not the screen'
                })
            
            # Attention recommendations
            attention_avg = analysis.get('attention', {}).get('average', 0.5)
            if attention_avg < 0.5:
                recommendations.append({
                    'category': 'attention',
                    'priority': 'medium',
                    'message': 'Show more engagement and interest in the conversation',
                    'tip': 'Nod occasionally and maintain an upright posture'
                })
            
            # Posture recommendations
            posture_avg = analysis.get('posture', {}).get('average', 0.5)
            if posture_avg < 0.7:
                recommendations.append({
                    'category': 'posture',
                    'priority': 'medium',
                    'message': 'Improve your posture for a more professional appearance',
                    'tip': 'Sit up straight with shoulders back and head held high'
                })
            
            # Stress indicators
            stress_count = analysis.get('overall_quality', {}).get('stress_indicators', 0)
            if stress_count > 2:
                recommendations.append({
                    'category': 'stress_management',
                    'priority': 'high',
                    'message': 'Try to relax and stay calm during the interview',
                    'tip': 'Take deep breaths and remember to smile naturally'
                })
            
            # Overall engagement
            engagement_avg = analysis.get('engagement', {}).get('average', 0.5)
            if engagement_avg < 0.6:
                recommendations.append({
                    'category': 'engagement',
                    'priority': 'high',
                    'message': 'Increase your overall engagement level',
                    'tip': 'Be more expressive and show enthusiasm for the role'
                })
            
        except Exception as e:
            logger.warning(f"Recommendation generation failed: {e}")
        
        return recommendations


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
                    logger.info(f"Audio emotion detected: {answer.audio_score}")
                else:
                    answer.audio_score = 8.0
                    logger.warning("No audio file provided, defaulting score to 8.0")
            except Exception as e:
                logger.warning(f"Audio emotion prediction failed: {e}")
                answer.audio_score = 8.0

           # 5) Enhanced facial emotion scoring via uploaded webcam frames with question-specific tracking
            try:
                frame_files = [f for k, f in request.FILES.items() if k.startswith("video_frame")]
                if frame_files:
                    model_path = os.path.join(settings.BASE_DIR, "models", "FER", "face_model.h5")
                    
                    # Create question-specific ID for tracking
                    question_tracking_id = f"q_{question_index}_{current_q.id}"
                    
                    # Use enhanced analysis with question tracking
                    avg_score, dominant_emotion, detailed_analysis = predict_facial_emotion_enhanced(
                        frame_files, model_path, question_tracking_id
                    )
                    
                    logger.info(f"Enhanced facial analysis - Score: {avg_score}, Emotion: {dominant_emotion}, Question: {question_tracking_id}")
                    answer.video_score = avg_score
                    answer.facial_emotion = dominant_emotion
                    
                    # Store detailed analysis in answer metadata if available
                    if detailed_analysis:
                        try:
                            # Store performance metrics and confidence
                            answer_metadata = {
                                'analysis_confidence': detailed_analysis.get('avg_confidence', 0.5),
                                'frames_analyzed': detailed_analysis.get('total_frames_analyzed', 0),
                                'detection_method': 'enhanced_realtime',
                                'question_id': question_tracking_id,
                                'performance_metrics': detailed_analysis.get('performance_metrics', {}),
                                'question_tracking': detailed_analysis.get('question_id')
                            }
                            
                            # If you have a JSONField in your Answer model, you can store this:
                            # answer.analysis_metadata = answer_metadata
                            
                            logger.info(f"Facial analysis details: {answer_metadata}")
                        except Exception as meta_error:
                            logger.warning(f"Failed to store analysis metadata: {meta_error}")

                    # Save one frame only (optional: save more if needed)
                    answer.video_frame.save(
                        frame_files[0].name or f"frame_{answer.id}.jpg",
                        frame_files[0],
                        save=False
                    )
                else:
                    answer.video_score = 5.0
                    answer.facial_emotion = "neutral"
            except Exception as e:
                logger.warning(f"Enhanced facial emotion scoring failed: {e}")
                answer.video_score = 5.0
                answer.facial_emotion = "neutral"


            # 6) Content scoring via Groq
            try:
                scorer = GroqAnswerScorer()
                answer.score = scorer.score_answer(current_q.text, answer_text)
            except Exception:
                answer.score = 5.0

            answer.save()

            # 7) Check completion (12 questions)
            if question_index >= 3: #jawad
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
                try:
                    nxt = interview.questions.get(order=question_index + 1)
                    next_data = {"text": nxt.text, "difficulty": nxt.difficulty}
                except Question.DoesNotExist:
                    logger.error(f"Predefined question with order {question_index + 1} not found")
                    # Fallback question
                    fallback_questions = [
                        "Tell me about a challenging project you worked on and how you overcame obstacles.",
                        "Describe a time when you had to learn a new technology quickly for a project.",
                        "How do you approach debugging complex issues in your code?",
                        "What strategies do you use to ensure code quality and maintainability?"
                    ]
                    fallback_text = fallback_questions[min(question_index, len(fallback_questions) - 1)]
                    q = Question.objects.create(
                        interview=interview,
                        text=fallback_text,
                        difficulty="medium",
                        is_predefined=False,
                        order=question_index + 1
                    )
                    next_data = {"text": q.text, "difficulty": q.difficulty}
            else:
                diff = self._adjust_difficulty(answer.score)
                logger.info(f"🎯 [GEMINI] Generating next question with difficulty: {diff}")
                print(f"🎯 [GEMINI] Generating next question...")
                print(f"   Current answer score: {answer.score}")
                print(f"   Adjusted difficulty: {diff}")
                try:
                    # Get previous questions to avoid repetition
                    previous_questions = list(
                        interview.questions.exclude(order=question_index)
                        .order_by('order')
                        .values_list('text', flat=True)
                    )
                    logger.info(f"📋 [GEMINI] Found {len(previous_questions)} previous questions")
                    print(f"📋 [GEMINI] Previous questions count: {len(previous_questions)}")
                    
                    logger.info(f"🔧 [GEMINI] Initializing EnhancedLLMQuestionGenerator...")
                    print(f"🔧 [GEMINI] Creating question generator...")
                    generator = EnhancedLLMQuestionGenerator()
                    
                    logger.info(f"📞 [GEMINI] Calling generate_question()...")
                    print(f"📞 [GEMINI] Calling Gemini API to generate question...")
                    txt = generator.generate_question(
                        interview.application.job.title,
                        interview.application.job.description,
                        diff,
                        previous_questions=previous_questions
                    )
                    logger.info(f"✨ [GEMINI] Question generated successfully: {txt[:50]}...")
                    print(f"✨ [GEMINI] Question generated: {txt}")
                except Exception as gen_error:
                    logger.error(f"Question generation failed: {gen_error}")
                    # Fallback questions based on difficulty
                    fallback_questions = {
                        "easy": [
                            "What programming languages are you most comfortable with?",
                            "Can you explain the difference between a list and a tuple in Python?",
                            "What is your experience with version control systems like Git?"
                        ],
                        "medium": [
                            "Describe a time when you had to optimize code for better performance.",
                            "How do you handle errors and exceptions in your applications?",
                            "Explain your approach to testing and quality assurance."
                        ],
                        "hard": [
                            "Describe a complex system architecture you've designed or worked with.",
                            "How would you scale an application to handle millions of users?",
                            "Explain a challenging algorithm or data structure problem you've solved."
                        ]
                    }
                    difficulty_questions = fallback_questions.get(diff, fallback_questions["medium"])
                    txt = difficulty_questions[question_index % len(difficulty_questions)]
                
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
                "total_questions": 4, #jawad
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


class RealtimeFacialAnalysisView(APIView):
    """
    Real-time facial analysis endpoint for live interview monitoring
    
    POST /interviews/realtime-analysis/
    Body:
    {
        "video_frame": file,
        "question_id": "optional_question_id",
        "question_text": "optional_question_text"
    }
    
    Response:
    {
        "success": bool,
        "score": float,
        "confidence": float,
        "analysis": {...},
        "question_tracking": {...}
    }
    """
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        try:
            # Get frame file
            frame_file = request.FILES.get('video_frame')
            question_id = request.data.get('question_id')
            question_text = request.data.get('question_text', '')
            
            if not frame_file:
                return Response({
                    "success": False,
                    "error": "No video frame provided"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get enhanced analyzer
            analyzer = get_enhanced_analyzer()
            
            # Start question tracking if question_id provided
            if question_id:
                analyzer.start_question_tracking(question_id, question_text)
            
            # Load frame as image
            data = frame_file.read()
            frame_file.seek(0)
            arr = np.frombuffer(data, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            
            if img is None:
                return Response({
                    "success": False,
                    "error": "Invalid image data"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Perform real-time analysis
            analysis_result = analyzer.analyze_frame_realtime(img, question_id)
            
            if not analysis_result['success']:
                return Response({
                    "success": False,
                    "error": analysis_result.get('error', 'Analysis failed')
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Get question-specific data if tracking
            question_tracking = {}
            if question_id:
                question_tracking = analyzer.get_question_score(question_id)
            
            return Response({
                "success": True,
                "score": analysis_result['score'],
                "confidence": analysis_result['confidence'],
                "analysis": {
                    "landmark_analysis": analysis_result.get('landmark_analysis', {}),
                    "behavioral_analysis": analysis_result.get('behavioral_analysis', {}),
                    "temporal_score": analysis_result.get('temporal_score', {}),
                    "face_data": analysis_result.get('face_data', {}),
                    "performance_metrics": analysis_result.get('performance_metrics', {})
                },
                "question_tracking": question_tracking,
                "question_id": question_id
            })
            
        except Exception as e:
            logger.error(f"Real-time facial analysis failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class QuestionSpecificScoringView(APIView):
    """
    Question-specific scoring endpoint for detailed analysis
    
    GET /interviews/question-score/{question_id}/
    POST /interviews/end-question/{question_id}/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, question_id):
        """Get comprehensive score for a specific question"""
        try:
            analyzer = get_enhanced_analyzer()
            question_score = analyzer.calculate_combined_question_score(question_id)
            
            return Response({
                "success": True,
                "question_score": question_score
            })
            
        except Exception as e:
            logger.error(f"Question scoring failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request, question_id):
        """End question tracking and get final score"""
        try:
            analyzer = get_enhanced_analyzer()
            
            # End question tracking
            analyzer.end_question_tracking()
            
            # Get final combined score
            question_score = analyzer.calculate_combined_question_score(question_id)
            
            return Response({
                "success": True,
                "final_score": question_score,
                "message": f"Question {question_id} tracking ended"
            })
            
        except Exception as e:
            logger.error(f"End question tracking failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AllQuestionScoresView(APIView):
    """
    Get all question scores for an interview session
    
    GET /interviews/all-question-scores/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        """Get all tracked question scores"""
        try:
            analyzer = get_enhanced_analyzer()
            all_scores = analyzer.get_all_question_scores()
            
            return Response({
                "success": True,
                "question_scores": all_scores,
                "total_questions": len(all_scores)
            })
            
        except Exception as e:
            logger.error(f"Get all question scores failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ResetQuestionTrackingView(APIView):
    """
    Reset all question tracking data
    
    POST /interviews/reset-tracking/
    """
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        """Reset all question tracking data"""
        try:
            analyzer = get_enhanced_analyzer()
            analyzer.reset_question_tracking()
            
            return Response({
                "success": True,
                "message": "All question tracking data reset"
            })
            
        except Exception as e:
            logger.error(f"Reset tracking failed: {e}")
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)