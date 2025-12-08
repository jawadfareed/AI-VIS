# 🚀 Quick Start: Deploy AI-VIS for Free in 30 Minutes

Follow these steps to get your application live on the internet for free!

## Prerequisites
- GitHub account
- Email accounts for: Vercel, Railway, Upstash, Cloudinary

---

## Step 1: Push Code to GitHub (5 min)

1. Initialize git (if not already done):
```bash
git init
git add .
git commit -m "Initial commit"
```

2. Create a new repository on GitHub and push:
```bash
git remote add origin https://github.com/yourusername/ai-vis.git
git branch -M main
git push -u origin main
```

---

## Step 2: Deploy Frontend on Vercel (5 min)

1. Go to [vercel.com](https://vercel.com) and sign up with GitHub
2. Click "Add New Project"
3. Import your GitHub repository
4. Configure:
   - **Framework Preset**: Vite
   - **Root Directory**: `client`
   - **Build Command**: `npm run build` (auto-detected)
   - **Output Directory**: `dist` (auto-detected)
5. Add Environment Variable:
   - Key: `VITE_API_URL`
   - Value: `https://your-backend.railway.app` (you'll update this after backend deployment)
6. Click "Deploy"
7. **Copy your frontend URL** (e.g., `https://ai-vis.vercel.app`)

---

## Step 3: Deploy Backend on Railway (10 min)

### 3.1 Setup Railway
1. Go to [railway.app](https://railway.app) and sign up with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Select your repository

### 3.2 Add PostgreSQL Database
1. In your Railway project, click "+ New"
2. Select "Database" → "PostgreSQL"
3. Railway will automatically create a PostgreSQL database
4. Click on the database service → "Variables" tab
5. **Copy the DATABASE_URL** (you'll need this)

### 3.3 Configure Django Service
1. Click "+ New" → "GitHub Repo" → Select your repo again
2. Railway will detect it's a Python project
3. Go to the service → "Settings" tab:
   - **Root Directory**: `server/app`
   - **Start Command**: `gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`
4. Go to "Variables" tab and add:

```env
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=*.railway.app
DATABASE_URL=<paste the DATABASE_URL from PostgreSQL service>
```

**Generate SECRET_KEY:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 3.4 Add Your API Keys
Add these to Railway Variables:
```env
AZURE_SPEECH_KEY=your-azure-key
AZURE_SPEECH_REGION=eastus
GROQ_API_KEY=your-groq-key
HF_TOKEN=your-huggingface-token
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
FRONTEND_URL=https://your-frontend.vercel.app
```

### 3.5 Run Migrations
1. In Railway, go to your Django service
2. Click "Deployments" → "View Logs"
3. Click the three dots → "Run Command"
4. Run: `python manage.py migrate`
5. Run: `python manage.py createsuperuser` (follow prompts)

### 3.6 Get Backend URL
1. Click on your Django service → "Settings"
2. **Copy the generated domain** (e.g., `https://ai-vis-production.up.railway.app`)

---

## Step 4: Setup Redis on Upstash (3 min)

1. Go to [upstash.com](https://upstash.com) and sign up
2. Click "Create Database"
3. Choose "Global" region (closest to your backend)
4. Click "Create"
5. Copy the **UPSTASH_REDIS_URL** (looks like `redis://default:password@host:port`)
6. Add to Railway Variables:
   - Key: `UPSTASH_REDIS_URL`
   - Value: `<paste the URL>`

---

## Step 5: Setup Media Storage on Cloudinary (3 min)

1. Go to [cloudinary.com](https://cloudinary.com) and sign up
2. Go to Dashboard
3. Copy these values:
   - Cloud Name
   - API Key
   - API Secret
4. Add to Railway Variables:
```env
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
```

---

## Step 6: Update Frontend API URL (2 min)

1. Go back to Vercel
2. Go to your project → "Settings" → "Environment Variables"
3. Update `VITE_API_URL` with your Railway backend URL
4. Go to "Deployments" → Click the three dots on latest deployment → "Redeploy"

---

## Step 7: Update Django Settings (2 min)

You need to update `server/app/core/settings.py` to use production settings:

1. In Railway, add one more variable:
```env
DJANGO_SETTINGS_MODULE=core.settings_production
```

2. Or update your `manage.py` and `wsgi.py` to use production settings (see instructions in DEPLOYMENT.md)

---

## Step 8: Test Your Deployment

1. Visit your Vercel frontend URL
2. Try to register/login
3. Test file uploads
4. Check Railway logs if anything fails

---

## 🎉 You're Done!

Your application should now be live! 

**Frontend**: `https://your-app.vercel.app`  
**Backend**: `https://your-app.railway.app`

---

## 🔧 Troubleshooting

### Backend not starting
- Check Railway logs: Service → "Deployments" → "View Logs"
- Verify all environment variables are set
- Make sure `DATABASE_URL` is correct

### Frontend can't connect
- Verify `VITE_API_URL` in Vercel matches Railway backend URL
- Check CORS settings in Django
- Ensure backend URL is in `ALLOWED_HOSTS`

### Database errors
- Run migrations: `railway run python manage.py migrate`
- Check database connection string

### Media uploads failing
- Verify Cloudinary credentials
- Check file size limits

---

## 📝 Next Steps

1. Set up custom domain (optional)
2. Configure email service properly
3. Set up monitoring/logging
4. Enable backups for database

---

## 💰 Cost: $0/month

All services used are free tier:
- ✅ Vercel: Free forever
- ✅ Railway: $5/month credit (free tier)
- ✅ Upstash: 10K commands/day free
- ✅ Cloudinary: 25GB storage free

Enjoy your free deployment! 🚀

