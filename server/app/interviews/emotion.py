import os
import logging
import numpy as np
import librosa
import pickle
import tempfile
import tensorflow as tf
import cv2

logger = logging.getLogger(__name__)

MODELS = {
    "audio_model": None,
    "label_encoder": None,
    "video_model": None,
    "face_cascade": None
}

def load_emotion_models():
    if MODELS["audio_model"] is None:
        try:
            MODELS["audio_model"] = tf.keras.models.load_model("SER.h5")
            with open("label_encoder.pkl", "rb") as f:
                MODELS["label_encoder"] = pickle.load(f)
            logger.info("Audio emotion model and label encoder loaded.")
        except Exception as e:
            logger.error(f"Failed to load audio models: {e}")

    if MODELS["video_model"] is None:
        try:
            MODELS["video_model"] = tf.keras.models.load_model("fer_cnn.h5")
            MODELS["face_cascade"] = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            logger.info("Video emotion model and face cascade loaded.")
        except Exception as e:
            logger.error(f"Failed to load video models: {e}")

load_emotion_models()

# AUDIO EMOTION RECOGNITION
def extract_audio_features(data, sr):
    result = np.array([])
    mfccs = np.mean(librosa.feature.mfcc(y=data, sr=sr, n_mfcc=40).T, axis=0)
    chroma = np.mean(librosa.feature.chroma_stft(y=data, sr=sr).T, axis=0)
    mel = np.mean(librosa.feature.melspectrogram(y=data, sr=sr).T, axis=0)
    result = np.hstack((mfccs, chroma, mel))
    return result

def predict_audio_emotion(audio_field):
    if not MODELS["audio_model"] or not MODELS["label_encoder"]:
        return None, "Audio model not loaded"

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp:
            for chunk in audio_field.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        y, sr = librosa.load(tmp_path, sr=22050)
        os.remove(tmp_path)

        features = extract_audio_features(y, sr)
        features = np.expand_dims(features, axis=0)
        features = np.expand_dims(features, axis=2)

        prediction = MODELS["audio_model"].predict(features)
        predicted_index = np.argmax(prediction, axis=1)[0]
        emotion = MODELS["label_encoder"].inverse_transform([predicted_index])[0]
        return emotion, None

    except Exception as e:
        logger.error(f"Audio emotion prediction failed: {e}")
        return None, str(e)

# VIDEO EMOTION RECOGNITION
def predict_video_emotion(video_frame_file):
    if not MODELS["video_model"] or not MODELS["face_cascade"]:
        return None, "Video model not loaded"

    try:
        image_data = video_frame_file.read()
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = MODELS["face_cascade"].detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        if len(faces) == 0:
            return "no_face_detected", None

        (x, y, w, h) = faces[0]
        face = gray[y:y + h, x:x + w]
        face = cv2.resize(face, (48, 48))
        face = face.reshape(1, 48, 48, 1) / 255.0

        prediction = MODELS["video_model"].predict(face)
        emotion_labels = ['angry', 'disgust', 'fear', 'happy', 'neutral', 'sad', 'surprise']
        emotion = emotion_labels[np.argmax(prediction)]
        return emotion, None

    except Exception as e:
        logger.error(f"Video emotion prediction failed: {e}")
        return None, str(e)

# COMMON SCORING MAP
def emotion_to_score(emotion):
    score_map = {
        "happy": 9,
        "neutral": 8,
        "surprise": 7,
        "sad": 4,
        "fear": 3,
        "angry": 2,
        "disgust": 1,
        "no_face_detected": 5
    }
    return score_map.get(emotion.lower(), 5) if emotion else None
