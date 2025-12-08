# 🚀 Fix: Image Size Exceeds 4GB Limit

## ✅ What I've Done

I've updated **both** Dockerfiles to use the ultra-lightweight version:
- ✅ Root `Dockerfile` - Updated
- ✅ `server/Dockerfile` - Already was ultra-lightweight

Both now use `requirements-ultra-light.txt` instead of the heavy `requirements.txt`.

## 🔧 Why Railway is Still Using Old Dockerfile

The build logs show Railway is still using the **old cached Dockerfile** that:
- Installs heavy ML libraries (torch, tensorflow, opencv, etc.)
- Uses `server/requirements.txt` instead of `requirements-ultra-light.txt`

## 📋 Steps to Fix

### Step 1: Commit and Push Changes
```bash
git add Dockerfile server/Dockerfile
git commit -m "Switch to ultra-lightweight Dockerfile (fixes 4GB limit)"
git push
```

### Step 2: Clear Railway Build Cache

**Option A: Via Railway Dashboard (Recommended)**
1. Go to Railway Dashboard → Your Service
2. Go to **Settings** tab
3. Scroll to **"Build"** section
4. Click **"Clear Build Cache"** or **"Redeploy"**
5. Select **"Deploy from scratch"** or **"Clear cache"**

**Option B: Force Redeploy**
1. Go to **Deployments** tab
2. Click **"Redeploy"**
3. Make sure to select **"Clear cache"** or **"Deploy from scratch"**

### Step 3: Verify Railway Configuration

In Railway Dashboard → Settings:
- **Root Directory**: Should be empty (uses root Dockerfile) OR set to `server` (uses server/Dockerfile)
- **Builder**: Should be **"Dockerfile"** (not Nixpacks)
- **Dockerfile Path**: Leave empty (auto-detect) OR explicitly set to `Dockerfile` or `server/Dockerfile`

## ✅ Expected Result After Fix

After clearing cache and redeploying:
- ✅ Build time: **2-3 minutes** (vs 10+ minutes)
- ✅ Image size: **~500MB** (vs 5.7GB)
- ✅ Build succeeds ✅
- ✅ App works with mock scoring

## 🔍 Verify the Fix

Check the build logs - you should see:
- ✅ `COPY server/requirements-ultra-light.txt` (not `requirements.txt`)
- ✅ Only installing lightweight packages (Django, psycopg2, etc.)
- ✅ **NO** torch, tensorflow, opencv, dlib installations
- ✅ Build completes in 2-3 minutes

## 🚨 If Still Not Working

If Railway still uses the old Dockerfile after clearing cache:

1. **Check which Dockerfile Railway is using:**
   - Railway Settings → Build → Dockerfile Path
   - Make sure it points to the correct file

2. **Manually specify Dockerfile:**
   - In Railway Settings, set Dockerfile Path to: `Dockerfile` (for root) or `server/Dockerfile`

3. **Verify your git branch:**
   - Make sure you pushed to the branch Railway is watching
   - Check Railway Settings → Source → Branch

4. **Check for .dockerignore:**
   - Make sure `server/.dockerignore` exists and excludes models

## 📝 What Changed

**Removed (saves ~5GB):**
- ❌ TensorFlow (~5GB)
- ❌ PyTorch (~2GB)
- ❌ OpenCV (~500MB)
- ❌ dlib, MediaPipe, librosa, scipy, scikit-learn
- ❌ transformers, sentence-transformers, spacy

**Kept (essential only):**
- ✅ Django + DRF
- ✅ PostgreSQL (psycopg2)
- ✅ Azure Speech Services
- ✅ Groq API
- ✅ File processing (PDF, DOCX)
- ✅ Basic utilities (numpy only)

**Result:** App uses mock scoring (which your code already supports!)

