"""
Helper script to update Django settings for production deployment.
Run this script to automatically switch to production settings.
"""
import os
import sys

def update_wsgi():
    """Update wsgi.py to use production settings"""
    wsgi_path = os.path.join(os.path.dirname(__file__), 'core', 'wsgi.py')
    
    with open(wsgi_path, 'r') as f:
        content = f.read()
    
    # Check if already updated
    if 'settings_production' in content:
        print("✅ wsgi.py already configured for production")
        return
    
    # Update the settings module
    old_line = "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')"
    new_content = """# Use production settings if DJANGO_SETTINGS_MODULE is not set and we're in production
settings_module = os.environ.get('DJANGO_SETTINGS_MODULE', 'core.settings')
# If in production (Railway, Render, etc.), use production settings
if os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RENDER') or os.environ.get('DATABASE_URL'):
    if settings_module == 'core.settings':
        settings_module = 'core.settings_production'

os.environ.setdefault('DJANGO_SETTINGS_MODULE', settings_module)"""
    
    content = content.replace(old_line, new_content)
    
    with open(wsgi_path, 'w') as f:
        f.write(content)
    
    print("✅ Updated wsgi.py for production")

def update_manage():
    """Update manage.py to use production settings when appropriate"""
    manage_path = os.path.join(os.path.dirname(__file__), 'manage.py')
    
    with open(manage_path, 'r') as f:
        content = f.read()
    
    # Check if already updated
    if 'settings_production' in content:
        print("✅ manage.py already configured for production")
        return
    
    old_line = "os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')"
    new_line = """# Use production settings in production environment
settings_module = os.environ.get('DJANGO_SETTINGS_MODULE', 'core.settings')
if os.environ.get('RAILWAY_ENVIRONMENT') or os.environ.get('RENDER') or os.environ.get('DATABASE_URL'):
    if settings_module == 'core.settings':
        settings_module = 'core.settings_production'
os.environ.setdefault('DJANGO_SETTINGS_MODULE', settings_module)"""
    
    content = content.replace(old_line, new_line)
    
    with open(manage_path, 'w') as f:
        f.write(content)
    
    print("✅ Updated manage.py for production")

if __name__ == '__main__':
    print("🔄 Updating Django settings for production...")
    update_wsgi()
    update_manage()
    print("\n✅ All settings updated!")
    print("\n📝 Note: Make sure to set environment variables in your hosting platform:")
    print("   - SECRET_KEY")
    print("   - DATABASE_URL")
    print("   - UPSTASH_REDIS_URL")
    print("   - All API keys (Azure, Groq, HuggingFace)")
    print("   - Cloudinary credentials")
    print("   - FRONTEND_URL")

