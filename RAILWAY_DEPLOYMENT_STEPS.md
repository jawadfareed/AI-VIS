# 🚂 Railway Deployment - Step by Step Fix

Your Railway build is failing. Follow these steps to fix it:

## 🔍 The Problem

The build is failing because Railway needs to know:
1. Where your code is (root directory)
2. How to install dependencies
3. How to start your application

## ✅ Solution: Configure Railway Settings

### Step 1: Set Root Directory

1. Go to your Railway dashboard
2. Click on your **AI-VIS** Django service
3. Go to **Settings** tab
4. Find **Root Directory** setting
5. Set it to: `server`
6. Click **Save**

### Step 2: Verify Build Command

Railway should auto-detect, but verify:
- **Build Command**: `pip install -r requirements.txt` (or leave empty for auto-detect)
- Railway will automatically detect Python and install from requirements.txt

### Step 3: Set Start Command

In the same Settings tab, set:
- **Start Command**: `cd app && python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`

### Step 4: Add Environment Variables

Go to **Variables** tab and add:

```env
# Django
SECRET_KEY=<generate-a-new-secret-key>
DEBUG=False
ALLOWED_HOSTS=*.railway.app

# Database (from PostgreSQL service)
DATABASE_URL=<copy-from-postgres-service-variables>

# Redis (from Upstash)
UPSTASH_REDIS_URL=<your-upstash-redis-url>

# API Keys
AZURE_SPEECH_KEY=<your-key>
AZURE_SPEECH_REGION=eastus
GROQ_API_KEY=<your-key>
HF_TOKEN=<your-token>

# Email
EMAIL_HOST_USER=<your-email>
EMAIL_HOST_PASSWORD=<your-app-password>

# Cloudinary
CLOUDINARY_CLOUD_NAME=<your-cloud-name>
CLOUDINARY_API_KEY=<your-key>
CLOUDINARY_API_SECRET=<your-secret>

# Frontend
FRONTEND_URL=<your-vercel-url>
```

**To generate SECRET_KEY:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Step 5: Link PostgreSQL Service

1. Make sure you have a PostgreSQL service in your Railway project
2. In your Django service → **Variables** tab
3. Click **+ New Variable** → **Reference**
4. Select your PostgreSQL service
5. Select `DATABASE_URL`
6. This will automatically link the database

### Step 6: Redeploy

1. Go to **Deployments** tab
2. Click the three dots (⋯) on the latest deployment
3. Click **Redeploy**

## 🔍 Check Build Logs

After redeploying, check the logs:

1. Go to **Deployments** tab
2. Click on the latest deployment
3. Click **View Logs**

### What to Look For:

✅ **Good signs:**
- "Detected Python project"
- "Installing dependencies from requirements.txt"
- "Collecting Django..."
- "Successfully installed Django..."
- "Starting application..."

❌ **Error signs:**
- "File not found: requirements.txt" → Root directory wrong
- "Module not found" → Dependencies not installed
- "Port already in use" → Start command issue
- "Database connection failed" → DATABASE_URL missing/wrong

## 🐛 Common Issues & Fixes

### Issue 1: "requirements.txt not found"
**Fix:** Set Root Directory to `server` in Settings

### Issue 2: "Module 'core' not found"
**Fix:** Start command should include `cd app` before running gunicorn

### Issue 3: "Database connection failed"
**Fix:** 
- Make sure PostgreSQL service is created
- Link DATABASE_URL from PostgreSQL service variables
- Check DATABASE_URL format is correct

### Issue 4: "Build timeout"
**Fix:** Your project has heavy ML dependencies (TensorFlow, PyTorch). This might take a while. Railway free tier has build time limits. If it times out:
- Consider using Railway's paid tier
- Or optimize requirements.txt to exclude unused ML libraries for now

### Issue 5: "dlib installation failed"
**Fix:** dlib requires system dependencies. Railway/Nixpacks should handle this, but if it fails:
- You may need a custom Dockerfile
- Or remove dlib if not critical for now

## 📝 Quick Checklist

Before redeploying, make sure:

- [ ] Root Directory set to `server`
- [ ] Start Command includes `cd app`
- [ ] All environment variables set
- [ ] PostgreSQL service created and linked
- [ ] DATABASE_URL variable added
- [ ] SECRET_KEY generated and added
- [ ] DEBUG=False

## 🚀 After Successful Build

1. **Run migrations:**
   - Go to your service → **Deployments** → Click three dots → **Run Command**
   - Run: `cd app && python manage.py migrate`

2. **Create superuser:**
   - Run: `cd app && python manage.py createsuperuser`
   - Follow prompts

3. **Test your API:**
   - Visit: `https://your-app.railway.app/api/`
   - Should see API response or admin login

## 💡 Pro Tips

1. **Monitor logs** during first deployment to catch issues early
2. **Start simple** - get basic Django running first, then add ML features
3. **Use Railway's CLI** for easier debugging:
   ```bash
   railway login
   railway link
   railway run python manage.py migrate
   ```

## 🆘 Still Having Issues?

1. Check Railway's build logs for specific error messages
2. Verify your project structure matches:
   ```
   server/
   ├── requirements.txt
   └── app/
       ├── manage.py
       └── core/
           └── settings.py
   ```
3. Try deploying a minimal Django app first to test Railway setup
4. Check Railway documentation: https://docs.railway.app

---

**Once the build succeeds, your backend will be live!** 🎉

