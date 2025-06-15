# interviews/urls.py
from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'interviews', views.InterviewViewSet, basename='interview')

urlpatterns = [
    path('start/', views.InterviewViewSet.as_view({'post': 'start'}), name='interview-start'),
    path('tts/', views.TextToSpeechView.as_view(), name='text-to-speech'),
    path('stt/', views.SpeechToTextView.as_view(), name='speech-to-text'),
    path('<uuid:interview_id>/submit-answer/', views.SubmitAnswerView.as_view(), name='submit-answer'),
    path("<uuid:interview_id>/result/",views.InterviewResultView.as_view(),name="interview-result"),
    path("results/",views.AllInterviewResultsView.as_view(),name="all-interview-results"),
    path('candidate/<int:user_id>/results/',views.CandidateResultsView.as_view(),name='candidate-results'),  
    path('company/<int:company_id>/results/',views.CompanyResultsView.as_view(),name='company-results'),
    ]
urlpatterns += router.urls