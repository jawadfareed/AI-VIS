# ⚡ Quick Fix: "Error creating build plan with Railpack"

## 🎯 The Issue
Railway can't detect your project structure. This is a common issue.

## ✅ Fastest Fix: Use Dockerfile (2 minutes)

### Step 1: Change Builder in Railway
1. Go to Railway Dashboard → Your **AI-VIS** service
2. Click **Settings** tab
3. Scroll to **"Deploy"** section
4. Find **"Builder"** dropdown
5. Change from **"Nixpacks"** to **"Dockerfile"**
6. Set **Root Directory** to: `server`
7. Click **Save**

### Step 2: Redeploy
1. Go to **Deployments** tab
2. Click **Redeploy** button

**That's it!** The Dockerfile I created will handle everything.

---

## 🔄 Alternative: Fix Nixpacks

If you prefer Nixpacks:

1. **In Railway Settings:**
   - Set **Root Directory** to: `server`
   - **Builder**: Keep as "Nixpacks"
   - **Build Command**: Leave empty (auto-detect)
   - **Start Command**: `cd app && python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`

2. **Make sure `server/runtime.txt` exists** (it does - specifies Python 3.11)

3. **Redeploy**

---

## 🎯 Why Dockerfile is Better

Your project has heavy ML libraries (TensorFlow, PyTorch, dlib, OpenCV). Dockerfile:
- ✅ Handles system dependencies better
- ✅ More reliable builds
- ✅ Better for complex projects
- ✅ Faster subsequent builds (caching)

---

## 📋 What I've Created

1. ✅ `railway.json` in root (for Railway config)
2. ✅ `Dockerfile` in root (for Docker builds)
3. ✅ `server/Dockerfile` (alternative location)
4. ✅ `nixpacks.toml` in root (for Nixpacks)
5. ✅ Updated `server/nixpacks.toml`

---

## ✅ After Fixing

You should see in build logs:
- ✅ "Building Docker image..." (if using Dockerfile)
- ✅ OR "Detected Python project" (if using Nixpacks)
- ✅ "Installing dependencies..."
- ✅ "Build successful"

Then your app will start! 🚀

---

**Recommendation: Use Dockerfile (Solution 1)** - It's the most reliable for your project!

