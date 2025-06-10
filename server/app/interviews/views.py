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
from textblob import TextBlob
import re
from django.db import models
from rest_framework.parsers   import MultiPartParser, FormParser, FileUploadParser

# New import for audio conversion
from pydub import AudioSegment

logger = logging.getLogger(__name__)

# NOTE: The EnhancedGroqScorer, EnhancedQuestionGenerator, and other views
# remain the same as before. The only change is in EnhancedSpeechService.

class EnhancedGroqScorer:
    """Enhanced scoring system with multiple evaluation criteria"""
    
    def __init__(self):
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
    
    def score_answer(self, question, answer, job_description="", difficulty="medium"):
        """
        Enhanced scoring with multiple criteria evaluation
        """
        # Basic validation
        if not answer or len(answer.strip()) < 5:
            return {
                "score": 0,
                "reason": "Answer too short or empty",
                "detailed_scores": {
                    "relevance": 0,
                    "completeness": 0,
                    "clarity": 0,
                    "technical_depth": 0
                },
                "suggestions": ["Please provide a more detailed answer"]
            }
        
        # Analyze answer structure and quality
        answer_analysis = self._analyze_answer_structure(answer)
        
        prompt = f"""
        You are an expert technical interviewer evaluating a candidate's response. 
        Provide a comprehensive evaluation with detailed scoring.

        Job Context: {job_description[:500] if job_description else "General position"}
        Question Difficulty: {difficulty}
        Question: {question}
        Answer: {answer}
        
        Answer Statistics:
        - Word count: {answer_analysis['word_count']}
        - Sentence count: {answer_analysis['sentence_count']}
        - Technical terms: {answer_analysis['technical_terms']}
        
        Evaluate the answer on these criteria (0-10 scale each):
        1. Relevance: How well does the answer address the question?
        2. Completeness: Does the answer cover all aspects of the question?
        3. Clarity: Is the answer well-structured and easy to understand?
        4. Technical Depth: Appropriate technical knowledge for the role?
        
        Provide your response in JSON format:
        {{
            "overall_score": <0-10>,
            "detailed_scores": {{
                "relevance": <0-10>,
                "completeness": <0-10>,
                "clarity": <0-10>,
                "technical_depth": <0-10>
            }},
            "strengths": ["strength1", "strength2"],
            "weaknesses": ["weakness1", "weakness2"],
            "suggestions": ["suggestion1", "suggestion2"],
            "reason": "Brief overall assessment"
        }}
        """
        
        payload = {
            "model": "llama3-70b-8192",
            "messages": [
                {
                    "role": "system", 
                    "content": "You are an expert interviewer with 15+ years of experience in technical hiring. Provide fair, constructive, and detailed evaluations."
                },
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1000,
            "response_format": {"type": "json_object"}
        }
        
        try:
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            scoring_result = json.loads(content)
            
            # Validate and normalize scores
            scoring_result = self._validate_scoring_result(scoring_result)
            
            # Add answer analysis metrics
            scoring_result["answer_analysis"] = answer_analysis
            
            return scoring_result
            
        except requests.exceptions.Timeout:
            logger.error("Groq API timeout")
            return self._fallback_scoring(answer, question)
        except requests.exceptions.RequestException as e:
            logger.error(f"Groq API request failed: {e}")
            return self._fallback_scoring(answer, question)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Groq response: {e}")
            return self._fallback_scoring(answer, question)
        except Exception as e:
            logger.error(f"Unexpected error in scoring: {e}")
            return self._fallback_scoring(answer, question)
    
    def _analyze_answer_structure(self, answer):
        """Analyze the structure and quality of the answer"""
        words = answer.split()
        sentences = re.split(r'[.!?]+', answer)
        
        # Common technical terms (can be expanded)
        technical_keywords = [
            'algorithm', 'database', 'framework', 'api', 'architecture',
            'scalability', 'performance', 'security', 'testing', 'deployment',
            'optimization', 'integration', 'methodology', 'protocol', 'interface'
        ]
        
        technical_terms = sum(1 for word in words if word.lower() in technical_keywords)
        
        # Sentiment analysis
        try:
            blob = TextBlob(answer)
            sentiment = blob.sentiment.polarity
        except:
            sentiment = 0
        
        return {
            "word_count": len(words),
            "sentence_count": len([s for s in sentences if s.strip()]),
            "technical_terms": technical_terms,
            "avg_sentence_length": len(words) / max(len(sentences), 1),
            "sentiment": sentiment
        }
    
    def _validate_scoring_result(self, result):
        """Validate and normalize scoring results"""
        # Ensure all required fields exist
        if "overall_score" not in result:
            result["overall_score"] = 5
        
        if "detailed_scores" not in result:
            result["detailed_scores"] = {
                "relevance": 5,
                "completeness": 5,
                "clarity": 5,
                "technical_depth": 5
            }
        
        # Normalize scores to 0-10 range
        result["overall_score"] = max(0, min(10, result["overall_score"]))
        
        for key in result["detailed_scores"]:
            result["detailed_scores"][key] = max(0, min(10, result["detailed_scores"][key]))
        
        # Ensure lists exist
        if "strengths" not in result:
            result["strengths"] = []
        if "weaknesses" not in result:
            result["weaknesses"] = []
        if "suggestions" not in result:
            result["suggestions"] = []
        
        return result
    
    def _fallback_scoring(self, answer, question):
        """Fallback scoring when API fails"""
        word_count = len(answer.split())
        
        # Simple heuristic scoring
        if word_count < 10:
            score = 3
        elif word_count < 30:
            score = 5
        elif word_count < 100:
            score = 7
        else:
            score = 8
        
        return {
            "overall_score": score,
            "detailed_scores": {
                "relevance": score,
                "completeness": score - 1,
                "clarity": score,
                "technical_depth": score - 1
            },
            "strengths": ["Provided an answer"],
            "weaknesses": ["Could be more detailed"],
            "suggestions": ["Expand on key points", "Provide specific examples"],
            "reason": "Fallback scoring due to API unavailability",
            "answer_analysis": self._analyze_answer_structure(answer)
        }

class GroqQuestionGenerator:
    def __init__(self):
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
    def generate_question(self, job_description, difficulty, previous_questions, previous_scores=None):
        try:
            # Build the prompt
            prompt = self._build_generation_prompt(
                job_description, difficulty, previous_questions, previous_scores
            )
            
            payload = {
                "model": "llama3-70b-8192",
                "messages": [
                    {
                        "role": "system", 
                        "content": "You are an expert technical interviewer creating interview questions."
                    },
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 150,
                "response_format": {"type": "json_object"}
            }
            
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            # Handle potential API errors
            if "error" in result:
                logger.error(f"Groq API error: {result['error']}")
                return self._generate_template_question(job_description, difficulty, [])
            
            content = result["choices"][0]["message"]["content"]
            
            try:
                question_data = json.loads(content)
                return question_data.get("question", "")
            except json.JSONDecodeError:
                logger.warning("Groq returned non-JSON response, using raw text")
                return content
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Groq API request failed: {e}")
            return self._generate_template_question(job_description, difficulty, [])
        except Exception as e:
            logger.error(f"Unexpected error in question generation: {e}")
            return self._generate_template_question(job_description, difficulty, [])
    
    def _build_generation_prompt(self, job_description, difficulty, previous_questions, previous_scores):
        """Build a comprehensive prompt for question generation"""
        # Analyze performance to adjust question focus
        focus_areas = self._analyze_performance_trends(previous_scores) if previous_scores else []
        
        prompt = f"""
        Create a technical interview question with the following requirements:
        
        Job Context: 
        {job_description[:1000]}
        
        Difficulty Level: {difficulty}
        Focus Areas: {', '.join(focus_areas) if focus_areas else "General technical skills"}
        
        Previously Asked Questions:
        {', '.join(previous_questions[-3:]) if previous_questions else "None"}
        
        Requirements:
        - Must be a single question
        - Should not repeat previous questions
        - Should test practical knowledge
        - Appropriate for {difficulty} difficulty
        
        Return your response in JSON format with a single key "question".
        """
        
        return prompt
    
    def _analyze_performance_trends(self, previous_scores):
        """Analyze previous scores to identify focus areas"""
        if not previous_scores or len(previous_scores) < 2:
            return []
        
        focus_areas = []
        avg_score = sum(previous_scores) / len(previous_scores)
        
        if avg_score < 5:
            focus_areas.append("fundamental concepts")
        elif avg_score < 7:
            focus_areas.append("practical application")
        else:
            focus_areas.append("advanced scenarios")
        
        # Check for declining performance
        if len(previous_scores) >= 3:
            recent_trend = sum(previous_scores[-2:]) / 2 - sum(previous_scores[-4:-2]) / 2
            if recent_trend < -1:
                focus_areas.append("confidence building")
        
        return focus_areas
    
    def _clean_generated_question(self, text):
        """Clean and format the generated question"""
        # Remove common prefixes and suffixes
        text = re.sub(r'^(Question:|Q\d+:|\d+\.)\s*', '', text)
        text = re.sub(r'\s*(Answer:|A:).*$', '', text, flags=re.DOTALL)
        
        # Ensure it ends with a question mark
        text = text.strip()
        if not text.endswith('?'):
            text += '?'
        
        return text
    
    def _validate_question(self, question, previous_questions):
        """Validate that the question is appropriate and unique"""
        if len(question) < 10 or len(question) > 300:
            return False
        
        if not question.endswith('?'):
            return False
        
        # Check for similarity with previous questions
        question_lower = question.lower()
        for prev_q in previous_questions:
            if self._calculate_similarity(question_lower, prev_q.lower()) > 0.7:
                return False
        
        return True
    
    def _calculate_similarity(self, text1, text2):
        """Calculate simple similarity between two texts"""
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        return len(intersection) / len(union)
    
    def _generate_template_question(self, job_description, difficulty, key_skills):
        """Generate question using templates as fallback"""
        import random
        
        templates = self.question_templates.get(difficulty, self.question_templates["medium"])
        template = random.choice(templates)
        
        # Fill template with relevant terms
        if key_skills:
            skill = random.choice(key_skills)
            template = template.replace("{skill}", skill)
            template = template.replace("{technology}", skill)
            template = template.replace("{concept}", skill)
        
        # Replace other placeholders with generic terms
        replacements = {
            "{domain}": "software development",
            "{problem_type}": "complex technical",
            "{option1}": "performance",
            "{option2}": "maintainability",
            "{quality_aspect}": "code quality",
            "{scale_requirement}": "high traffic",
            "{performance_aspect}": "response time",
            "{complex_scenario}": "a distributed system",
            "{complex_problem}": "performance issues"
        }
        
        for placeholder, replacement in replacements.items():
            template = template.replace(placeholder, replacement)
        
        return template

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
            # Load webm audio from in-memory file
            webm_audio = AudioSegment.from_file(io.BytesIO(webm_file_data), format="webm")

            # Create a temporary file to store the WAV data
            # The Azure SDK works more reliably with file paths.
            temp_wav_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
            
            # Export the audio to WAV format at 16kHz sample rate as recommended for Azure
            webm_audio.export(temp_wav_file.name, format="wav", parameters=["-ar", "16000"])
            
            return temp_wav_file.name

        except Exception as e:
            logger.error(f"Failed to convert webm to wav: {e}")
            # This might happen if FFmpeg is not installed/found
            raise e

    def speech_to_text_enhanced(self, audio_file):
        temp_wav_path = None
        try:
            # Read the uploaded file's content into memory
            audio_data = audio_file.read()

            # **FIXED**: Convert the received webm audio to wav format
            temp_wav_path = self._convert_webm_to_wav(audio_data)

            # **FIXED**: Use the converted WAV file for speech recognition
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
            # Clean up with retries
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
        
        # Create interview
        interview = Interview.objects.create(
            user=request.user,
            application=application,
            status='in_progress'
        )
        
        # Add predefined questions with enhanced structure
        predefined_questions = [
            {
                "text": "Please introduce yourself",
                #and tell me about your background.",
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
        voice = request.data.get('voice', 'en-US-JennyNeural')
        speed = request.data.get('speed', 'medium')
        
        if not text:
            return Response({'error': 'Text is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        if len(text) > 1000:
            return Response({'error': 'Text too long (max 1000 characters)'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Enhanced speech synthesis with SSML
            ssml_text = self._create_ssml(text, voice, speed)
            
            speech_config = SpeechConfig(
                subscription=settings.AZURE_SPEECH_KEY,
                region=settings.AZURE_SPEECH_REGION
            )
            speech_config.speech_synthesis_voice_name = voice
            speech_config.set_speech_synthesis_output_format(
                speechsdk.SpeechSynthesisOutputFormat.Audio16Khz32KBitRateMonoMp3
            )
            
            synthesizer = SpeechSynthesizer(
                speech_config=speech_config, 
                audio_config=None
            )
            
            # Use SSML for better control
            result = synthesizer.speak_ssml_async(ssml_text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                response = HttpResponse(result.audio_data, content_type='audio/mpeg')
                response['Content-Length'] = len(result.audio_data)
                response['Cache-Control'] = 'no-cache'
                return response
                
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation = result.cancellation_details
                error_msg = f"Speech synthesis canceled: {cancellation.reason}"
                if cancellation.error_details:
                    error_msg += f" - {cancellation.error_details}"
                logger.error(error_msg)
                return Response({'error': 'Speech synthesis failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
            else:
                logger.error(f"Unexpected synthesis result: {result.reason}")
                return Response({'error': 'Speech synthesis failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        except Exception as e:
            logger.error(f"TTS Error: {str(e)}")
            return Response({'error': 'Internal server error during speech synthesis'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def _create_ssml(self, text, voice, speed):
        """Create SSML for enhanced speech synthesis"""
        speed_map = {
            'slow': '0.8',
            'medium': '1.0', 
            'fast': '1.2'
        }
        
        rate = speed_map.get(speed, '1.0')
        
        ssml = f"""
        <speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
            <voice name="{voice}">
                <prosody rate="{rate}" pitch="medium">
                    {text}
                </prosody>
            </voice>
        </speak>
        """
        
        return ssml

class SpeechToTextView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def convert_audio_to_wav(self, input_path, output_path):
        """Convert audio file to WAV format using ffmpeg"""
        try:
            cmd = [
                'ffmpeg',
                '-i', input_path,
                '-acodec', 'pcm_s16le',
                '-ar', '16000',
                '-ac', '1',
                '-y',
                output_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                logger.error(f"FFmpeg error: {result.stderr}")
                return False
                
            return True
            
        except Exception as e:
            logger.error(f"Audio conversion error: {str(e)}")
            return False

    def post(self, request, *args, **kwargs):
        audio_file = request.FILES.get('audio')
        if not audio_file:
            return Response({"error": "Missing audio file"}, status=400)
        
        # Check for empty file
        if audio_file.size == 0:
            return Response({"error": "Audio file is empty"}, status=400)

        input_tmp = None
        output_tmp = None
        
        try:
            # Save uploaded file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.webm') as tmp:
                for chunk in audio_file.chunks():
                    tmp.write(chunk)
                input_tmp = tmp.name

            # Create output WAV file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
                output_tmp = tmp.name

            # Convert to WAV
            if not self.convert_audio_to_wav(input_tmp, output_tmp):
                return Response(
                    {"error": "Audio conversion failed"},
                    status=400
                )

            # Configure Azure Speech
            audio_config = speechsdk.AudioConfig(filename=output_tmp)
            speech_config = speechsdk.SpeechConfig(
                subscription=settings.AZURE_SPEECH_KEY,
                region=settings.AZURE_SPEECH_REGION
            )
            speech_config.speech_recognition_language = "en-US"
            
            # Create recognizer
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config,
                audio_config=audio_config
            )
            
            # Perform recognition
            result = recognizer.recognize_once_async().get()

            # Process results
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return Response({"text": result.text})
            
            elif result.reason == speechsdk.ResultReason.NoMatch:
                return Response(
                    {"error": "No speech recognized"},
                    status=400
                )
            
            else:
                cancellation = result.cancellation_details
                error_msg = f"Speech recognition failed: {cancellation.reason}"
                if cancellation.error_details:
                    error_msg += f" - {cancellation.error_details}"
                return Response(
                    {"error": error_msg},
                    status=500
                )

        except Exception as e:
            logger.error(f"Speech-to-text error: {str(e)}")
            return Response(
                {"error": "Speech recognition service error"},
                status=500
            )
        
        finally:
            # Clean up with retries and delays
            for temp_file in [input_tmp, output_tmp]:
                if temp_file and os.path.exists(temp_file):
                    self.safe_remove_file(temp_file)

    def safe_remove_file(self, path, max_retries=5, delay=0.3):
        """Safely remove file with retries and delays"""
        for i in range(max_retries):
            try:
                os.remove(path)
                return
            except Exception as e:
                logger.warning(f"File removal attempt {i+1} failed: {str(e)}")
                time.sleep(delay)
        logger.error(f"Could not remove {path} after {max_retries} attempts")


class SubmitAnswerView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, interview_id):
        logger.info(f"SubmitAnswerView started for interview {interview_id}")
        
        try:
            # Extract data from request
            answer_text = request.data.get('answer_text', '').strip()
            audio_file = request.FILES.get('answer_audio')
            video_frame = request.FILES.get('video_frame')
            question_index = int(request.data.get('question_index', 0))
            
            logger.debug(f"Received answer for question {question_index}: {answer_text[:50]}...")
            logger.debug(f"Audio file: {audio_file}, Video frame: {video_frame}")

            # Validation
            if not answer_text or len(answer_text) < 5:
                logger.warning("Answer too short")
                return Response(
                    {"error": "Answer is too short (minimum 5 characters)"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            try:
                # Find the interview
                interview = Interview.objects.get(id=interview_id, user=request.user)
                logger.debug(f"Found interview for user {request.user.id}")
            except Interview.DoesNotExist:
                logger.error(f"Interview not found: {interview_id}")
                return Response(
                    {"error": "Interview not found"}, 
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Get current question
            current_question = interview.questions.filter(order=question_index).first()
            if not current_question:
                logger.error(f"Question not found at index {question_index}")
                return Response(
                    {"error": f"Question at index {question_index} not found"}, 
                    status=status.HTTP_404_NOT_FOUND
                )
            
            logger.debug(f"Current question: {current_question.text[:50]}...")

            # Create answer record
            answer = Answer.objects.create(
                question=current_question,
                text=answer_text,
                created_at=timezone.now()
            )
            logger.info(f"Created answer ID: {answer.id}")
            
            # Save media files if they exist
            if audio_file:
                answer.audio.save(f"answer_{answer.id}.webm", audio_file)
                logger.debug("Saved audio file")
            
            if video_frame:
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
                logger.debug("Saved video frame")
            
            try:
                # Score the answer
                scorer = EnhancedGroqScorer()
                scoring_result = scorer.score_answer(
                    question=current_question.text,
                    answer=answer_text,
                    job_description=interview.application.job_description,
                    difficulty=current_question.difficulty
                )
                logger.debug(f"Scoring result: {scoring_result}")
                
                if 'overall_score' in scoring_result:
                    answer.score = scoring_result['overall_score']
                    answer.feedback = json.dumps({
                        'detailed_scores': scoring_result.get('detailed_scores', {}),
                        'strengths': scoring_result.get('strengths', []),
                        'weaknesses': scoring_result.get('weaknesses', []),
                        'suggestions': scoring_result.get('suggestions', []),
                        'reason': scoring_result.get('reason', '')
                    })
                    
                    # Placeholder for media analysis scores
                    if audio_file:
                        answer.audio_score = min(10, max(1, scoring_result['overall_score']))
                    if video_frame:
                        answer.video_score = min(10, max(1, scoring_result['overall_score']))
                    
                    answer.save()
                    logger.info(f"Answer scored: {answer.score}")
                    
                    # Update interview's total score
                    all_answers = Answer.objects.filter(
                        question__interview=interview, 
                        score__isnull=False
                    )
                    
                    if all_answers.exists():
                        avg_score = all_answers.aggregate(
                            avg_score=models.Avg('score')
                        )['avg_score'] or 0
                        interview.total_score = avg_score
                        interview.questions_completed = all_answers.count()
                        interview.save()
                        logger.debug(f"Updated interview score: {avg_score}")
                    
                    # Check if interview is complete
                    if question_index >= 14:
                        interview.status = 'completed'
                        interview.end_time = timezone.now()
                        interview.save()
                        logger.info("Interview completed")
                        
                        return Response({
                            "score": scoring_result['overall_score'],
                            "feedback": scoring_result.get('reason', ''),
                            "completed": True,
                            "total_score": interview.total_score
                        })
                    
                    # Generate next question
                    logger.info("Generating next question")
                    next_question = self._generate_next_question(
                        interview, 
                        scoring_result,
                        question_index
                    )
                    
                    return Response({
                        "score": scoring_result['overall_score'],
                        "detailed_scores": scoring_result.get('detailed_scores', {}),
                        "feedback": scoring_result.get('reason', ''),
                        "next_question": next_question,
                        "completed": False
                    })
                
                else:
                    logger.error(f"Scoring failed: {scoring_result}")
                    return Response(
                        {"error": "Failed to score the answer. Please try again."},
                        status=status.HTTP_503_SERVICE_UNAVAILABLE
                    )
                    
            except Exception as scoring_error:
                logger.exception(f"Scoring failed: {str(scoring_error)}")
                return Response(
                    {"error": "Scoring service unavailable. Your answer has been saved."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE
                )
                
        except Exception as e:
            logger.exception(f"Answer submission error: {str(e)}")
            return Response(
                {"error": "An internal server error occurred. Please try again."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _generate_next_question(self, interview, scoring_result, current_index):
        """Generate the next question based on performance"""
        try:
            # Get previous scores
            previous_answers = Answer.objects.filter(
                question__interview=interview,
                score__isnull=False
            ).order_by('question__order')
            
            previous_scores = list(previous_answers.values_list('score', flat=True))
            logger.debug(f"Previous scores: {previous_scores}")
            
            # Determine difficulty
            if not previous_scores:
                difficulty = "medium"
                logger.debug("No previous scores, using medium difficulty")
            else:
                # Calculate average of last 2-3 scores
                num_recent = min(3, len(previous_scores))
                recent_scores = previous_scores[-num_recent:]
                avg_recent = sum(recent_scores) / len(recent_scores)
                logger.debug(f"Recent scores avg: {avg_recent}")
                
                if avg_recent >= 8:
                    difficulty = "hard"
                elif avg_recent >= 5:
                    difficulty = "medium"
                else:
                    difficulty = "easy"
                
                logger.info(f"Selected difficulty: {difficulty}")

            # Get previous questions
            previous_questions = list(
                interview.questions.values_list('text', flat=True)
            )
            
            # Generate new question
            generator = GroqQuestionGenerator()
            question_text = generator.generate_question(
                job_description=interview.application.job_description,
                difficulty=difficulty,
                previous_questions=previous_questions,
                previous_scores=previous_scores
            )
            
            # Validate question
            if not question_text or len(question_text) < 10:
                raise ValueError("Generated question is invalid")
                
            # Create question object
            order = current_index + 1
            question = Question.objects.create(
                interview=interview,
                text=question_text,
                difficulty=difficulty,
                order=order,
                is_predefined=False
            )
            logger.info(f"Generated new question: {question_text[:50]}...")
            
            return {
                "id": str(question.id),
                "text": question.text,
                "difficulty": question.difficulty,
                "is_predefined": question.is_predefined
            }
            
        except Exception as e:
            logger.exception(f"Question generation failed: {str(e)}")
            
            # Fallback question
            order = current_index + 1
            fallback_text = (
                "Based on your previous answer, how would you approach a similar "
                "problem in a more complex scenario?"
            )
            
            question = Question.objects.create(
                interview=interview,
                text=fallback_text,
                difficulty="medium",
                order=order,
                is_predefined=False
            )
            
            return {
                "id": str(question.id),
                "text": question.text,
                "difficulty": question.difficulty,
                "is_predefined": question.is_predefined
            }

class InterviewResultView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, interview_id):
        try:
            interview = Interview.objects.get(id=interview_id, user=request.user)
            answers = Answer.objects.filter(
                question__interview=interview
            ).select_related('question').order_by('question__order')
            
            # Calculate comprehensive results
            result = {
                "interview_id": str(interview.id),
                "total_score": interview.total_score or 0,
                "status": interview.status,
                "duration": self._calculate_duration(interview),
                "scores": {
                    "content": [],
                    "voice": [],
                    "facial": []
                },
                "questions_data": [],
                "performance_summary": self._generate_performance_summary(answers)
            }
            
            for answer in answers:
                # Parse detailed feedback
                try:
                    feedback_data = json.loads(answer.feedback) if answer.feedback else {}
                except:
                    feedback_data = {}
                
                result["scores"]["content"].append(answer.score or 0)
                result["scores"]["voice"].append(answer.audio_score or 0)
                result["scores"]["facial"].append(answer.video_score or 0)
                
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
    
    def _calculate_duration(self, interview):
        """Calculate interview duration in minutes"""
        if interview.end_time and interview.start_time:
            duration = interview.end_time - interview.start_time
            return int(duration.total_seconds() / 60)
        return 0
    
    def _generate_performance_summary(self, answers):
        """Generate performance summary and insights"""
        if not answers:
            return {}
        
        scores = [a.score for a in answers if a.score is not None]
        if not scores:
            return {}
        
        avg_score = sum(scores) / len(scores)
        
        # Performance trend
        if len(scores) >= 3:
            early_avg = sum(scores[:3]) / 3
            late_avg = sum(scores[-3:]) / 3
            trend = "improving" if late_avg > early_avg + 0.5 else "declining" if late_avg < early_avg - 0.5 else "consistent"
        else:
            trend = "consistent"
        
        # Difficulty performance
        difficulty_performance = {}
        for answer in answers:
            if answer.score is not None:
                diff = answer.question.difficulty
                if diff not in difficulty_performance:
                    difficulty_performance[diff] = []
                difficulty_performance[diff].append(answer.score)
        
        for diff in difficulty_performance:
            difficulty_performance[diff] = sum(difficulty_performance[diff]) / len(difficulty_performance[diff])
        
        return {
            "average_score": round(avg_score, 1),
            "performance_trend": trend,
            "difficulty_performance": difficulty_performance,
            "total_questions": len(answers),
            "completion_rate": 100 if len(answers) >= 15 else round((len(answers) / 15) * 100, 1)
        }