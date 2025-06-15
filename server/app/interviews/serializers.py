# interviews/serializers.py
from rest_framework import serializers
from .models import Interview, InterviewResult, Question, Answer

class QuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Question
        fields = '__all__'
        read_only_fields = ('interview', 'order', 'created_at')

class AnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Answer
        fields = '__all__'
        read_only_fields = ('question', 'created_at')

class InterviewSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)
    interview_id = serializers.UUIDField(source='id', read_only=True)
    
    class Meta:
        model = Interview
        fields = ['interview_id', 'application', 'user', 'start_time', 'questions']
        read_only_fields = ('user', 'start_time', 'status', 'total_score')

class InterviewResultSerializer(serializers.ModelSerializer):
    interview_id   = serializers.UUIDField(source='interview.id',            read_only=True)
    application_id = serializers.UUIDField(source='application.id',           read_only=True)
    user_id        = serializers.UUIDField(source='user.id',                  read_only=True)
    user_name      = serializers.CharField(source='user.name',                read_only=True)  
    job_id         = serializers.UUIDField(source='application.job.id',       read_only=True)
    job_title      = serializers.CharField(source='application.job.title',   read_only=True)
    company_name  = serializers.CharField(source='application.job.company.name', read_only=True)
    company_id     = serializers.UUIDField(source='application.job.company.id', read_only=True)

    class Meta:
        model = InterviewResult
        fields = [
            'interview_id',
            'application_id',
            'user_id',
            'user_name',
            'job_id',
            'job_title',
            'company_id',
            'company_name',
            'question_results',
            'avg_content_score',
            'avg_voice_score',
            'avg_facial_score',
            'final_combined_score',
            'created_at',
        ]
        read_only_fields = fields
