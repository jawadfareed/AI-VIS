# 🚀 Free Deployment Guide for AI-VIS

This guide will help you deploy your AI-VIS project completely for free using various free-tier hosting services.

## 📋 Overview

Your project consists of:
- **Frontend**: React + Vite (Static files)
- **Backend**: Django REST API
- **Database**: PostgreSQL
- **Redis**: For Channels/WebSockets
- **Media Storage**: File uploads (CVs, videos, images)

## 🎯 Recommended Free Hosting Stack

### Option 1: Recommended (Easiest)
- **Frontend**: [Vercel](https://vercel.com) (Free forever)
- **Backend**: [Railway](https://railway.app) (Free $5/month credit)
- **Database**: Railway PostgreSQL (included)
- **Redis**: [Upstash](https://upstash.com) (Free tier: 10K commands/day)
- **Media**: [Cloudinary](https://cloudinary.com) (Free tier: 25GB storage)

### Option 2: Alternative
- **Frontend**: [Netlify](https://netlify.com) (Free tier)
- **Backend**: [Render](https://render.com) (Free tier with limitations)
- **Database**: [Supabase](https://supabase.com) (Free tier: 500MB)
- **Redis**: Upstash (Free tier)
- **Media**: Cloudinary (Free tier)

---

## 📦 Step 1: Prepare Your Project

### 1.1 Create Environment Variables Template

Create `.env.example` files for both frontend and backend (see files created).

### 1.2 Update Settings for Production

The `settings.py` file needs to be updated to use environment variables instead of hardcoded values.

---

## 🌐 Step 2: Deploy Frontend (Vercel - Recommended)

### 2.1 Install Vercel CLI (Optional)
```bash
npm install -g vercel
```

### 2.2 Deploy via Vercel Dashboard

1. Go to [vercel.com](https://vercel.com) and sign up/login
2. Click "Add New Project"
3. Import your GitHub repository
4. Configure:
   - **Framework Preset**: Vite
   - **Root Directory**: `client`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
   - **Install Command**: `npm install`

### 2.3 Add Environment Variables in Vercel

Go to Project Settings → Environment Variables:
```
VITE_API_URL=https://your-backend-url.railway.app
```

### 2.4 Update API Configuration

The frontend API base URL will be automatically set from `VITE_API_URL` environment variable.

---

## 🖥️ Step 3: Deploy Backend (Railway - Recommended)

### 3.1 Create Railway Account

1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. You'll get $5/month free credit (enough for small projects)

### 3.2 Deploy Django Backend

1. Click "New Project" → "Deploy from GitHub repo"
2. Select your repository
3. Add a **PostgreSQL** service (Railway will create one automatically)
4. Add a **Redis** service (or use Upstash - see Step 4)

### 3.3 Configure Environment Variables

In Railway, go to your Django service → Variables tab, add:

```env
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-backend-url.railway.app,*.railway.app

# Database (Railway auto-provides these)
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Redis (if using Railway Redis)
REDIS_URL=redis://default:password@host:port

# Or use Upstash Redis (recommended)
UPSTASH_REDIS_URL=redis://default:password@host:port

# API Keys
AZURE_SPEECH_KEY=your-azure-key
AZURE_SPEECH_REGION=eastus
GROQ_API_KEY=your-groq-key
HF_TOKEN=your-huggingface-token

# Email
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Media Storage (Cloudinary)
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
```

### 3.4 Create Railway Configuration File

Create `railway.json` in the `server` directory (see file created).

### 3.5 Run Migrations

In Railway, add a one-time command:
```bash
python manage.py migrate
```

Or use Railway's CLI:
```bash
railway run python manage.py migrate
```

### 3.6 Create Superuser

```bash
railway run python manage.py createsuperuser
```

---

## 🗄️ Step 4: Setup Redis (Upstash - Free)

### 4.1 Create Upstash Account

1. Go to [upstash.com](https://upstash.com)
2. Sign up (free tier: 10K commands/day)
3. Create a new Redis database

### 4.2 Get Redis URL

Copy the Redis URL from Upstash dashboard and add it to Railway environment variables as `UPSTASH_REDIS_URL`.

### 4.3 Update Django Settings

Update `settings.py` to use the Upstash Redis URL (see updated settings file).

---

## 📁 Step 5: Setup Media Storage (Cloudinary - Free)

### 5.1 Create Cloudinary Account

1. Go to [cloudinary.com](https://cloudinary.com)
2. Sign up (free tier: 25GB storage, 25GB bandwidth/month)
3. Get your credentials from dashboard

### 5.2 Install Django Cloudinary

Add to `requirements.txt`:
```
django-cloudinary-storage==0.3.0
cloudinary==1.36.0
```

### 5.3 Update Django Settings

Add Cloudinary configuration (see updated settings file).

---

## 🔄 Step 6: Update Django Settings for Production

Key changes needed:
1. Use environment variables for all secrets
2. Configure Cloudinary for media files
3. Update Redis configuration
4. Set proper CORS origins
5. Configure static files with WhiteNoise

---

## 🚀 Step 7: Deploy!

### 7.1 Frontend Deployment

After configuring Vercel, your frontend will auto-deploy on every git push.

### 7.2 Backend Deployment

Railway will auto-deploy on every push to your main branch.

### 7.3 Update Frontend API URL

Make sure your frontend's `VITE_API_URL` points to your Railway backend URL.

---

## 🔧 Alternative: Render.com Deployment

If Railway doesn't work, use Render:

### Backend on Render:
1. Go to [render.com](https://render.com)
2. Create new "Web Service"
3. Connect GitHub repo
4. Settings:
   - **Build Command**: `cd server/app && pip install -r requirements.txt`
   - **Start Command**: `cd server/app && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`
   - **Environment**: Python 3

### Database on Render:
1. Create new "PostgreSQL" service
2. Copy connection string to environment variables

**Note**: Render free tier spins down after 15 minutes of inactivity (takes ~30s to wake up).

---

## 📝 Post-Deployment Checklist

- [ ] Frontend deployed and accessible
- [ ] Backend API responding
- [ ] Database migrations run
- [ ] Superuser created
- [ ] Redis connected
- [ ] Media uploads working (Cloudinary)
- [ ] CORS configured correctly
- [ ] Environment variables set
- [ ] HTTPS enabled (automatic on Vercel/Railway)
- [ ] Test authentication flow
- [ ] Test file uploads

---

## 🆘 Troubleshooting

### Backend not starting
- Check Railway logs
- Verify all environment variables are set
- Check database connection

### Frontend can't connect to backend
- Verify `VITE_API_URL` is correct
- Check CORS settings in Django
- Ensure backend URL is in `ALLOWED_HOSTS`

### Media files not uploading
- Verify Cloudinary credentials
- Check file size limits
- Review Cloudinary dashboard

### Redis connection issues
- Verify Redis URL format
- Check Upstash dashboard for connection status
- Review channel layers configuration

---

## 💰 Cost Breakdown (Free Tier Limits)

| Service | Free Tier | Your Usage |
|---------|-----------|------------|
| Vercel | Unlimited | ✅ Free |
| Railway | $5/month credit | ✅ Free (if under limit) |
| Upstash Redis | 10K commands/day | ✅ Free |
| Cloudinary | 25GB storage | ✅ Free |
| Supabase (if used) | 500MB database | ✅ Free |

**Total Cost: $0/month** 🎉

---

## 🔐 Security Notes

1. **Never commit** `.env` files or secrets
2. Use environment variables for all sensitive data
3. Set `DEBUG=False` in production
4. Configure proper `ALLOWED_HOSTS`
5. Use HTTPS (automatic on Vercel/Railway)
6. Rotate API keys regularly

---

## 📚 Additional Resources

- [Vercel Documentation](https://vercel.com/docs)
- [Railway Documentation](https://docs.railway.app)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/)
- [Upstash Redis Docs](https://docs.upstash.com/redis)
- [Cloudinary Django Guide](https://cloudinary.com/documentation/django_integration)

---

## 🎉 You're Done!

Your AI-VIS application should now be live on the internet for free! Share your deployed URLs and enjoy! 🚀

