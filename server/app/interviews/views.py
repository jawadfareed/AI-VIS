import logging
import os
import json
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

logger = logging.getLogger(__name__)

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

class EnhancedQuestionGenerator:
    """Enhanced question generation with better context awareness"""
    
    def __init__(self):
        self.api_url = "https://api-inference.huggingface.co/models/meta-llama/Meta-Llama-3-8B-Instruct"
        self.headers = {
            "Authorization": f"Bearer {settings.HF_TOKEN}",
            "Content-Type": "application/json"
        }
        
        # Question templates for fallback
        self.question_templates = {
            "easy": [
                "Tell me about your experience with {skill}.",
                "How would you explain {concept} to a non-technical person?",
                "What interests you most about {domain}?",
                "Describe a project where you used {technology}."
            ],
            "medium": [
                "How would you approach solving {problem_type} problems?",
                "What are the trade-offs between {option1} and {option2}?",
                "Describe a challenging situation you faced with {technology} and how you resolved it.",
                "How do you ensure {quality_aspect} in your work?"
            ],
            "hard": [
                "Design a system that can handle {scale_requirement}.",
                "How would you optimize {performance_aspect} in a large-scale application?",
                "Explain the architectural decisions you would make for {complex_scenario}.",
                "How would you troubleshoot {complex_problem} in a production environment?"
            ]
        }
    
    def generate_question(self, job_description, difficulty, previous_questions, previous_scores=None):
        """
        Generate contextually relevant questions based on performance
        """
        try:
            # Analyze previous performance to adjust question focus
            focus_areas = self._analyze_performance_trends(previous_scores) if previous_scores else []
            
            # Extract key skills from job description
            key_skills = self._extract_key_skills(job_description)
            
            prompt = self._build_generation_prompt(
                job_description, difficulty, previous_questions, focus_areas, key_skills
            )
            
            payload = {
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": 150,
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "do_sample": True,
                    "return_full_text": False,
                    "repetition_penalty": 1.2
                }
            }
            
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            
            if isinstance(result, list) and len(result) > 0:
                generated_text = result[0].get('generated_text', '').strip()
                question = self._clean_generated_question(generated_text)
                
                if self._validate_question(question, previous_questions):
                    return question
            
            # Fallback to template-based generation
            return self._generate_template_question(job_description, difficulty, key_skills)
            
        except Exception as e:
            logger.error(f"Question generation failed: {e}")
            return self._generate_template_question(job_description, difficulty, [])
    
    def _build_generation_prompt(self, job_description, difficulty, previous_questions, focus_areas, key_skills):
        """Build a comprehensive prompt for question generation"""
        
        focus_text = f"Focus on: {', '.join(focus_areas)}" if focus_areas else ""
        skills_text = f"Key skills: {', '.join(key_skills[:5])}" if key_skills else ""
        
        prompt = f"""
        <|begin_of_text|>
        <|start_header_id|>system<|end_header_id|>
        You are an expert technical interviewer creating {difficulty}-level questions.
        
        Job Description: {job_description[:800]}
        {skills_text}
        {focus_text}
        
        Previous questions asked: {', '.join(previous_questions[-3:]) if previous_questions else 'None'}
        
        Generate ONE unique, specific interview question that:
        1. Matches {difficulty} difficulty level
        2. Is relevant to the job requirements
        3. Hasn't been asked before
        4. Encourages detailed, thoughtful responses
        5. Tests practical knowledge and experience
        
        Return ONLY the question text, no additional commentary.
        <|eot_id|>
        <|start_header_id|>assistant<|end_header_id|>
        """
        
        return prompt
    
    def _extract_key_skills(self, job_description):
        """Extract key technical skills from job description"""
        # Common technical skills and technologies
        skill_keywords = [
            'python', 'javascript', 'java', 'react', 'node.js', 'sql', 'mongodb',
            'aws', 'docker', 'kubernetes', 'git', 'agile', 'scrum', 'api',
            'microservices', 'machine learning', 'data analysis', 'testing',
            'ci/cd', 'devops', 'cloud', 'security', 'performance', 'scalability'
        ]
        
        job_lower = job_description.lower()
        found_skills = [skill for skill in skill_keywords if skill in job_lower]
        
        return found_skills[:10]  # Return top 10 skills
    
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
        self.speech_config.set_property(
            speechsdk.PropertyId.Speech_LogFilename, 
            "logs/azure_speech.log"
        )

    def speech_to_text_enhanced(self, audio_file):
        try:
            # Convert WebM to WAV
            wav_audio = self._convert_webm_to_wav(audio_file)
            
            # Create audio config from memory
            audio_config = speechsdk.audio.AudioConfig(filename=wav_audio)
            
            # Create recognizer
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            # Create in-memory file-like object
            audio_buffer = io.BytesIO()
            for chunk in audio_file.chunks():
                audio_buffer.write(chunk)
            audio_buffer.seek(0)
            
            # Create audio stream
            audio_stream = speechsdk.audio.PushAudioInputStream()
            audio_writer = speechsdk.audio.AudioStreamWriter(audio_stream)
            audio_writer.write(audio_buffer.read())
            audio_writer.close()
            
            audio_config = speechsdk.audio.AudioConfig(stream=audio_stream)
            
            # Create recognizer
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            # Perform recognition
            result = recognizer.recognize_once()
            
            # Process results
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return {
                    "text": result.text,
                    "confidence": result.confidence,
                    "status": "success"
                }
            elif result.reason == speechsdk.ResultReason.NoMatch:
                return {
                    "text": "",
                    "error": "No speech detected",
                    "status": "no_speech"
                }
            else:
                return {
                    "text": "",
                    "error": "Recognition failed",
                    "status": "error"
                }
                
        except Exception as e:
            logger.error(f"Speech recognition error: {str(e)}")
            return {
                "text": "",
                "error": str(e),
                "status": "error"
            }
    def _convert_webm_to_wav(self, webm_file):
        """Convert WebM to WAV format using pydub"""
        from pydub import AudioSegment
        
        # Create in-memory file
        webm_audio = AudioSegment.from_file(webm_file, format="webm")
        wav_buffer = io.BytesIO()
        webm_audio.export(wav_buffer, format="wav")
        wav_buffer.seek(0)
        return wav_buffer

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
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            if 'audio' not in request.FILES:
                return Response(
                    {"error": "No audio file provided"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            audio_file = request.FILES['audio']
            
            # Use enhanced speech service
            speech_service = EnhancedSpeechService()
            result = speech_service.speech_to_text_enhanced(audio_file)
            
            if result['status'] == 'success':
                return Response({
                    "text": result['text'],
                    "confidence": result['confidence'],
                    "duration": result.get('duration', 0)
                }, status=status.HTTP_200_OK)
            
            elif result['status'] == 'no_speech':
                return Response({
                    "text": "",
                    "confidence": 0.0,
                    "error": result['error'],
                }, status=status.HTTP_200_OK)  # Still return 200 but with empty text
            
            else:
                logger.error(f"STT Error: {result.get('error', 'Unknown error')}")
                return Response({
                    "text": result['text'],
                    "confidence": result.get('confidence', 0.0),
                    "status": result['status'],
                    "error": result.get('error', '')
                }, status=status.HTTP_200_OK)
                
        except Exception as e:
            logger.error(f"STT endpoint error: {e}")
            return Response(
                {
                    "text": "",
                    "confidence": 0.0,
                    "error": "Internal server error"
                },
                status=status.HTTP_200_OK  # Always return 200
            )

class SubmitAnswerView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            # Extract data from request
            interview_id = request.data.get('interview_id')
            question_id = request.data.get('question_id')
            answer_text = request.data.get('answer_text', '').strip()
            audio_file = request.FILES.get('answer_audio')
            video_frame = request.FILES.get('video_frame')
            question_index = int(request.data.get('question_index', 0))
            
            # Validation
            if not interview_id:
                return Response({"error": "Interview ID is required"}, status=400)
            
            if not answer_text:
                return Response({"error": "Answer text is required"}, status=400)
            
            if len(answer_text) < 5:
                return Response({"error": "Answer too short (minimum 5 characters)"}, status=400)
            
            try:
                interview = Interview.objects.get(id=interview_id, user=request.user)
            except Interview.DoesNotExist:
                return Response({"error": "Interview not found"}, status=404)
            
            # Get current question
            current_question = interview.questions.filter(order=question_index).first()
            if not current_question:
                return Response({"error": "Question not found"}, status=404)
            
            # Create answer record
            answer = Answer.objects.create(
                question=current_question,
                text=answer_text,
                created_at=timezone.now()
            )
            
            # Save media files
            if audio_file:
                answer.audio.save(f"answer_{answer.id}.webm", audio_file)
            
            if video_frame:
                answer.video_frame.save(f"frame_{answer.id}.jpg", video_frame)
            
            # Enhanced scoring
            scorer = EnhancedGroqScorer()
            scoring_result = scorer.score_answer(
                question=current_question.text,
                answer=answer_text,
                job_description=interview.application.job_description,
                difficulty=current_question.difficulty
            )
            
            # Save scoring results
            if 'overall_score' in scoring_result:
                answer.score = scoring_result['overall_score']
                answer.feedback = json.dumps({
                    'detailed_scores': scoring_result.get('detailed_scores', {}),
                    'strengths': scoring_result.get('strengths', []),
                    'weaknesses': scoring_result.get('weaknesses', []),
                    'suggestions': scoring_result.get('suggestions', []),
                    'reason': scoring_result.get('reason', '')
                })
                
                # Mock media analysis (replace with actual implementation)
                if audio_file:
                    answer.audio_score = min(10, max(1, scoring_result['overall_score'] + 
                                                   (hash(answer_text) % 3 - 1)))
                
                if video_frame:
                    answer.video_score = min(10, max(1, scoring_result['overall_score'] + 
                                                   (hash(answer_text) % 3 - 1)))
                
                answer.save()
                
                # Update interview total score
                total_answers = interview.questions.filter(answers__isnull=False).count()
                if total_answers > 0:
                    avg_score = Answer.objects.filter(
                        question__interview=interview,
                        score__isnull=False
                    ).aggregate(avg_score=models.Avg('score'))['avg_score'] or 0
                    
                    interview.total_score = avg_score
                    interview.save()
                
                # Check if interview is complete
                if question_index >= 14:  # 15 questions total (0-14)
                    interview.status = 'completed'
                    interview.end_time = timezone.now()
                    interview.save()
                    
                    return Response({
                        "score": scoring_result['overall_score'],
                        "detailed_scores": scoring_result.get('detailed_scores', {}),
                        "feedback": scoring_result.get('reason', ''),
                        "completed": True,
                        "total_score": interview.total_score
                    })
                
                # Generate next question
                next_question = self._generate_next_question(interview, scoring_result)
                
                return Response({
                    "score": scoring_result['overall_score'],
                    "detailed_scores": scoring_result.get('detailed_scores', {}),
                    "feedback": scoring_result.get('reason', ''),
                    "next_question": next_question,
                    "completed": False
                })
            
            else:
                return Response({
                    "error": scoring_result.get('error', 'Scoring failed')
                }, status=500)
                
        except Exception as e:
            logger.error(f"Answer submission error: {e}")
            return Response({"error": "Internal server error"}, status=500)
    
    def _generate_next_question(self, interview, scoring_result):
        """Generate the next question based on performance"""
        try:
            # Determine difficulty for next question
            current_score = scoring_result.get('overall_score', 5)
            previous_scores = list(Answer.objects.filter(
                question__interview=interview,
                score__isnull=False
            ).values_list('score', flat=True))
            
            if len(previous_scores) >= 2:
                avg_recent = sum(previous_scores[-2:]) / 2
                if avg_recent >= 8:
                    difficulty = "hard"
                elif avg_recent >= 6:
                    difficulty = "medium"
                else:
                    difficulty = "easy"
            else:
                if current_score >= 7:
                    difficulty = "medium"
                else:
                    difficulty = "easy"
            
            # Get previous questions to avoid repetition
            previous_questions = list(interview.questions.values_list('text', flat=True))
            
            # Generate new question
            generator = EnhancedQuestionGenerator()
            question_text = generator.generate_question(
                job_description=interview.application.job_description,
                difficulty=difficulty,
                previous_questions=previous_questions,
                previous_scores=previous_scores
            )
            
            # Create new question
            order = interview.questions.count()
            question = Question.objects.create(
                interview=interview,
                text=question_text,
                difficulty=difficulty,
                order=order,
                is_predefined=False
            )
            
            return {
                "id": str(question.id),
                "text": question.text,
                "difficulty": question.difficulty,
                "order": question.order
            }
            
        except Exception as e:
            logger.error(f"Question generation error: {e}")
            # Fallback question
            order = interview.questions.count()
            question = Question.objects.create(
                interview=interview,
                text="Tell me about a challenging project you've worked on and how you overcame the difficulties.",
                difficulty="medium",
                order=order,
                is_predefined=False
            )
            
            return {
                "id": str(question.id),
                "text": question.text,
                "difficulty": question.difficulty,
                "order": question.order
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
