# ✅ Deployment Checklist

Use this checklist to ensure everything is configured correctly before and after deployment.

## Pre-Deployment

### Code Preparation
- [ ] All sensitive data removed from code (API keys, passwords, etc.)
- [ ] Environment variables template created (`.env.example`)
- [ ] `.env` files added to `.gitignore`
- [ ] `settings_production.py` created and configured
- [ ] Frontend API URL uses environment variable
- [ ] All hardcoded URLs replaced with environment variables

### GitHub
- [ ] Code pushed to GitHub repository
- [ ] `.gitignore` properly configured
- [ ] No secrets committed to repository

### Accounts Created
- [ ] Vercel account (frontend)
- [ ] Railway account (backend + database)
- [ ] Upstash account (Redis)
- [ ] Cloudinary account (media storage)

---

## Frontend Deployment (Vercel)

### Configuration
- [ ] Repository connected to Vercel
- [ ] Root directory set to `client`
- [ ] Build command: `npm run build`
- [ ] Output directory: `dist`
- [ ] Environment variable `VITE_API_URL` set (will update after backend deployment)

### Post-Deployment
- [ ] Frontend URL accessible
- [ ] No build errors
- [ ] Frontend loads correctly

---

## Backend Deployment (Railway)

### Database Setup
- [ ] PostgreSQL service created
- [ ] `DATABASE_URL` copied from Railway PostgreSQL service

### Django Service Setup
- [ ] Django service created
- [ ] Root directory set to `server/app`
- [ ] Start command configured: `gunicorn core.wsgi:application --bind 0.0.0.0:$PORT`

### Environment Variables Set
- [ ] `SECRET_KEY` (generated securely)
- [ ] `DEBUG=False`
- [ ] `ALLOWED_HOSTS=*.railway.app` (or your custom domain)
- [ ] `DATABASE_URL` (from PostgreSQL service)
- [ ] `UPSTASH_REDIS_URL` (from Upstash)
- [ ] `AZURE_SPEECH_KEY`
- [ ] `AZURE_SPEECH_REGION`
- [ ] `GROQ_API_KEY`
- [ ] `HF_TOKEN`
- [ ] `EMAIL_HOST_USER`
- [ ] `EMAIL_HOST_PASSWORD`
- [ ] `CLOUDINARY_CLOUD_NAME`
- [ ] `CLOUDINARY_API_KEY`
- [ ] `CLOUDINARY_API_SECRET`
- [ ] `FRONTEND_URL` (your Vercel URL)

### Database Operations
- [ ] Migrations run: `python manage.py migrate`
- [ ] Superuser created: `python manage.py createsuperuser`
- [ ] Database connection tested

### Post-Deployment
- [ ] Backend URL accessible
- [ ] API endpoints responding
- [ ] No startup errors in logs
- [ ] Health check endpoint works (if implemented)

---

## Redis Setup (Upstash)

- [ ] Upstash account created
- [ ] Redis database created
- [ ] `UPSTASH_REDIS_URL` copied
- [ ] Redis URL added to Railway environment variables
- [ ] Redis connection tested

---

## Media Storage (Cloudinary)

- [ ] Cloudinary account created
- [ ] Cloud name, API key, and secret copied
- [ ] Credentials added to Railway environment variables
- [ ] Media upload tested

---

## Integration Testing

### Frontend-Backend Connection
- [ ] Frontend `VITE_API_URL` updated with backend URL
- [ ] Frontend redeployed with new API URL
- [ ] CORS configured correctly
- [ ] API requests from frontend working

### Authentication
- [ ] User registration works
- [ ] User login works
- [ ] JWT tokens working
- [ ] Protected routes accessible after login
- [ ] Logout works

### File Uploads
- [ ] CV/resume upload works
- [ ] Profile image upload works
- [ ] Interview video upload works
- [ ] Files stored in Cloudinary
- [ ] Files accessible via URLs

### Core Features
- [ ] Job posting works
- [ ] Job application works
- [ ] Interview scheduling works
- [ ] Interview recording works
- [ ] Results display correctly

---

## Security Checklist

- [ ] `DEBUG=False` in production
- [ ] `SECRET_KEY` is secure and not in code
- [ ] All API keys in environment variables
- [ ] `ALLOWED_HOSTS` configured (not `*`)
- [ ] CORS origins restricted (not `*`)
- [ ] HTTPS enabled (automatic on Vercel/Railway)
- [ ] CSRF protection enabled
- [ ] Database credentials secure
- [ ] No sensitive data in logs

---

## Performance

- [ ] Static files served correctly
- [ ] Media files loading quickly
- [ ] Database queries optimized
- [ ] No memory leaks
- [ ] Response times acceptable

---

## Monitoring

- [ ] Railway logs accessible
- [ ] Vercel analytics set up (optional)
- [ ] Error tracking configured (optional)
- [ ] Uptime monitoring set up (optional)

---

## Documentation

- [ ] Deployment guide documented
- [ ] Environment variables documented
- [ ] API endpoints documented (optional)
- [ ] Troubleshooting guide created

---

## Post-Deployment

- [ ] Share deployment URLs with team
- [ ] Test all major features
- [ ] Monitor for errors
- [ ] Set up backups (if needed)
- [ ] Configure custom domain (optional)

---

## Troubleshooting Common Issues

### Backend Issues
- [ ] Check Railway logs for errors
- [ ] Verify all environment variables set
- [ ] Check database connection
- [ ] Verify Redis connection
- [ ] Check file permissions

### Frontend Issues
- [ ] Verify `VITE_API_URL` is correct
- [ ] Check browser console for errors
- [ ] Verify CORS configuration
- [ ] Check network tab for API calls

### Database Issues
- [ ] Verify `DATABASE_URL` format
- [ ] Check database is running
- [ ] Verify migrations applied
- [ ] Check connection limits

### Media Issues
- [ ] Verify Cloudinary credentials
- [ ] Check file size limits
- [ ] Verify upload permissions
- [ ] Check Cloudinary dashboard

---

## Success Criteria

✅ All services deployed and accessible  
✅ Frontend connects to backend  
✅ Authentication working  
✅ File uploads working  
✅ Core features functional  
✅ No critical errors  
✅ Performance acceptable  

---

**Last Updated**: After completing deployment, update this checklist with any project-specific items.

