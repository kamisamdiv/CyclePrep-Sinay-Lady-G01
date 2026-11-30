"""
Django settings for the CyclePrep project.

Secrets (SECRET_KEY, database credentials) are loaded from a .env file
that is NOT committed to GitHub. See .env.example for the required keys.
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load variables from the .env file in the project root
load_dotenv(BASE_DIR / '.env')


# Security
SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    raise RuntimeError('SECRET_KEY is missing. Add it to your .env file.')

DEBUG = os.getenv('DEBUG', 'False') == 'True'

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv('ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')
    if host.strip()
]

# Browser security headers and cookies
X_FRAME_OPTIONS = 'DENY'                 # the site cannot be shown inside another site's frame
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True           # JavaScript cannot read the session cookie
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
# Turn these on in .env once the site runs on HTTPS (they break plain http://)
SESSION_COOKIE_SECURE = os.getenv('SECURE_COOKIES', 'False') == 'True'
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE


# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Local apps
    'accounts',
    'cycles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'cycleprep.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'cycleprep.wsgi.application'


# Database: Supabase (PostgreSQL)
# Credentials come from .env. SQLite is NOT used.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'postgres'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'OPTIONS': {
            'sslmode': 'require',
        },
        # `manage.py test` creates a separate test_postgres database and
        # deletes it afterwards, so tests never touch the real data.
    }
}

# Fallback only for running tests without internet access:
# set TEST_WITH_SQLITE=True in .env. The app itself always uses Supabase.
if 'test' in sys.argv and os.getenv('TEST_WITH_SQLITE', 'False') == 'True':
    DATABASES['default'] = {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Manila'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# User-uploaded files (profile photos)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'


# Authentication
LOGIN_URL = 'login'                 # where @login_required sends logged-out users
LOGIN_REDIRECT_URL = 'dashboard'    # after login, go to the role-based redirect
LOGOUT_REDIRECT_URL = 'login'


# Email (period heads-up reminders: python manage.py send_reminders)
# The default console backend prints emails in the terminal, so no real
# account is needed during development. Set the SMTP values in .env to send
# real emails (for example a Gmail address with an App Password).
EMAIL_BACKEND = os.getenv('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend')
EMAIL_HOST = os.getenv('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.getenv('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.getenv('EMAIL_USE_TLS', 'True') == 'True'
EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'CyclePrep <no-reply@cycleprep.local>')


# Logging: with DEBUG=False, visitors see the custom 500 page and the
# real error is printed in the terminal instead of a traceback page.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'loggers': {'django': {'handlers': ['console'], 'level': 'WARNING'}},
}


# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
