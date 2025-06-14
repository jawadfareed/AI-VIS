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
    path('result/<uuid:interview_id>/', views.InterviewResultView.as_view(), name='interview-result'),
    path("all_results/", views.AllInterviewResultsView.as_view(), name="all-interview-results"),

]
urlpatterns += router.urls