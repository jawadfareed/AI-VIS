# jobs/serializers.py
from rest_framework import serializers
from .models import Job
from users.models import User
from interview_applications.models import Application  

class JobSerializer(serializers.ModelSerializer):
    employment_type = serializers.ChoiceField(choices=Job.EMPLOYMENT_TYPES)
    experience_level = serializers.ChoiceField(choices=Job.EXPERIENCE_LEVELS)
    company_name = serializers.SerializerMethodField()
    application_count = serializers.SerializerMethodField()  # ✅ NEW FIELD

    class Meta:
        model = Job
        fields = [
            'id', 'company', 'title', 'department', 'location',
            'employment_type', 'experience_level', 'salary',
            'description', 'requirements', 'benefits', 'created_at',
            'company_name', 'application_count'  # ✅ include it here
        ]
        extra_kwargs = {
            'company': {'read_only': True},
            'created_at': {'read_only': True},
        }

    def get_company_name(self, obj):
        try:
            return obj.company.company_profile.company_name
        except User.company_profile.RelatedObjectDoesNotExist:
            return "Company"
        
    def get_application_count(self, obj):  
            return Application.objects.filter(job=obj).count()

    def validate_employment_type(self, value):
        return value.lower()

    def create(self, validated_data):
        validated_data['company'] = self.context['request'].user
        return super().create(validated_data)
