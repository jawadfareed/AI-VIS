# interview_applications/serializers.py
import uuid
from rest_framework import serializers
from .models import Application
from jobs.serializers import JobSerializer

class ApplicationSerializer(serializers.ModelSerializer):
    job_details = JobSerializer(source='job', read_only=True)
    missing_skills = serializers.SerializerMethodField()
    user_name = serializers.SerializerMethodField()  # ✅ Add this line

    class Meta:
        model = Application
        fields = '__all__'  # This includes `user_name` now
        read_only_fields = ['id', 'user', 'status', 'match_score', 'missing_skills', 'feedback']

    def get_missing_skills(self, obj):
        if obj.missing_skills:
            return obj.missing_skills.split(', ')
        return []

    def get_user_name(self, obj):
        # ✅ Adjust this based on your User model's name field
        return obj.user.name if hasattr(obj.user, "name") else str(obj.user)

class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['job', 'cv']
        
class EligibilityCheckSerializer(serializers.Serializer):
    cv = serializers.FileField()
    job = serializers.IntegerField(min_value=1) 
    
# serializers.py
class ScheduleInterviewSerializer(serializers.Serializer):
    cv = serializers.FileField()
    job = serializers.IntegerField()
    interview_date = serializers.DateField()
    interview_time = serializers.CharField()
