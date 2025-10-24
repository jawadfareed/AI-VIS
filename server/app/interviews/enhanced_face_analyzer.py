"""
Enhanced Face Recognition and Scoring System
============================================

This module provides advanced facial analysis for interview scoring using multiple
computer vision techniques and behavioral analysis.

Features:
- Multi-modal facial analysis (landmarks, micro-expressions, attention)
- Advanced face detection (MTCNN, RetinaFace, MediaPipe)
- Behavioral analysis (eye contact, head movement, posture)
- Temporal emotion analysis
- Confidence scoring and reliability metrics
- Real-time performance optimization
- Question-specific scoring and tracking
- Real-time face detection with improved accuracy
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Tuple, Optional, Any
import mediapipe as mp
from collections import deque, Counter
import math
import time
import os

logger = logging.getLogger(__name__)

# Try to import advanced face detection models
try:
    from mtcnn import MTCNN
    MTCNN_AVAILABLE = True
except ImportError:
    MTCNN_AVAILABLE = False
    logger.warning("MTCNN not available. Install with: pip install mtcnn")

try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    DLIB_AVAILABLE = False
    logger.warning("dlib not available. Install with: pip install dlib")

try:
    from retinaface import RetinaFace
    RETINAFACE_AVAILABLE = True
except ImportError:
    RETINAFACE_AVAILABLE = False
    logger.warning("RetinaFace not available. Install with: pip install retinaface")


class QuestionSpecificTracker:
    """
    Tracks and manages question-specific scoring and analysis
    """
    
    def __init__(self):
        self.question_scores = {}  # question_id -> score history
        self.question_analyses = {}  # question_id -> analysis history
        self.current_question = None
        self.question_start_time = None
        
    def start_question(self, question_id: str, question_text: str = ""):
        """Start tracking a new question"""
        self.current_question = question_id
        self.question_start_time = time.time()
        
        if question_id not in self.question_scores:
            self.question_scores[question_id] = {
                'scores': deque(maxlen=100),  # Last 100 scores
                'analyses': deque(maxlen=50),  # Last 50 detailed analyses
                'question_text': question_text,
                'start_time': self.question_start_time,
                'total_frames': 0,
                'confidence_history': deque(maxlen=100)
            }
    
    def add_analysis(self, analysis_result: Dict):
        """Add analysis result for current question"""
        if not self.current_question:
            return
        
        question_data = self.question_scores[self.current_question]
        question_data['scores'].append(analysis_result.get('score', 5.0))
        question_data['analyses'].append(analysis_result)
        question_data['confidence_history'].append(analysis_result.get('confidence', 0.5))
        question_data['total_frames'] += 1
    
    def get_question_summary(self, question_id: str) -> Dict:
        """Get comprehensive summary for a specific question"""
        if question_id not in self.question_scores:
            return {}
        
        data = self.question_scores[question_id]
        scores = list(data['scores'])
        confidences = list(data['confidence_history'])
        
        if not scores:
            return {}
        
        # Calculate comprehensive metrics
        avg_score = np.mean(scores)
        score_consistency = 1.0 - np.std(scores) if len(scores) > 1 else 1.0
        avg_confidence = np.mean(confidences)
        
        # Calculate trend (improving, stable, declining)
        if len(scores) >= 10:
            recent_scores = scores[-5:]
            earlier_scores = scores[-10:-5]
            trend = 'improving' if np.mean(recent_scores) > np.mean(earlier_scores) else 'declining' if np.mean(recent_scores) < np.mean(earlier_scores) else 'stable'
        else:
            trend = 'insufficient_data'
        
        # Extract detailed analysis metrics
        analyses = list(data['analyses'])
        if analyses:
            engagement_scores = [a.get('landmark_analysis', {}).get('engagement_level', 0.5) for a in analyses]
            eye_contact_scores = [a.get('landmark_analysis', {}).get('eye_contact', 0.5) for a in analyses]
            attention_scores = [a.get('landmark_analysis', {}).get('attention_level', 0.5) for a in analyses]
            posture_scores = [a.get('behavioral_analysis', {}).get('posture_score', 0.5) for a in analyses]
        else:
            engagement_scores = eye_contact_scores = attention_scores = posture_scores = [0.5]
        
        return {
            'question_id': question_id,
            'question_text': data.get('question_text', ''),
            'total_frames_analyzed': data['total_frames'],
            'duration_seconds': time.time() - data['start_time'] if data['start_time'] else 0,
            'overall_score': round(avg_score, 2),
            'score_consistency': round(score_consistency, 2),
            'confidence': round(avg_confidence, 2),
            'trend': trend,
            'detailed_metrics': {
                'engagement': {
                    'average': round(np.mean(engagement_scores), 2),
                    'consistency': round(1.0 - np.std(engagement_scores), 2) if len(engagement_scores) > 1 else 1.0
                },
                'eye_contact': {
                    'average': round(np.mean(eye_contact_scores), 2),
                    'consistency': round(1.0 - np.std(eye_contact_scores), 2) if len(eye_contact_scores) > 1 else 1.0
                },
                'attention': {
                    'average': round(np.mean(attention_scores), 2),
                    'consistency': round(1.0 - np.std(attention_scores), 2) if len(attention_scores) > 1 else 1.0
                },
                'posture': {
                    'average': round(np.mean(posture_scores), 2),
                    'consistency': round(1.0 - np.std(posture_scores), 2) if len(posture_scores) > 1 else 1.0
                }
            },
            'score_distribution': {
                'min': round(min(scores), 2),
                'max': round(max(scores), 2),
                'median': round(np.median(scores), 2)
            }
        }
    
    def get_all_question_summaries(self) -> Dict:
        """Get summaries for all tracked questions"""
        summaries = {}
        for question_id in self.question_scores:
            summaries[question_id] = self.get_question_summary(question_id)
        return summaries
    
    def end_question(self):
        """End current question tracking"""
        self.current_question = None
        self.question_start_time = None
    
    def reset_all(self):
        """Reset all question tracking data"""
        self.question_scores.clear()
        self.question_analyses.clear()
        self.current_question = None
        self.question_start_time = None


class EnhancedFaceAnalyzer:
    """
    Advanced facial analysis system for interview scoring with real-time capabilities
    """
    
    def __init__(self):
        """Initialize the enhanced face analyzer"""
        self.mp_face_mesh = mp.solutions.face_mesh
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_pose = mp.solutions.pose
        
        # Initialize MediaPipe solutions with optimized settings for real-time
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.3,  # Lower threshold for real-time
            min_tracking_confidence=0.3
        )
        
        self.pose = self.mp_pose.Pose(
            static_image_mode=False,
            min_detection_confidence=0.3,
            min_tracking_confidence=0.3
        )
        
        # Initialize question-specific tracker
        self.question_tracker = QuestionSpecificTracker()
        
        # Initialize advanced face detectors
        self.mtcnn_detector = None
        self.dlib_predictor = None
        self.dlib_face_detector = None
        
        if MTCNN_AVAILABLE:
            try:
                self.mtcnn_detector = MTCNN()
                logger.info("MTCNN detector loaded successfully")
            except Exception as e:
                logger.warning(f"Failed to load MTCNN: {e}")
        
        if DLIB_AVAILABLE:
            try:
                # Download dlib shape predictor if not exists
                predictor_path = "shape_predictor_68_face_landmarks.dat"
                if not os.path.exists(predictor_path):
                    logger.warning("dlib shape predictor not found. Download from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat")
                else:
                    self.dlib_face_detector = dlib.get_frontal_face_detector()
                    self.dlib_predictor = dlib.shape_predictor(predictor_path)
                    logger.info("dlib face detector loaded successfully")
            except Exception as e:
                logger.warning(f"Failed to load dlib: {e}")
        
        # Emotion scoring weights
        self.emotion_weights = {
            'confidence': 0.30,      # Confidence in expression
            'engagement': 0.25,      # Eye contact and attention
            'stability': 0.20,       # Emotional stability
            'authenticity': 0.15,    # Natural expression patterns
            'energy': 0.10          # Overall energy level
        }
        
        # Temporal analysis buffer
        self.temporal_buffer = deque(maxlen=30)  # 30 frames buffer
        self.attention_history = deque(maxlen=60)  # 1 minute attention tracking
        
        # Performance metrics
        self.analysis_times = deque(maxlen=100)
        
    def detect_faces_realtime(self, image: np.ndarray) -> List[Dict]:
        """
        Real-time face detection optimized for speed and accuracy
        
        Args:
            image: Input image as numpy array
            
        Returns:
            List of face detection results with confidence scores
        """
        faces = []
        
        # Method 1: MediaPipe (fastest and most reliable for real-time)
        try:
            mp_results = self.face_mesh.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            if mp_results.multi_face_landmarks:
                for face_landmarks in mp_results.multi_face_landmarks:
                    # Convert MediaPipe landmarks to bounding box
                    h, w, _ = image.shape
                    x_coords = [landmark.x * w for landmark in face_landmarks.landmark]
                    y_coords = [landmark.y * h for landmark in face_landmarks.landmark]
                    
                    bbox = [
                        int(min(x_coords)),
                        int(min(y_coords)),
                        int(max(x_coords) - min(x_coords)),
                        int(max(y_coords) - min(y_coords))
                    ]
                    
                    # Calculate confidence based on face size and landmark quality
                    face_area = bbox[2] * bbox[3]
                    confidence = min(0.9, max(0.3, face_area / (w * h * 0.1)))  # Normalize by image area
                    
                    faces.append({
                        'bbox': bbox,
                        'confidence': confidence,
                        'landmarks': face_landmarks,
                        'method': 'mediapipe_realtime'
                    })
        except Exception as e:
            logger.warning(f"MediaPipe real-time detection failed: {e}")
        
        # Method 2: OpenCV DNN (fast and accurate fallback)
        if not faces:
            try:
                # Load DNN face detection model
                net = cv2.dnn.readNetFromTensorflow(
                    os.path.join(os.path.dirname(__file__), 'opencv_face_detector_uint8.pb'),
                    os.path.join(os.path.dirname(__file__), 'opencv_face_detector.pbtxt')
                )
                
                blob = cv2.dnn.blobFromImage(image, 1.0, (300, 300), [104, 117, 123])
                net.setInput(blob)
                detections = net.forward()
                
                h, w, _ = image.shape
                for i in range(detections.shape[2]):
                    confidence = detections[0, 0, i, 2]
                    if confidence > 0.5:  # Confidence threshold
                        x1 = int(detections[0, 0, i, 3] * w)
                        y1 = int(detections[0, 0, i, 4] * h)
                        x2 = int(detections[0, 0, i, 5] * w)
                        y2 = int(detections[0, 0, i, 6] * h)
                        
                        faces.append({
                            'bbox': [x1, y1, x2-x1, y2-y1],
                            'confidence': confidence,
                            'landmarks': None,
                            'method': 'opencv_dnn'
                        })
            except Exception as e:
                logger.warning(f"OpenCV DNN detection failed: {e}")
        
        # Method 3: OpenCV Haar Cascade (final fallback)
        if not faces:
            try:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                cv_faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                
                for (x, y, w, h) in cv_faces:
                    faces.append({
                        'bbox': [x, y, w, h],
                        'confidence': 0.6,  # Lower confidence for Haar cascade
                        'landmarks': None,
                        'method': 'opencv_haar'
                    })
            except Exception as e:
                logger.warning(f"OpenCV Haar detection failed: {e}")
        
        return faces

    def detect_faces_advanced(self, image: np.ndarray) -> List[Dict]:
        """
        Detect faces using multiple advanced methods (legacy method for compatibility)
        
        Args:
            image: Input image as numpy array
            
        Returns:
            List of face detection results with confidence scores
        """
        faces = []
        
        # Method 1: MTCNN (most accurate)
        if self.mtcnn_detector:
            try:
                mtcnn_results = self.mtcnn_detector.detect_faces(image)
                for result in mtcnn_results:
                    faces.append({
                        'bbox': result['box'],
                        'confidence': result['confidence'],
                        'landmarks': result['keypoints'],
                        'method': 'mtcnn'
                    })
            except Exception as e:
                logger.warning(f"MTCNN detection failed: {e}")
        
        # Method 2: RetinaFace (fast and accurate)
        if RETINAFACE_AVAILABLE and not faces:
            try:
                retina_results = RetinaFace.detect_faces(image)
                for face_id, face_data in retina_results.items():
                    faces.append({
                        'bbox': face_data['facial_area'],
                        'confidence': face_data['score'],
                        'landmarks': face_data['landmarks'],
                        'method': 'retinaface'
                    })
            except Exception as e:
                logger.warning(f"RetinaFace detection failed: {e}")
        
        # Method 3: MediaPipe (fallback)
        if not faces:
            try:
                mp_results = self.face_mesh.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
                if mp_results.multi_face_landmarks:
                    for face_landmarks in mp_results.multi_face_landmarks:
                        # Convert MediaPipe landmarks to bounding box
                        h, w, _ = image.shape
                        x_coords = [landmark.x * w for landmark in face_landmarks.landmark]
                        y_coords = [landmark.y * h for landmark in face_landmarks.landmark]
                        
                        bbox = [
                            int(min(x_coords)),
                            int(min(y_coords)),
                            int(max(x_coords) - min(x_coords)),
                            int(max(y_coords) - min(y_coords))
                        ]
                        
                        faces.append({
                            'bbox': bbox,
                            'confidence': 0.8,  # MediaPipe doesn't provide confidence
                            'landmarks': face_landmarks,
                            'method': 'mediapipe'
                        })
            except Exception as e:
                logger.warning(f"MediaPipe detection failed: {e}")
        
        # Method 4: OpenCV Haar Cascade (final fallback)
        if not faces:
            try:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
                face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                cv_faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                
                for (x, y, w, h) in cv_faces:
                    faces.append({
                        'bbox': [x, y, w, h],
                        'confidence': 0.6,  # Lower confidence for Haar cascade
                        'landmarks': None,
                        'method': 'opencv'
                    })
            except Exception as e:
                logger.warning(f"OpenCV detection failed: {e}")
        
        return faces
    
    def analyze_facial_landmarks(self, image: np.ndarray, face_data: Dict) -> Dict:
        """
        Analyze facial landmarks for micro-expressions and attention
        
        Args:
            image: Input image
            face_data: Face detection result
            
        Returns:
            Dictionary with landmark analysis results
        """
        analysis = {
            'eye_contact': 0.0,
            'attention_level': 0.0,
            'facial_symmetry': 0.0,
            'micro_expressions': [],
            'head_pose': {'pitch': 0.0, 'yaw': 0.0, 'roll': 0.0}
        }
        
        try:
            # Extract face region
            x, y, w, h = face_data['bbox']
            face_roi = image[y:y+h, x:x+w]
            
            # Use MediaPipe for landmark analysis
            mp_results = self.face_mesh.process(cv2.cvtColor(face_roi, cv2.COLOR_BGR2RGB))
            
            if mp_results.multi_face_landmarks:
                landmarks = mp_results.multi_face_landmarks[0]
                
                # Eye contact analysis
                analysis['eye_contact'] = self._analyze_eye_contact(landmarks)
                
                # Attention level (based on eye openness and direction)
                analysis['attention_level'] = self._analyze_attention_level(landmarks)
                
                # Facial symmetry
                analysis['facial_symmetry'] = self._analyze_facial_symmetry(landmarks)
                
                # Head pose estimation
                analysis['head_pose'] = self._estimate_head_pose(landmarks, w, h)
                
                # Micro-expression detection
                analysis['micro_expressions'] = self._detect_micro_expressions(landmarks)
        
        except Exception as e:
            logger.warning(f"Landmark analysis failed: {e}")
        
        return analysis
    
    def _analyze_eye_contact(self, landmarks) -> float:
        """Analyze eye contact quality"""
        try:
            # Get eye landmark indices
            left_eye_indices = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
            right_eye_indices = [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398]
            
            # Calculate eye aspect ratio (EAR)
            left_ear = self._calculate_eye_aspect_ratio(landmarks, left_eye_indices)
            right_ear = self._calculate_eye_aspect_ratio(landmarks, right_eye_indices)
            
            # Average EAR indicates eye openness
            avg_ear = (left_ear + right_ear) / 2
            
            # Normalize to 0-1 scale (typical EAR range: 0.2-0.4)
            eye_contact_score = min(1.0, max(0.0, (avg_ear - 0.15) / 0.25))
            
            return eye_contact_score
        
        except Exception as e:
            logger.warning(f"Eye contact analysis failed: {e}")
            return 0.5
    
    def _calculate_eye_aspect_ratio(self, landmarks, eye_indices) -> float:
        """Calculate Eye Aspect Ratio for blink detection"""
        try:
            # Get eye landmark coordinates
            eye_points = []
            for idx in eye_indices:
                landmark = landmarks.landmark[idx]
                eye_points.append([landmark.x, landmark.y])
            
            eye_points = np.array(eye_points)
            
            # Calculate vertical distances
            vertical_1 = np.linalg.norm(eye_points[1] - eye_points[5])
            vertical_2 = np.linalg.norm(eye_points[2] - eye_points[4])
            
            # Calculate horizontal distance
            horizontal = np.linalg.norm(eye_points[0] - eye_points[3])
            
            # Calculate EAR
            ear = (vertical_1 + vertical_2) / (2.0 * horizontal)
            
            return ear
        
        except Exception as e:
            logger.warning(f"EAR calculation failed: {e}")
            return 0.3
    
    def _analyze_attention_level(self, landmarks) -> float:
        """Analyze attention level based on facial features"""
        try:
            # Get eyebrow and eye positions
            left_eyebrow_y = np.mean([landmarks.landmark[i].y for i in [70, 63, 105, 66, 107]])
            right_eyebrow_y = np.mean([landmarks.landmark[i].y for i in [296, 334, 293, 300, 276]])
            
            left_eye_y = np.mean([landmarks.landmark[i].y for i in [33, 7, 163, 144, 145, 153]])
            right_eye_y = np.mean([landmarks.landmark[i].y for i in [362, 382, 381, 380, 374, 373]])
            
            # Calculate eyebrow raise (indicates attention/interest)
            eyebrow_raise = (left_eyebrow_y + right_eyebrow_y) / 2 - (left_eye_y + right_eye_y) / 2
            
            # Normalize attention score
            attention_score = min(1.0, max(0.0, eyebrow_raise * 10 + 0.5))
            
            return attention_score
        
        except Exception as e:
            logger.warning(f"Attention analysis failed: {e}")
            return 0.5
    
    def _analyze_facial_symmetry(self, landmarks) -> float:
        """Analyze facial symmetry"""
        try:
            # Get left and right side landmarks
            left_side = [landmarks.landmark[i] for i in range(0, 17)]  # Left side of face
            right_side = [landmarks.landmark[i] for i in range(17, 34)]  # Right side of face
            
            # Calculate symmetry by comparing corresponding points
            symmetry_scores = []
            for i in range(min(len(left_side), len(right_side))):
                left_point = np.array([left_side[i].x, left_side[i].y])
                right_point = np.array([right_side[i].x, right_side[i].y])
                
                # Calculate distance from center line
                center_x = 0.5
                left_dist = abs(left_point[0] - center_x)
                right_dist = abs(right_point[0] - center_x)
                
                # Symmetry score (closer distances = more symmetric)
                symmetry = 1.0 - abs(left_dist - right_dist)
                symmetry_scores.append(symmetry)
            
            return np.mean(symmetry_scores)
        
        except Exception as e:
            logger.warning(f"Symmetry analysis failed: {e}")
            return 0.5
    
    def _estimate_head_pose(self, landmarks, face_width: int, face_height: int) -> Dict:
        """Estimate head pose (pitch, yaw, roll)"""
        try:
            # Get key facial points
            nose_tip = landmarks.landmark[1]
            chin = landmarks.landmark[152]
            left_eye = landmarks.landmark[33]
            right_eye = landmarks.landmark[362]
            
            # Calculate basic head pose angles
            # Pitch (nodding up/down)
            pitch = math.atan2(chin.y - nose_tip.y, abs(chin.x - nose_tip.x))
            
            # Yaw (turning left/right)
            eye_center_x = (left_eye.x + right_eye.x) / 2
            yaw = math.atan2(nose_tip.x - eye_center_x, abs(nose_tip.y - eye_center_x))
            
            # Roll (tilting left/right)
            roll = math.atan2(right_eye.y - left_eye.y, right_eye.x - left_eye.x)
            
            return {
                'pitch': math.degrees(pitch),
                'yaw': math.degrees(yaw),
                'roll': math.degrees(roll)
            }
        
        except Exception as e:
            logger.warning(f"Head pose estimation failed: {e}")
            return {'pitch': 0.0, 'yaw': 0.0, 'roll': 0.0}
    
    def _detect_micro_expressions(self, landmarks) -> List[str]:
        """Detect micro-expressions and subtle facial changes"""
        micro_expressions = []
        
        try:
            # Get mouth corners
            left_mouth = landmarks.landmark[61]
            right_mouth = landmarks.landmark[291]
            
            # Calculate mouth asymmetry (potential micro-expression)
            mouth_asymmetry = abs(left_mouth.y - right_mouth.y)
            if mouth_asymmetry > 0.01:  # Threshold for asymmetry
                micro_expressions.append('mouth_asymmetry')
            
            # Get eyebrow positions
            left_eyebrow_center = landmarks.landmark[70]
            right_eyebrow_center = landmarks.landmark[300]
            
            # Check for eyebrow raise (surprise/interest)
            eyebrow_raise = (left_eyebrow_center.y + right_eyebrow_center.y) / 2
            if eyebrow_raise < 0.4:  # Threshold for raised eyebrows
                micro_expressions.append('eyebrow_raise')
            
            # Get eye openness
            left_eye_top = landmarks.landmark[159]
            left_eye_bottom = landmarks.landmark[145]
            eye_openness = abs(left_eye_top.y - left_eye_bottom.y)
            
            if eye_openness > 0.03:  # Threshold for wide eyes
                micro_expressions.append('wide_eyes')
            elif eye_openness < 0.01:  # Threshold for squinting
                micro_expressions.append('squinting')
        
        except Exception as e:
            logger.warning(f"Micro-expression detection failed: {e}")
        
        return micro_expressions
    
    def analyze_behavioral_patterns(self, image: np.ndarray, face_data: Dict) -> Dict:
        """
        Analyze behavioral patterns for interview scoring
        
        Args:
            image: Input image
            face_data: Face detection result
            
        Returns:
            Dictionary with behavioral analysis
        """
        behavioral_analysis = {
            'posture_score': 0.0,
            'engagement_level': 0.0,
            'confidence_indicators': [],
            'stress_indicators': [],
            'professional_appearance': 0.0
        }
        
        try:
            # Analyze posture using pose estimation
            pose_results = self.pose.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            
            if pose_results.pose_landmarks:
                # Calculate posture score based on shoulder alignment
                left_shoulder = pose_results.pose_landmarks.landmark[11]
                right_shoulder = pose_results.pose_landmarks.landmark[12]
                
                # Shoulder alignment indicates good posture
                shoulder_alignment = 1.0 - abs(left_shoulder.y - right_shoulder.y)
                behavioral_analysis['posture_score'] = max(0.0, min(1.0, shoulder_alignment * 2))
                
                # Head position relative to shoulders
                nose = pose_results.pose_landmarks.landmark[0]
                shoulder_center_y = (left_shoulder.y + right_shoulder.y) / 2
                
                if nose.y < shoulder_center_y - 0.1:  # Head held high
                    behavioral_analysis['confidence_indicators'].append('upright_head')
                elif nose.y > shoulder_center_y + 0.1:  # Head down
                    behavioral_analysis['stress_indicators'].append('lowered_head')
            
            # Analyze facial engagement
            landmark_analysis = self.analyze_facial_landmarks(image, face_data)
            behavioral_analysis['engagement_level'] = (
                landmark_analysis['eye_contact'] * 0.4 +
                landmark_analysis['attention_level'] * 0.6
            )
            
            # Professional appearance (based on facial symmetry and stability)
            behavioral_analysis['professional_appearance'] = (
                landmark_analysis['facial_symmetry'] * 0.5 +
                (1.0 - len(landmark_analysis['micro_expressions']) * 0.1) * 0.5
            )
        
        except Exception as e:
            logger.warning(f"Behavioral analysis failed: {e}")
        
        return behavioral_analysis
    
    def calculate_temporal_score(self, current_analysis: Dict) -> Dict:
        """
        Calculate temporal scoring based on historical data
        
        Args:
            current_analysis: Current frame analysis
            
        Returns:
            Dictionary with temporal scoring
        """
        # Add current analysis to buffer
        self.temporal_buffer.append(current_analysis)
        
        temporal_score = {
            'consistency': 0.0,
            'improvement_trend': 0.0,
            'stability': 0.0,
            'overall_engagement': 0.0
        }
        
        if len(self.temporal_buffer) < 5:  # Need minimum frames for analysis
            return temporal_score
        
        try:
            # Calculate consistency (how stable the scores are)
            engagement_scores = [frame.get('engagement_level', 0.5) for frame in self.temporal_buffer]
            consistency = 1.0 - np.std(engagement_scores)
            temporal_score['consistency'] = max(0.0, min(1.0, consistency))
            
            # Calculate improvement trend
            if len(engagement_scores) >= 10:
                recent_scores = engagement_scores[-5:]
                earlier_scores = engagement_scores[-10:-5]
                
                recent_avg = np.mean(recent_scores)
                earlier_avg = np.mean(earlier_scores)
                
                improvement = (recent_avg - earlier_avg) * 2  # Scale for 0-1 range
                temporal_score['improvement_trend'] = max(0.0, min(1.0, improvement + 0.5))
            
            # Calculate stability (low variance in key metrics)
            eye_contact_scores = [frame.get('eye_contact', 0.5) for frame in self.temporal_buffer]
            attention_scores = [frame.get('attention_level', 0.5) for frame in self.temporal_buffer]
            
            stability = 1.0 - (np.std(eye_contact_scores) + np.std(attention_scores)) / 2
            temporal_score['stability'] = max(0.0, min(1.0, stability))
            
            # Overall engagement (weighted average over time)
            temporal_score['overall_engagement'] = np.mean(engagement_scores)
        
        except Exception as e:
            logger.warning(f"Temporal analysis failed: {e}")
        
        return temporal_score
    
    def calculate_confidence_score(self, face_data: Dict, analysis: Dict) -> float:
        """
        Calculate confidence score for the analysis
        
        Args:
            face_data: Face detection data
            analysis: Analysis results
            
        Returns:
            Confidence score between 0 and 1
        """
        try:
            confidence_factors = []
            
            # Face detection confidence
            detection_confidence = face_data.get('confidence', 0.5)
            confidence_factors.append(detection_confidence)
            
            # Face size (larger faces are easier to analyze)
            bbox = face_data.get('bbox', [0, 0, 100, 100])
            face_area = bbox[2] * bbox[3]
            size_confidence = min(1.0, face_area / (200 * 200))  # Normalize to 200x200
            confidence_factors.append(size_confidence)
            
            # Analysis completeness
            analysis_keys = ['eye_contact', 'attention_level', 'facial_symmetry']
            completeness = sum(1 for key in analysis_keys if key in analysis) / len(analysis_keys)
            confidence_factors.append(completeness)
            
            # Temporal consistency
            if len(self.temporal_buffer) >= 5:
                recent_scores = [frame.get('engagement_level', 0.5) for frame in list(self.temporal_buffer)[-5:]]
                consistency = 1.0 - np.std(recent_scores)
                confidence_factors.append(consistency)
            
            # Calculate weighted average
            confidence_score = np.mean(confidence_factors)
            
            return max(0.0, min(1.0, confidence_score))
        
        except Exception as e:
            logger.warning(f"Confidence calculation failed: {e}")
            return 0.5
    
    def analyze_frame_realtime(self, image: np.ndarray, question_id: str = None) -> Dict:
        """
        Real-time frame analysis optimized for speed and question-specific tracking
        
        Args:
            image: Input image as numpy array
            question_id: Optional question ID for tracking
            
        Returns:
            Comprehensive analysis results
        """
        start_time = time.time()
        
        try:
            # Use real-time face detection
            faces = self.detect_faces_realtime(image)
            
            if not faces:
                return {
                    'success': False,
                    'error': 'No faces detected',
                    'score': 5.0,
                    'confidence': 0.0,
                    'question_id': question_id
                }
            
            # Use the best detected face
            best_face = max(faces, key=lambda x: x.get('confidence', 0))
            
            # Perform comprehensive analysis
            landmark_analysis = self.analyze_facial_landmarks(image, best_face)
            behavioral_analysis = self.analyze_behavioral_patterns(image, best_face)
            
            # Combine analyses
            combined_analysis = {
                **landmark_analysis,
                **behavioral_analysis,
                'face_detection_confidence': best_face.get('confidence', 0.5),
                'detection_method': best_face.get('method', 'unknown')
            }
            
            # Calculate temporal score
            temporal_score = self.calculate_temporal_score(combined_analysis)
            
            # Calculate confidence
            confidence = self.calculate_confidence_score(best_face, combined_analysis)
            
            # Calculate final score using weighted combination
            final_score = self._calculate_final_score(combined_analysis, temporal_score, confidence)
            
            # Record performance
            analysis_time = time.time() - start_time
            self.analysis_times.append(analysis_time)
            
            result = {
                'success': True,
                'score': final_score,
                'confidence': confidence,
                'analysis_time': analysis_time,
                'landmark_analysis': landmark_analysis,
                'behavioral_analysis': behavioral_analysis,
                'temporal_score': temporal_score,
                'face_data': best_face,
                'question_id': question_id,
                'performance_metrics': {
                    'avg_analysis_time': np.mean(self.analysis_times) if self.analysis_times else 0,
                    'frames_analyzed': len(self.temporal_buffer)
                }
            }
            
            # Track question-specific data if question_id provided
            if question_id:
                self.question_tracker.add_analysis(result)
            
            return result
        
        except Exception as e:
            logger.error(f"Real-time frame analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'score': 5.0,
                'confidence': 0.0,
                'question_id': question_id
            }

    def analyze_frame(self, image: np.ndarray) -> Dict:
        """
        Complete frame analysis with all enhanced features (legacy method)
        
        Args:
            image: Input image as numpy array
            
        Returns:
            Comprehensive analysis results
        """
        start_time = time.time()
        
        try:
            # Detect faces using advanced methods
            faces = self.detect_faces_advanced(image)
            
            if not faces:
                return {
                    'success': False,
                    'error': 'No faces detected',
                    'score': 5.0,
                    'confidence': 0.0
                }
            
            # Use the best detected face
            best_face = max(faces, key=lambda x: x.get('confidence', 0))
            
            # Perform comprehensive analysis
            landmark_analysis = self.analyze_facial_landmarks(image, best_face)
            behavioral_analysis = self.analyze_behavioral_patterns(image, best_face)
            
            # Combine analyses
            combined_analysis = {
                **landmark_analysis,
                **behavioral_analysis,
                'face_detection_confidence': best_face.get('confidence', 0.5),
                'detection_method': best_face.get('method', 'unknown')
            }
            
            # Calculate temporal score
            temporal_score = self.calculate_temporal_score(combined_analysis)
            
            # Calculate confidence
            confidence = self.calculate_confidence_score(best_face, combined_analysis)
            
            # Calculate final score using weighted combination
            final_score = self._calculate_final_score(combined_analysis, temporal_score, confidence)
            
            # Record performance
            analysis_time = time.time() - start_time
            self.analysis_times.append(analysis_time)
            
            return {
                'success': True,
                'score': final_score,
                'confidence': confidence,
                'analysis_time': analysis_time,
                'landmark_analysis': landmark_analysis,
                'behavioral_analysis': behavioral_analysis,
                'temporal_score': temporal_score,
                'face_data': best_face,
                'performance_metrics': {
                    'avg_analysis_time': np.mean(self.analysis_times) if self.analysis_times else 0,
                    'frames_analyzed': len(self.temporal_buffer)
                }
            }
        
        except Exception as e:
            logger.error(f"Frame analysis failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'score': 5.0,
                'confidence': 0.0
            }
    
    def _calculate_final_score(self, analysis: Dict, temporal: Dict, confidence: float) -> float:
        """
        Calculate final interview score
        
        Args:
            analysis: Analysis results
            temporal: Temporal analysis
            confidence: Confidence score
            
        Returns:
            Final score between 0 and 10
        """
        try:
            # Base scores from analysis
            engagement_score = analysis.get('engagement_level', 0.5)
            eye_contact_score = analysis.get('eye_contact', 0.5)
            attention_score = analysis.get('attention_level', 0.5)
            posture_score = analysis.get('posture_score', 0.5)
            professional_score = analysis.get('professional_appearance', 0.5)
            
            # Temporal scores
            consistency_score = temporal.get('consistency', 0.5)
            stability_score = temporal.get('stability', 0.5)
            improvement_score = temporal.get('improvement_trend', 0.5)
            
            # Weighted combination
            final_score = (
                engagement_score * 0.20 +
                eye_contact_score * 0.15 +
                attention_score * 0.15 +
                posture_score * 0.10 +
                professional_score * 0.10 +
                consistency_score * 0.10 +
                stability_score * 0.10 +
                improvement_score * 0.10
            )
            
            # Apply confidence weighting
            confidence_weighted_score = final_score * confidence + 5.0 * (1 - confidence)
            
            # Scale to 0-10 range
            scaled_score = confidence_weighted_score * 10
            
            return max(0.0, min(10.0, scaled_score))
        
        except Exception as e:
            logger.warning(f"Final score calculation failed: {e}")
            return 5.0
    
    def get_performance_metrics(self) -> Dict:
        """Get performance metrics for the analyzer"""
        return {
            'avg_analysis_time': np.mean(self.analysis_times) if self.analysis_times else 0,
            'total_frames_analyzed': len(self.temporal_buffer),
            'available_detectors': {
                'mtcnn': MTCNN_AVAILABLE,
                'dlib': DLIB_AVAILABLE,
                'retinaface': RETINAFACE_AVAILABLE,
                'mediapipe': True,
                'opencv': True
            }
        }
    
    def start_question_tracking(self, question_id: str, question_text: str = ""):
        """Start tracking analysis for a specific question"""
        self.question_tracker.start_question(question_id, question_text)
        logger.info(f"Started tracking question: {question_id}")
    
    def end_question_tracking(self):
        """End current question tracking"""
        self.question_tracker.end_question()
        logger.info("Ended question tracking")
    
    def get_question_score(self, question_id: str) -> Dict:
        """Get comprehensive score for a specific question"""
        return self.question_tracker.get_question_summary(question_id)
    
    def get_all_question_scores(self) -> Dict:
        """Get scores for all tracked questions"""
        return self.question_tracker.get_all_question_summaries()
    
    def calculate_combined_question_score(self, question_id: str) -> Dict:
        """
        Calculate combined score for a specific question with multiple metrics
        
        Args:
            question_id: Question identifier
            
        Returns:
            Dictionary with combined scoring results
        """
        question_data = self.question_tracker.get_question_summary(question_id)
        
        if not question_data:
            return {
                'question_id': question_id,
                'combined_score': 5.0,
                'confidence': 0.0,
                'metrics': {},
                'recommendations': []
            }
        
        # Extract metrics
        detailed_metrics = question_data.get('detailed_metrics', {})
        engagement = detailed_metrics.get('engagement', {})
        eye_contact = detailed_metrics.get('eye_contact', {})
        attention = detailed_metrics.get('attention', {})
        posture = detailed_metrics.get('posture', {})
        
        # Calculate weighted combined score
        weights = {
            'engagement': 0.30,
            'eye_contact': 0.25,
            'attention': 0.25,
            'posture': 0.20
        }
        
        combined_score = (
            engagement.get('average', 0.5) * weights['engagement'] +
            eye_contact.get('average', 0.5) * weights['eye_contact'] +
            attention.get('average', 0.5) * weights['attention'] +
            posture.get('average', 0.5) * weights['posture']
        )
        
        # Calculate consistency score
        consistency_scores = [
            engagement.get('consistency', 0.5),
            eye_contact.get('consistency', 0.5),
            attention.get('consistency', 0.5),
            posture.get('consistency', 0.5)
        ]
        overall_consistency = np.mean(consistency_scores)
        
        # Generate recommendations
        recommendations = self._generate_question_recommendations(detailed_metrics)
        
        # Calculate confidence based on consistency and data quality
        confidence = (question_data.get('confidence', 0.5) + overall_consistency) / 2
        
        return {
            'question_id': question_id,
            'question_text': question_data.get('question_text', ''),
            'combined_score': round(combined_score * 10, 2),  # Scale to 0-10
            'confidence': round(confidence, 2),
            'consistency': round(overall_consistency, 2),
            'trend': question_data.get('trend', 'stable'),
            'total_frames': question_data.get('total_frames_analyzed', 0),
            'duration_seconds': question_data.get('duration_seconds', 0),
            'metrics': {
                'engagement': engagement,
                'eye_contact': eye_contact,
                'attention': attention,
                'posture': posture
            },
            'recommendations': recommendations,
            'score_distribution': question_data.get('score_distribution', {})
        }
    
    def _generate_question_recommendations(self, metrics: Dict) -> List[Dict]:
        """Generate specific recommendations based on question metrics"""
        recommendations = []
        
        try:
            # Engagement recommendations
            engagement_avg = metrics.get('engagement', {}).get('average', 0.5)
            if engagement_avg < 0.6:
                recommendations.append({
                    'category': 'engagement',
                    'priority': 'high',
                    'message': 'Try to show more enthusiasm and energy in your responses',
                    'tip': 'Use more expressive facial expressions and maintain good posture'
                })
            
            # Eye contact recommendations
            eye_contact_avg = metrics.get('eye_contact', {}).get('average', 0.5)
            if eye_contact_avg < 0.6:
                recommendations.append({
                    'category': 'eye_contact',
                    'priority': 'high',
                    'message': 'Maintain better eye contact with the camera',
                    'tip': 'Look directly at the camera lens, not the screen or other areas'
                })
            
            # Attention recommendations
            attention_avg = metrics.get('attention', {}).get('average', 0.5)
            if attention_avg < 0.5:
                recommendations.append({
                    'category': 'attention',
                    'priority': 'medium',
                    'message': 'Show more focus and attention during the interview',
                    'tip': 'Nod occasionally and maintain an upright, engaged posture'
                })
            
            # Posture recommendations
            posture_avg = metrics.get('posture', {}).get('average', 0.5)
            if posture_avg < 0.7:
                recommendations.append({
                    'category': 'posture',
                    'priority': 'medium',
                    'message': 'Improve your posture for a more professional appearance',
                    'tip': 'Sit up straight with shoulders back and head held high'
                })
            
        except Exception as e:
            logger.warning(f"Recommendation generation failed: {e}")
        
        return recommendations
    
    def reset_temporal_buffer(self):
        """Reset temporal analysis buffer"""
        self.temporal_buffer.clear()
        self.attention_history.clear()
        self.analysis_times.clear()
    
    def reset_question_tracking(self):
        """Reset all question tracking data"""
        self.question_tracker.reset_all()
        logger.info("Reset all question tracking data")


# Global analyzer instance
enhanced_analyzer = None

def get_enhanced_analyzer():
    """Get or create global enhanced analyzer instance"""
    global enhanced_analyzer
    if enhanced_analyzer is None:
        enhanced_analyzer = EnhancedFaceAnalyzer()
    return enhanced_analyzer

