from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-your-secret-key-here')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'False') == 'True'

# settings.py

if os.environ.get('DATABASE_URL'):
    # WE ARE IN PRODUCTION (Railway)
    ALLOWED_HOSTS = [
        'examseatingsystem-production.up.railway.app',
    ]
else:
    # WE ARE LOCAL
    ALLOWED_HOSTS = ['localhost', '127.0.0.1']# settings.py

if os.environ.get('DATABASE_URL'):
    # WE ARE IN PRODUCTION (Railway)
    ALLOWED_HOSTS = [
        'examseatingsystem-production.up.railway.app',
    ]
else:
    # WE ARE LOCAL
    ALLOWED_HOSTS = ['localhost', '127.0.0.1']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'seating',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

if os.environ.get('DATABASE_URL'):
    # THIS RUNS ON RAILWAY: It automatically uses the live cloud MySQL database
    DATABASES = {
        'default': dj_database_url.config(conn_max_age=600)
    }

else:
    DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'ExamSeatingSystem',
        'USER': 'root',
        'PASSWORD': 'admin123',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ---------------------------------------------------------------------------
# Frontend (Vue/Vite) integration
# The Vite dev server runs on a different port (5173) than Django (8000),
# which the browser treats as a different "origin" - so both CORS and CSRF
# need to explicitly trust it, and cookies need to be allowed cross-origin.
# Update these if your frontend runs on a different host/port.
# ---------------------------------------------------------------------------

# CORS Configuration
if os.environ.get('DATABASE_URL'):
    # PRODUCTION (Railway)
    CORS_ALLOW_ALL_ORIGINS = False
    
    # Must match the Netlify URL EXACTLY. No trailing slash!
    CORS_ALLOWED_ORIGINS = [
        "https://creative-treacle-363fac.netlify.app",
    ]
    
    # This is required for POST requests (Login, Form Submission)
    CSRF_TRUSTED_ORIGINS = [
        "https://creative-treacle-363fac.netlify.app",
        "https://examseatingsystem-production.up.railway.app",
    ]
    
    FRONTEND_URL = 'https://creative-treacle-363fac.netlify.app'

    # ADD THESE 4 LINES FOR CROSS-DOMAIN LOGIN:
    SESSION_COOKIE_SAMESITE = 'None'
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SAMESITE = 'None'
    CSRF_COOKIE_SECURE = True
else:
    # LOCAL DEVELOPMENT
    CORS_ALLOWED_ORIGINS = [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
    ]
    CSRF_TRUSTED_ORIGINS = [
        'http://localhost:5173',
        'http://127.0.0.1:5173',
    ]
    FRONTEND_URL = 'http://localhost:5173'

CORS_ALLOW_CREDENTIALS = True

# DEV ONLY: prints emails to the runserver console instead of actually
# sending them, so password reset works out of the box with no setup.
# For production, swap this to a real backend, e.g.:
#   EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
#   EMAIL_HOST = 'smtp.yourprovider.com'
#   EMAIL_HOST_USER = '...'
#   EMAIL_HOST_PASSWORD = '...'
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@examhallsystem.local'