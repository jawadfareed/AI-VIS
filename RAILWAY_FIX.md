# 🔧 Railway Deployment Fix

## Issue
The Railway build is failing because the build command is trying to install requirements from the wrong path.

## Solution

### Option 1: Configure Root Directory in Railway (Recommended)

1. In Railway dashboard, go to your Django service
2. Click **Settings** tab
3. Set **Root Directory** to: `server`
4. The build command will automatically work with the updated `railway.json`

### Option 2: Manual Configuration

If Railway doesn't auto-detect, manually set:

**In Railway Service Settings:**
- **Root Directory**: `server`
- **Build Command**: `pip install -r requirements.txt && cd app`
- **Start Command**: `cd app && python manage.py migrate && gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`

### Option 3: Move requirements.txt (Alternative)

If the above doesn't work, you can move `requirements.txt` to `server/app/requirements.txt` and update the build command to:
```json
"buildCommand": "cd app && pip install -r requirements.txt"
```

## Common Railway Build Issues

### 1. Python Version
Make sure `server/app/runtime.txt` specifies Python version:
```
python-3.11.0
```

### 2. Missing Dependencies
Railway uses Nixpacks which auto-detects Python projects. If it doesn't:
- Make sure `requirements.txt` is in the `server/` directory
- Make sure `manage.py` is in `server/app/` directory

### 3. Environment Variables
Make sure all required environment variables are set in Railway:
- `SECRET_KEY`
- `DATABASE_URL` (from PostgreSQL service)
- `DEBUG=False`
- All API keys

### 4. Database Connection
- Make sure PostgreSQL service is created
- Link it to your Django service
- Copy `DATABASE_URL` from PostgreSQL service variables

## Quick Fix Steps

1. **Go to Railway Dashboard** → Your Django service
2. **Settings** → Set **Root Directory** to `server`
3. **Variables** → Add all required environment variables
4. **Redeploy** → Click "Redeploy" button

## Verify Build

After fixing, check the build logs:
- Should see: "Installing dependencies from requirements.txt"
- Should see: "Collecting Django..."
- Should see: "Successfully installed..."

If you see errors, check:
- Python version compatibility
- Missing system dependencies (for ML libraries like OpenCV, dlib)
- Large dependencies timing out (TensorFlow, PyTorch)

## ML Library Issues

Your project uses heavy ML libraries (TensorFlow, PyTorch, OpenCV, dlib). These might cause issues:

1. **Build timeout**: Large dependencies might timeout
   - Solution: Railway free tier has build time limits. Consider using lighter alternatives or upgrading

2. **System dependencies**: dlib, OpenCV need system libraries
   - Railway/Nixpacks should handle this, but if not, you may need a custom Dockerfile

3. **Memory issues**: ML models are large
   - Consider loading models on-demand or using external ML services

## Next Steps

1. Fix the root directory in Railway
2. Set all environment variables
3. Redeploy
4. Check logs for any remaining errors
5. If ML libraries are the issue, consider:
   - Using Railway's paid tier for more resources
   - Moving ML processing to a separate service
   - Using lighter ML libraries

