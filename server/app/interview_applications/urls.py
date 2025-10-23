# applications/urls.py
from django.urls import path
from .views import (
    AllApplicationsView,
    ApplicationCreateView,
    ApplicationListView,
    ApplicationDetailView,
    ApplicationUpdateView,
    ApplicationDeleteView,
    ApplicationsByCompanyView,
    CheckEligibilityView,
    ScheduleInterviewView,
    ApplicationsByUserIDView,
    ScheduledInterviewsByCompany,
    DetailedCVScoringView,
)

app_name = 'applications'

urlpatterns = [
    path('create/', ApplicationCreateView.as_view(), name='create_application'),
    path('', ApplicationListView.as_view(), name='application_list'),
    path('user/<int:user_id>/', ApplicationsByUserIDView.as_view(), name='user_applications_by_id'),
    path('<uuid:pk>/', ApplicationDetailView.as_view(), name='application_detail'),
    path('update/<uuid:pk>/', ApplicationUpdateView.as_view(), name='application_update'),
    path('<uuid:pk>/delete/', ApplicationDeleteView.as_view(), name='application_delete'),
    path('check-eligibility/', CheckEligibilityView.as_view(), name='check_eligibility'),
    path('detailed-scoring/', DetailedCVScoringView.as_view(), name='detailed_cv_scoring'),
    path('schedule-interview/', ScheduleInterviewView.as_view(), name='schedule_interview'),
    path('all/', AllApplicationsView.as_view(), name='all_applications'),
    path('company/<int:company_id>/', ApplicationsByCompanyView.as_view(), name='applications_by_company'),
    path('company/<int:company_id>/interviews/scheduled/', ScheduledInterviewsByCompany.as_view(), name='scheduled_interviews_by_company'),

]