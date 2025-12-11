# 🧠 AIVIS – AI-Video Interview System

This is a full-stack AI Interview system combining a **Django** backend and a **React + Vite + Tailwind** frontend. It leverages **Azure Cognitive Services**, **Hugging Face**, and **Groq API** for smart interview analysis and NLP functionality.

---

## 📁 Project Structure

```
.
├── backend/    # Django API backend
│   └── server/      # Apps: users, jobs, interviews, etc.
├── frontend/   # React-based client
│   └── client/
```

---

## 🚀 Features

- 🎙️ AI-based interview analysis (via Azure Speech & Hugging Face)
- 🔐 JWT Authentication with `SimpleJWT`
- 👩‍💼 Custom user model with role-based permissions
- 🧠 NLP-driven resume matching and candidate scoring
- 🌐 WebSocket support for real-time interview sessions (Django Channels)
- 📹 Media recording using browser APIs
- 💡 Tailwind CSS & Zustand for lightweight UI state management

---

## ⚙️ Backend Setup (Django)

### 📌 Prerequisites

- Python 3.10+
- PostgreSQL
- Redis (for Channels + Celery)

### 🔧 Installation

```bash
cd backend/server/app

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

# Create .env file (optional - values also hardcoded in settings)
cp .env.example .env

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

### 🔌 Run Backend Server

```bash
python manage.py runserver
```

### ⚙️ Environment Variables (or use `decouple.config`)

These are hardcoded in `settings.py` but can be moved to `.env`:

```env
SECRET_KEY=your_secret_key
AZURE_SPEECH_KEY=your_azure_key
AZURE_SPEECH_REGION=eastus
GROQ_API_KEY=your_groq_key
HF_TOKEN=your_huggingface_token
```

---

## 🌐 Frontend Setup (React + Vite)

### 📌 Prerequisites

- Node.js (>= 18)
- npm or yarn

### 🔧 Installation

```bash
cd frontend/f

npm install
```

### 🚀 Run Development Server

```bash
npm run dev
```

### 🔐 Proxy Config

The frontend proxies API requests to the backend:

```json
"proxy": "http://localhost:8000"
```

---

## 📡 WebSocket & Channels Setup

Install Redis and make sure it's running:

```bash
redis-server
```

### ASGI Configuration

- ASGI app defined in: `your_project.routing.application`
- Channel layers use `channels_redis`

---

## 📬 Email Setup (Gmail)

Set in `settings.py`:

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'Your_email'
EMAIL_HOST_PASSWORD = 'Your_Password'
```

⚠️ **Tip:** Use `django-environ` or `python-decouple` to avoid exposing sensitive credentials.

---

## 🔐 Authentication

- Uses JWT with access/refresh tokens (`SimpleJWT`)
- Login & token refresh handled in React using `axios`

---

## 🧪 Testing

```bash
# Django tests
python manage.py test

# React linting
npm run lint
```

---

## 🔄 Celery (Optional)

```bash
# Start Celery worker
celery -A your_project worker --loglevel=info
```

---

## 🔐 CORS & CSRF

CORS is currently wide-open (`CORS_ALLOW_ALL_ORIGINS = True`). Update this for production security.

```python
CORS_ALLOWED_ORIGINS = [
  "http://localhost:5173",
  "https://aivis.jazaafood.com",
]
```

---

## 📦 Frontend Libraries Used

- **State:** Zustand, Redux, Redux Thunk
- **UI/UX:** Tailwind CSS, Framer Motion, Lucide
- **Voice/NLP:** react-speech-recognition, tensorflow universal-sentence-encoder
- **Forms:** react-hook-form
- **Notifications:** react-toastify, react-hot-toast

---

## 🔒 Security Considerations

- Move sensitive keys to environment variables
- Use HTTPS and CSRF protection in production
- Lock down allowed hosts and origins

---

## 🧠 AI & NLP Features

- Resume parsing & matching
- Sentiment/keyword scoring via Hugging Face
- Azure Speech-to-Text integration
- (Planned) Real-time feedback during interviews

---
