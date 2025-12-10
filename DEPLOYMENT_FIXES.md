# Deployment Fixes - Package Installation and Staticfiles Issues

## Issues Identified

### 1. Missing ML Packages Warnings
**Symptoms:**
```
WARNING: sklearn not available - using simple text matching
WARNING: sentence-transformers not available
```

**Root Causes:**
- Packages are in `requirements.txt` but may fail to install due to:
  - Missing system dependencies (gcc, g++, make) for building native extensions
  - Installation timeouts on platforms with resource limits
  - Memory constraints during installation
  - Silent installation failures

**Solutions Applied:**
1. ✅ Added system dependencies to `nixpacks.toml`: `gcc`, `g++`, `make`
2. ✅ Updated pip installation commands with `--no-cache-dir` flag
3. ✅ Added `setuptools wheel` upgrade before installation
4. ✅ Created verification script in `start.sh`

### 2. Staticfiles Directory Warning
**Symptoms:**
```
UserWarning: No directory at: /app/app/staticfiles/
```

**Root Causes:**
- Django's WhiteNoise middleware expects `STATIC_ROOT` directory to exist
- `collectstatic` command not being run before server starts
- Directory not created during build/runtime

**Solutions Applied:**
1. ✅ Added `mkdir -p staticfiles` to all startup commands
2. ✅ Added `collectstatic --noinput` to all deployment configs
3. ✅ Updated Dockerfile to create directory during build
4. ✅ Added fallback (`|| true`) to prevent startup failures

## Files Modified

### Deployment Configuration Files:
1. **`server/nixpacks.toml`**
   - Added system dependencies: `gcc`, `g++`, `make`
   - Updated install commands with proper pip flags
   - Added staticfiles creation and collectstatic to startup

2. **`server/railway.json`**
   - Updated buildCommand with pip upgrade
   - Added staticfiles creation to startCommand
   - Added collectstatic to startup sequence

3. **`server/render.yaml`**
   - Fixed incorrect requirements.txt path (`server/app` → `server`)
   - Added staticfiles creation and collectstatic
   - Updated buildCommand with proper pip flags

4. **`nixpacks.toml`** (root)
   - Added system dependencies
   - Updated install commands
   - Added staticfiles handling

5. **`server/Dockerfile`**
   - Already had staticfiles creation (from previous fix)
   - Ensures directory exists at build time

6. **`server/Procfile`**
   - Already updated with collectstatic (from previous fix)

### New Files Created:
- **`server/start.sh`** - Comprehensive startup script with package verification

## Potential Remaining Issues

### If packages still fail to install:

1. **Memory/Resource Limits:**
   - `torch` and `tensorflow` are very large (~2-5GB combined)
   - Consider using `requirements-ultra-light.txt` for Railway deployments
   - Or use separate requirements files for different platforms

2. **Installation Timeouts:**
   - Some platforms have build time limits
   - Consider pre-building Docker images instead of building on-platform

3. **Package Conflicts:**
   - `torch` and `tensorflow` can conflict
   - Consider using only one ML framework if possible

### Recommended Actions:

1. **For Railway/Render (if packages fail):**
   - Switch to `requirements-ultra-light.txt` which excludes heavy ML packages
   - The code gracefully handles missing packages with fallbacks

2. **For Docker deployments:**
   - Use the updated Dockerfile which includes all packages
   - Build locally and push to registry if platform builds fail

3. **Monitor installation logs:**
   - Check build logs for specific package installation errors
   - Look for memory/timeout errors during `torch` or `tensorflow` installation

## Testing the Fixes

After deploying with these changes:

1. Check build logs for:
   - Successful installation of `scikit-learn` and `sentence-transformers`
   - No warnings about missing packages
   - Staticfiles directory creation

2. Check runtime logs for:
   - No staticfiles directory warnings
   - Successful application startup
   - Package availability messages (if using start.sh)

3. Verify functionality:
   - CV scoring should use enhanced algorithms (if packages installed)
   - Static files should be served correctly
   - No middleware warnings in logs

## Alternative: Using Ultra-Light Requirements

If package installation continues to fail due to platform constraints:

```bash
# Update nixpacks.toml to use ultra-light requirements
[phases.install]
cmds = [
  "pip install --upgrade pip setuptools wheel",
  "pip install --no-cache-dir -r requirements-ultra-light.txt"
]
```

The application will work with fallback algorithms, but enhanced CV scoring will be limited.

