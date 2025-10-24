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
    path('facial-analysis/', views.DetailedFacialAnalysisView.as_view(), name='detailed-facial-analysis'),
    path('realtime-analysis/', views.RealtimeFacialAnalysisView.as_view(), name='realtime-facial-analysis'),
    path('question-score/<str:question_id>/', views.QuestionSpecificScoringView.as_view(), name='question-specific-scoring'),
    path('end-question/<str:question_id>/', views.QuestionSpecificScoringView.as_view(), name='end-question-tracking'),
    path('all-question-scores/', views.AllQuestionScoresView.as_view(), name='all-question-scores'),
    path('reset-tracking/', views.ResetQuestionTrackingView.as_view(), name='reset-question-tracking'),
    path('<uuid:interview_id>/submit-answer/', views.SubmitAnswerView.as_view(), name='submit-answer'),
    path("<uuid:interview_id>/result/",views.InterviewResultView.as_view(),name="interview-result"),
    path("results/",views.AllInterviewResultsView.as_view(),name="all-interview-results"),
    path('candidate/<int:user_id>/results/',views.CandidateResultsView.as_view(),name='candidate-results'),  
    path('company/<int:company_id>/results/',views.CompanyResultsView.as_view(),name='company-results'),
    ]
urlpatterns += router.urls