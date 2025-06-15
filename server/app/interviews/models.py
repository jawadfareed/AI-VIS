# interviews/models.py
import uuid
import os
from django.db import models
from django.contrib.auth import get_user_model
from interview_applications.models import Application

User = get_user_model()

def interview_video_path(instance, filename):
    return f'interviews/videos/{instance.question.interview.id}/{filename}'

def interview_audio_path(instance, filename):
    return f'interviews/audio/{instance.question.interview.id}/{filename}'

class Interview(models.Model):
    STATUS_CHOICES = (
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name='interviews'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='interviews')
    start_time = models.DateTimeField(auto_now_add=True)
    end_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    total_score = models.FloatField(default=0)
    feedback = models.TextField(blank=True, null=True)
    
    # Enhanced fields for better tracking
    duration_minutes = models.IntegerField(default=0)
    questions_completed = models.IntegerField(default=0)
    average_response_time = models.FloatField(default=0)  
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'interviews_interview'
        ordering = ['-created_at']

    def __str__(self):
        return f"Interview for {self.application.job_title} - {self.user.email}"
    
    def calculate_completion_percentage(self):
        """Calculate interview completion percentage"""
        total_questions = 12
        return min(100, (self.questions_completed / total_questions) * 100)
    
    def get_average_score(self):
        """Get average score across all answered questions"""
        answers = Answer.objects.filter(
            question__interview=self,
            score__isnull=False
        )
        if answers.exists():
            return answers.aggregate(avg_score=models.Avg('score'))['avg_score']
        return 0

class Question(models.Model):
    DIFFICULTY_CHOICES = (
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    )
    
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    order = models.PositiveIntegerField()
    is_predefined = models.BooleanField(default=False)
    
    # Enhanced fields for question tracking
    time_asked = models.DateTimeField(auto_now_add=True)
    expected_duration = models.IntegerField(default=120)  # Expected answer duration in seconds
    category = models.CharField(max_length=50, blank=True)  # e.g., 'technical', 'behavioral'
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        unique_together = ['interview', 'order']

    def __str__(self):
        return f"Q{self.order + 1}: {self.text[:50]}..."
    
    def get_answer(self):
        """Get the answer for this question"""
        return self.answers.first()

class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    text = models.TextField(blank=True, null=True)
    audio = models.FileField(upload_to=interview_audio_path, blank=True, null=True)
    video_frame = models.ImageField(upload_to=interview_video_path, blank=True, null=True)
    
    # Enhanced scoring fields
    score = models.FloatField(blank=True, null=True)  # Overall content score (0-10)
    audio_score = models.FloatField(blank=True, null=True)  # Voice analysis score (0-10)
    video_score = models.FloatField(blank=True, null=True)  # Facial/body language score (0-10)
    
    # Detailed scoring breakdown
    relevance_score = models.FloatField(blank=True, null=True)
    completeness_score = models.FloatField(blank=True, null=True)
    clarity_score = models.FloatField(blank=True, null=True)
    technical_depth_score = models.FloatField(blank=True, null=True)
    
    # Enhanced feedback and analysis
    feedback = models.TextField(blank=True, null=True)  # JSON formatted detailed feedback
    strengths = models.TextField(blank=True, null=True)  # JSON array of strengths
    weaknesses = models.TextField(blank=True, null=True)  # JSON array of weaknesses
    suggestions = models.TextField(blank=True, null=True)  # JSON array of suggestions
    
    # Timing and metadata
    response_time = models.IntegerField(default=0)  # Time taken to answer in seconds
    word_count = models.IntegerField(default=0)
    confidence_level = models.FloatField(default=0.0)  # STT confidence (0-1)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Answer to Q{self.question.order + 1} - Score: {self.score or 'N/A'}"
    
    def save(self, *args, **kwargs):
        # Auto-calculate word count
        if self.text:
            self.word_count = len(self.text.split())
        super().save(*args, **kwargs)
    
    def get_detailed_scores(self):
        """Get detailed scores as a dictionary"""
        return {
            'relevance': self.relevance_score or 0,
            'completeness': self.completeness_score or 0,
            'clarity': self.clarity_score or 0,
            'technical_depth': self.technical_depth_score or 0
        }
    
    def get_overall_performance(self):
        """Calculate overall performance including all scoring dimensions"""
        scores = []
        if self.score is not None:
            scores.append(self.score)
        if self.audio_score is not None:
            scores.append(self.audio_score)
        if self.video_score is not None:
            scores.append(self.video_score)
        
        return sum(scores) / len(scores) if scores else 0

# New model for tracking interview analytics
# class InterviewAnalytics(models.Model):
#     interview = models.OneToOneField(Interview, on_delete=models.CASCADE, related_name='analytics')
    
#     # Performance metrics
#     average_response_time = models.FloatField(default=0)
#     total_speaking_time = models.FloatField(default=0)
#     pause_frequency = models.FloatField(default=0)
    
#     # Engagement metrics
#     eye_contact_percentage = models.FloatField(default=0)
#     gesture_frequency = models.FloatField(default=0)
#     posture_score = models.FloatField(default=0)
    
#     # Voice analysis
#     average_speaking_pace = models.FloatField(default=0)  # words per minute
#     voice_clarity_score = models.FloatField(default=0)
#     emotional_stability = models.FloatField(default=0)
    
#     # Technical metrics
#     technical_vocabulary_usage = models.FloatField(default=0)
#     answer_structure_quality = models.FloatField(default=0)
    
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    
#     def __str__(self):
#         return f"Analytics for Interview {self.interview.id}"

class InterviewResult(models.Model):
    """
    Consolidated interview result:
      - Stores per-question breakdown in `question_results` JSON
      - Includes averaged scores
    """
    interview = models.OneToOneField(
        Interview,
        on_delete=models.CASCADE,
        related_name="result",
        primary_key=True,
        help_text="The interview this result belongs to (also serves as PK)."
    )
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="interview_results",
        help_text="The original application for which this interview was held."
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="interview_results",
        help_text="The candidate who took the interview."
    )

    # JSON list of per-question results:
    # [
    #   {
    #     "order": 0,
    #     "question": "What is X?",
    #     "answer": "...",
    #     "content_score": 7.5,
    #     "audio_score": 8.0,
    #     "video_score": 6.5
    #   }, ...
    # ]
    question_results = models.JSONField(
        default=list,
        blank=True,
        help_text="List of per-question breakdowns with scores and answers"
    )

    # Aggregated scores
    avg_content_score = models.FloatField(default=0, help_text="Average content score (0–10).")
    avg_voice_score   = models.FloatField(default=0, help_text="Average audio/emotion score (0–10).")
    avg_facial_score  = models.FloatField(default=0, help_text="Average video/facial score (0–10).")
    final_combined_score = models.FloatField(default=0, help_text="Overall combined score.")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "interviews_interview_result"
        ordering = ["-created_at"]
        verbose_name = "Interview Result"
        verbose_name_plural = "Interview Results"

    def __str__(self):
        return f"Result for Interview {self.interview_id} – Score {self.final_combined_score}"