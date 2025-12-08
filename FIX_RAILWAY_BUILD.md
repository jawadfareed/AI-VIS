# 🔧 Quick Fix for Railway Build Failure

## The Issue
Your Railway build is failing. The most common cause is incorrect root directory configuration.

## ⚡ Quick Fix (2 minutes)

### In Railway Dashboard:

1. **Go to your AI-VIS service** → Click **Settings**

2. **Set Root Directory:**
   - Find "Root Directory" field
   - Enter: `server`
   - Click **Save**

3. **Verify Start Command:**
   - Should be: `cd app && python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`
   - If empty, add it manually

4. **Add Environment Variables** (Variables tab):
   ```env
   SECRET_KEY=<generate-new-key>
   DEBUG=False
   ALLOWED_HOSTS=*.railway.app
   DATABASE_URL=<from-postgres-service>
   ```

5. **Redeploy:**
   - Go to **Deployments** tab
   - Click **Redeploy** button

## 🎯 That's It!

The build should now work. Railway will:
- Auto-detect Python project
- Install from `server/requirements.txt`
- Start your Django app

## 📋 If Still Failing

Check the build logs and look for:
- ❌ "File not found" → Root directory still wrong
- ❌ "Module not found" → Missing environment variables
- ❌ "Database error" → DATABASE_URL not set
- ❌ "Build timeout" → ML libraries too large (see below)

## ⚠️ ML Libraries Issue

Your project uses heavy ML libraries (TensorFlow, PyTorch, dlib, OpenCV). These might:
- Take a long time to build (5-10 minutes)
- Cause build timeouts on free tier
- Require more memory

**If build times out:**
1. Try again (sometimes it works on retry)
2. Consider Railway paid tier ($5/month)
3. Or temporarily comment out heavy ML deps in requirements.txt to test basic deployment first

## ✅ Success Indicators

After redeploy, you should see in logs:
- ✅ "Detected Python"
- ✅ "Installing dependencies"
- ✅ "Successfully installed Django"
- ✅ "Starting application"
- ✅ "Application started"

Then visit your Railway URL to test!

---

**Need more help?** See `RAILWAY_DEPLOYMENT_STEPS.md` for detailed guide.

