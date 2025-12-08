# ⚡ Quick Switch to Ultra-Lightweight Deployment

## Current Problem
Your build is still using the full Dockerfile with ML models → **5.7 GB** (exceeds 4.0 GB limit)

## ✅ Solution: Switch to Ultra-Light Dockerfile

### Option 1: Rename File (Easiest)

1. **In your local repository:**
   - Delete or rename `server/Dockerfile` (the heavy one)
   - Rename `server/Dockerfile.ultra-light` to `server/Dockerfile`
   
2. **Commit and push:**
   ```bash
   git add server/Dockerfile server/Dockerfile.ultra-light
   git commit -m "Switch to ultra-lightweight Dockerfile"
   git push
   ```

3. **Railway will auto-detect the new Dockerfile**

### Option 2: Configure in Railway (If Option 1 doesn't work)

1. **In Railway Dashboard:**
   - Go to your service → **Settings**
   - Find **"Dockerfile Path"** or **"Build"** section
   - Set to: `server/Dockerfile.ultra-light`
   - Save

2. **Redeploy**

### Option 3: Use requirements-ultra-light.txt

If Railway still uses the old Dockerfile, you can also:

1. **Rename requirements file:**
   - Rename `server/requirements.txt` to `server/requirements-full.txt` (backup)
   - Rename `server/requirements-ultra-light.txt` to `server/requirements.txt`

2. **Update Dockerfile to use the new requirements:**
   - The Dockerfile should already reference `requirements.txt`
   - It will now use the lightweight version

3. **Commit and push**

## 📋 Quick Checklist

- [ ] Switch to `Dockerfile.ultra-light` (rename or configure)
- [ ] Add environment variable: `USE_MOCK_SCORING=true` (optional but recommended)
- [ ] Commit and push changes
- [ ] Redeploy in Railway
- [ ] Verify build succeeds (~500MB instead of 5.7GB)

## ✅ Expected Result

After switching:
- ✅ Build time: **2-3 minutes** (vs 6+ minutes)
- ✅ Image size: **~500MB** (vs 5.7GB)
- ✅ Build succeeds ✅
- ✅ App works with mock scoring

## 🚀 Quick Command (If using git)

```bash
cd server
mv Dockerfile Dockerfile.full.backup
mv Dockerfile.ultra-light Dockerfile
mv requirements.txt requirements-full.txt
mv requirements-ultra-light.txt requirements.txt
cd ..
git add server/
git commit -m "Switch to ultra-lightweight deployment"
git push
```

Then redeploy in Railway!

---

**Do this now and your build will succeed!** 🎯

