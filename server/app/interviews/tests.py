# interviews/tests.py
from django.test import TestCase
from unittest.mock import patch
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from interview_applications.models import Application
from .models import Interview, Question, Answer

User = get_user_model()

class InterviewFlowTests(APITestCase):

    def setUp(self):
        """Set up the necessary objects for testing the interview flow."""
        self.user = User.objects.create_user(email='testuser@example.com', password='testpassword123')
        # We must create a related Application object as the models require it.
        self.application = Application.objects.create(
            user=self.user,
            job_title='Backend Developer',
            company_name='AI Corp',
            job_description='Looking for a skilled Python developer for our AI team.'
        )
        self.interview = Interview.objects.create(
            user=self.user,
            application=self.application,
            status='in_progress'
        )
        self.initial_question = Question.objects.create(
            interview=self.interview,
            text="Tell us about yourself.",
            difficulty="easy",
            order=0,
            is_predefined=True
        )
        self.client.login(email='testuser@example.com', password='testpassword123')

    @patch('interviews.views.EnhancedQuestionGenerator.generate_question')
    @patch('interviews.views.EnhancedGroqScorer.score_answer')
    def test_submit_answer_and_get_next_question(self, mock_score_answer, mock_generate_question):
        """
        Test the complete flow of submitting an answer and receiving the next question.
        This test mocks the external API calls to Groq and the question generator.
        """
        # --- Mock External Services ---
        # Mock the response from the Groq scoring API.
        mock_score_answer.return_value = {
            "overall_score": 8,
            "detailed_scores": {"relevance": 9, "completeness": 8, "clarity": 8, "technical_depth": 7},
            "strengths": ["Clear and concise."],
            "weaknesses": ["Lacks specific examples."],
            "suggestions": ["Try to include a specific project example."],
            "reason": "A solid, high-level answer."
        }
        # Mock the response from the LLM question generation API.
        mock_generate_question.return_value = "Can you describe your experience with RESTful APIs?"

        # --- Prepare API Call ---
        # The URL for submitting an answer, including the interview ID.
        url = reverse('submit-answer', kwargs={'interview_id': self.interview.id})
        
        # The data payload sent from the frontend.
        payload = {
            'question_index': 0,
            'answer_text': 'I am a passionate developer with extensive experience in building scalable backend systems.',
        }

        # --- Execute ---
        # Make the POST request to the submit-answer endpoint.
        response = self.client.post(url, payload, format='multipart')

        # --- Assert ---
        # 1. Verify the HTTP response.
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['completed'])
        self.assertEqual(response.data['score'], 8)
        self.assertIn('next_question', response.data)
        
        # 2. Verify the content of the next question.
        next_question_data = response.data['next_question']
        self.assertEqual(next_question_data['text'], "Can you describe your experience with RESTful APIs?")
        # The difficulty should be 'medium' because the score (8) is >= 5.
        self.assertEqual(next_question_data['difficulty'], 'medium')

        # 3. Verify the database state after the call.
        self.interview.refresh_from_db()
        # The total number of questions should now be 2 (the initial one + the new one).
        self.assertEqual(self.interview.questions.count(), 2)
        # The interview's overall score should be updated.
        self.assertEqual(self.interview.total_score, 8)
        
        # Check that the new question was saved correctly.
        new_question = Question.objects.filter(interview=self.interview, order=1).first()
        self.assertIsNotNone(new_question)
        self.assertEqual(new_question.text, "Can you describe your experience with RESTful APIs?")

        # Check that the answer was saved correctly and linked to the initial question.
        saved_answer = Answer.objects.filter(question=self.initial_question).first()
        self.assertIsNotNone(saved_answer)
        self.assertEqual(saved_answer.text, payload['answer_text'])
        self.assertEqual(saved_answer.score, 8)