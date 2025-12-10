"""
Mock scoring functions for lightweight deployment
These functions generate realistic random scores without requiring ML models
"""
import random
import logging

logger = logging.getLogger(__name__)

# Emotion labels
EMOTION_CLASSES = ['Angry', 'Disgusted', 'Fear', 'Happy', 'Sad', 'Surprise', 'Neutral']
AUDIO_LABELS = {
    0: "Neutral", 1: "Calm", 2: "Happy", 3: "Sad",
    4: "Angry", 5: "Fearful", 6: "Disgust", 7: "Surprised"
}

SCORE_MAP = {
    "neutral": 9,
    "calm": 10,
    "happy": 10,
    "surprise": 7,
    "sad": 8,
    "fear": 6,
    "angry": 6,
    "disgust": 7,
    "surprised": 8,
    "disgusted": 7,
}


def predict_audio_emotion_mock(uploaded_file):
    """
    Mock audio emotion prediction - generates realistic random scores
    Returns: (emotion_label, confidence)
    """
    try:
        # Simulate processing time
        import time
        time.sleep(0.1)
        
        # Generate realistic emotion distribution (biased towards positive)
        emotions = ["Calm", "Happy", "Neutral", "Calm", "Happy", "Neutral", "Sad", "Angry"]
        emotion = random.choice(emotions)
        
        # Generate realistic confidence (0.6-0.95)
        confidence = round(random.uniform(0.6, 0.95), 2)
        
        logger.info(f"Mock audio emotion detected: {emotion} (confidence: {confidence})")
        return emotion, confidence
        
    except Exception as e:
        logger.error(f"Mock audio emotion prediction failed: {e}")
        return "Neutral", 0.7


def predict_facial_emotion_mock(frame_files, model_path=None, question_id=None):
    """
    Mock facial emotion prediction - generates realistic random scores
    Returns: (average_score, dominant_emotion, detailed_analysis)
    """
    try:
        # Simulate processing multiple frames
        num_frames = len(frame_files) if frame_files else random.randint(5, 15)
        
        # Generate scores for each "frame" (realistic range 6-10)
        scores = [round(random.uniform(6.5, 9.5), 2) for _ in range(num_frames)]
        
        # Calculate average
        avg_score = round(sum(scores) / len(scores), 2)
        
        # Generate dominant emotion (biased towards positive)
        emotions = ["happy", "neutral", "calm", "happy", "neutral", "sad", "surprise"]
        dominant_emotion = random.choice(emotions)
        
        # Generate detailed analysis
        detailed_analysis = {
            'total_frames_analyzed': num_frames,
            'avg_confidence': round(random.uniform(0.7, 0.9), 2),
            'performance_metrics': {
                'eye_contact': round(random.uniform(0.6, 0.9), 2),
                'attention_level': round(random.uniform(0.7, 0.95), 2),
                'engagement': round(random.uniform(0.65, 0.9), 2),
            },
            'detailed_results': [
                {
                    'score': score,
                    'confidence': round(random.uniform(0.7, 0.9), 2),
                    'emotion': random.choice(["happy", "neutral", "calm"]),
                }
                for score in scores[:5]  # Limit to 5 for brevity
            ],
            'question_id': question_id
        }
        
        logger.info(f"Mock facial emotion: {dominant_emotion}, score: {avg_score}")
        return avg_score, dominant_emotion, detailed_analysis
        
    except Exception as e:
        logger.error(f"Mock facial emotion prediction failed: {e}")
        return 7.5, "neutral", {}


def predict_facial_emotion_legacy_mock(frame_files, model_path):
    """
    Mock legacy facial emotion prediction
    Returns: (average_score, dominant_emotion, detailed_analysis)
    """
    return predict_facial_emotion_mock(frame_files, model_path)


def emotion_to_score(label):
    """Convert emotion label to score"""
    return SCORE_MAP.get(label.lower(), 7)


