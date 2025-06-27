# ser_model_training_with_cuda.py

import librosa
import soundfile
import os, glob, pickle
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sn
import pandas as pd
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
from tensorflow.keras import Sequential
from tensorflow.keras.layers import Conv1D, Activation, Dropout, Dense, MaxPooling1D, BatchNormalization, GlobalAveragePooling1D
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.models import model_from_json

# ✅ Check GPU availability
print("Num GPUs Available:", len(tf.config.list_physical_devices('GPU')))
tf.debugging.set_log_device_placement(True)

# ✅ Emotion mapping
emotions = {
    '01': 'neutral', '02': 'calm', '03': 'happy', '04': 'sad',
    '05': 'angry', '06': 'fearful', '07': 'disgust', '08': 'surprised'
}

# ✅ Feature extraction function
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

# ✅ Data augmentation
def noise(data, noise_factor):
    return data + noise_factor * np.random.randn(len(data))

def shift(data, sr, shift_max, direction):
    shift = np.random.randint(sr * shift_max)
    shift = -shift if direction == 'right' else shift
    rolled = np.roll(data, shift)
    if shift > 0:
        rolled[:shift] = 0
    else:
        rolled[shift:] = 0
    return rolled

# ✅ Load and augment data
def load_data(data_directory):
    x, y = [], []
    for file in glob.glob(os.path.join(data_directory, "Actor_*", "*.wav")):
        data, sr = librosa.load(file, sr=22050)
        emotion = emotions[os.path.basename(file).split("-")[2]]
        for d in [data, noise(data, 0.001), shift(data, sr, 0.25, 'right')]:
            feature = extract_feature(d, sr, mfcc=True, chroma=True, mel=True)
            x.append(feature)
            y.append(emotion)
    return np.array(x), y

# ✅ Load dataset
path = r"C:\\Users\\muham\\OneDrive\\Desktop\\AI-VIS\\models\\SER\\archive"
X, y = load_data(path)

# ✅ Scale features
scaler = StandardScaler()
X = scaler.fit_transform(X)
pickle.dump(scaler, open("scaler.pkl", "wb"))

# ✅ Train/test split
x_train, x_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=9)

# ✅ Encode labels
labelencoder = LabelEncoder()
y_train = labelencoder.fit_transform(y_train)
y_test = labelencoder.transform(y_test)
pickle.dump(labelencoder, open("label_encoder.pkl", "wb"))

# ✅ Reshape for CNN
x_train = np.expand_dims(x_train, axis=2)
x_test = np.expand_dims(x_test, axis=2)

# ✅ Define CNN model
def build_model(input_shape):
    return Sequential([
        Conv1D(256, 5, padding='same', input_shape=input_shape),
        Activation('relu'),
        BatchNormalization(),
        Conv1D(128, 5, padding='same'),
        Activation('relu'),
        BatchNormalization(),
        Dropout(0.2),
        MaxPooling1D(pool_size=8),
        Conv1D(128, 5, padding='same'),
        Activation('relu'),
        BatchNormalization(),
        Dropout(0.3),
        GlobalAveragePooling1D(),
        Dense(8, activation='softmax')
    ])

model = build_model((x_train.shape[1], 1))
model.compile(loss='sparse_categorical_crossentropy', optimizer=Adam(1e-3), metrics=['accuracy'])

# ✅ Early stopping
es = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)

# ✅ Train model
history = model.fit(x_train, y_train, validation_data=(x_test, y_test), epochs=100, batch_size=64, callbacks=[es])

# ✅ Evaluate
loss, acc = model.evaluate(x_test, y_test)
print(f"Test Accuracy: {acc:.3f}")

# ✅ Plot accuracy
plt.figure()
plt.plot(history.history['accuracy'], label='Train')
plt.plot(history.history['val_accuracy'], label='Validation')
plt.title('Training and Validation Accuracy')
plt.xlabel('Epoch')
plt.ylabel('Accuracy')
plt.legend()
plt.show()

# ✅ Plot loss
plt.figure()
plt.plot(history.history['loss'], label='Train')
plt.plot(history.history['val_loss'], label='Validation')
plt.title('Training and Validation Loss')
plt.xlabel('Epoch')
plt.ylabel('Loss')
plt.legend()
plt.show()

# ✅ Classification report and confusion matrix
y_pred = np.argmax(model.predict(x_test), axis=1)
print(classification_report(y_test, y_pred))
conf = confusion_matrix(y_test, y_pred)
sn.heatmap(conf, annot=True, xticklabels=labelencoder.classes_, yticklabels=labelencoder.classes_)
plt.title("Confusion Matrix")
plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.show()

# ✅ Save model
model.save("SER_model.h5")
with open("SER_model.json", "w") as f:
    f.write(model.to_json())

# ✅ Predict from audio file
def predict_emotion(file_path):
    scaler = pickle.load(open("scaler.pkl", "rb"))
    encoder = pickle.load(open("label_encoder.pkl", "rb"))
    with open("SER_model.json", "r") as f:
        model = model_from_json(f.read())
    model.load_weights("SER_model.h5")
    data, sr = librosa.load(file_path, sr=22050)
    feature = extract_feature(data, sr)
    feature = scaler.transform([feature])
    feature = np.expand_dims(feature, axis=2)
    pred = model.predict(feature)
    return encoder.inverse_transform([np.argmax(pred)])[0]

# ✅ Example prediction
test_file = r"C:\\Users\\muham\\Downloads\\Muarij\\SER\\RAVDESS Dataset\\archive\\audio_speech_actors_01-24\\Actor_16\\03-01-08-01-02-02-16.wav"
print("Predicted Emotion:", predict_emotion(test_file))
