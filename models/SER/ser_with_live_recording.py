# ser_with_live_recording.py

import librosa
import sounddevice as sd
from scipy.io.wavfile import write
import os, glob, pickle
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sn
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Conv1D, Activation, Dropout, Dense, MaxPooling1D, BatchNormalization, GlobalAveragePooling1D
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.models import model_from_json

# Emotion mapping
emotions = {
    '01': 'neutral', '02': 'calm', '03': 'happy', '04': 'sad',
    '05': 'angry', '06': 'fearful', '07': 'disgust', '08': 'surprised'
}

# Feature extraction
def extract_feature(data, sr, mfcc=True, chroma=True, mel=True):
    result = np.array([])
    if chroma:
        stft = np.abs(librosa.stft(data))
    if mfcc:
        mfccs = np.mean(librosa.feature.mfcc(y=data, sr=sr, n_mfcc=40).T, axis=0)
        result = np.hstack((result, mfccs))
    if chroma:
        chroma = np.mean(librosa.feature.chroma_stft(S=stft, sr=sr).T, axis=0)
        result = np.hstack((result, chroma))
    if mel:
        mel_spectrogram = librosa.feature.melspectrogram(y=data, sr=sr)
        mel = np.mean(mel_spectrogram.T, axis=0)
        result = np.hstack((result, mel))
    return result

# Audio recording
def record_audio(duration=3, sr=22050):
    print(f"Recording for {duration} seconds...")
    recording = sd.rec(int(duration * sr), samplerate=sr, channels=1, dtype='float32')
    sd.wait()
    print("Recording complete.")
    return recording.squeeze(), sr

# Emotion prediction from audio
def predict_emotion_from_audio(data, sr):
    scaler = pickle.load(open("scaler.pkl", "rb"))
    encoder = pickle.load(open("label_encoder.pkl", "rb"))
    model = model_from_json(open("SER_model.json").read())
    model.load_weights("SER_model.h5")
    feature = extract_feature(data, sr)
    feature = scaler.transform([feature])
    feature = np.expand_dims(feature, axis=2)
    prediction = model.predict(feature)
    return encoder.inverse_transform([np.argmax(prediction)])[0]

# Main test
if __name__ == "__main__":
    data, sr = record_audio(duration=10)
    emotion = predict_emotion_from_audio(data, sr)
    print("Predicted Emotion from microphone:", emotion)
