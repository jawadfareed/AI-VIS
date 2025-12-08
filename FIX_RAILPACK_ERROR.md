# 🔧 Fix "Error creating build plan with Railpack"

## The Problem
Railway's Railpack can't detect how to build your project. This happens when Railway can't find the right configuration files.

## ✅ Solution 1: Move railway.json to Root (Easiest)

Railway looks for `railway.json` in the **root of your repository**, not in the `server/` folder.

### Steps:

1. **I've already created `railway.json` in the root** - it should be there now
2. **In Railway Dashboard:**
   - Go to your service → **Settings**
   - **Clear the Root Directory** (leave it empty or set to `/`)
   - Railway will now find `railway.json` in the root

3. **Redeploy**

## ✅ Solution 2: Use Dockerfile (More Reliable)

If Railpack still fails, use Docker instead:

### Steps:

1. **In Railway Dashboard:**
   - Go to your service → **Settings**
   - Find **"Deploy"** section
   - Change **"Builder"** from "Nixpacks" to **"Dockerfile"**
   - Set **Root Directory** to: `server`

2. **I've created Dockerfile in both root and server/** - Railway will use it

3. **Redeploy**

## ✅ Solution 3: Fix Root Directory + Nixpacks

If you want to stick with Nixpacks:

1. **In Railway Dashboard:**
   - Go to your service → **Settings**
   - Set **Root Directory** to: `server`
   - **Build Command**: Leave empty (auto-detect) OR set to: `pip install -r requirements.txt`
   - **Start Command**: `cd app && python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`

2. **Make sure these files exist in `server/` folder:**
   - ✅ `requirements.txt` (exists)
   - ✅ `runtime.txt` (exists - specifies Python version)
   - ✅ `app/manage.py` (exists)

3. **Redeploy**

## 🎯 Recommended: Use Dockerfile (Solution 2)

Dockerfile is more reliable for complex projects with ML dependencies. It gives you full control.

### Why Dockerfile is Better:
- ✅ More reliable for ML libraries (TensorFlow, PyTorch, dlib)
- ✅ Better control over system dependencies
- ✅ Faster builds (better caching)
- ✅ Works consistently

## 📋 Quick Fix Checklist

- [ ] `railway.json` is in **root** of repo (not in server/)
- [ ] OR switch to Dockerfile builder in Railway settings
- [ ] Root Directory set correctly in Railway
- [ ] All environment variables set
- [ ] Redeploy

## 🔍 Verify Your Setup

After fixing, check Railway logs. You should see:
- ✅ "Detected Dockerfile" (if using Docker)
- ✅ OR "Detected Python project" (if using Nixpacks)
- ✅ "Installing dependencies..."
- ✅ "Build successful"

## 🐛 Still Failing?

### Check These:

1. **GitHub connection:**
   - Make sure Railway is connected to your GitHub repo
   - Make sure the latest code is pushed to GitHub

2. **File locations:**
   ```
   Your Repo Root/
   ├── railway.json          ← Railway looks here
   ├── Dockerfile            ← Alternative
   └── server/
       ├── requirements.txt
       ├── Dockerfile        ← Alternative
       └── app/
           └── manage.py
   ```

3. **Railway settings:**
   - Builder: Nixpacks OR Dockerfile
   - Root Directory: empty (for root railway.json) OR `server` (for Dockerfile)
   - Start Command: Set correctly

## 💡 Pro Tip

**Use Dockerfile** - It's the most reliable option for your ML-heavy project. The Dockerfile I created handles all the system dependencies (OpenCV, dlib, etc.) that Nixpacks might struggle with.

---

**Try Solution 2 (Dockerfile) first** - it's the most reliable! 🐳

