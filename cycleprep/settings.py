"""
Django settings for the CyclePrep project.

Secrets (SECRET_KEY, database credentials) are loaded from an env file
(.env by default, or the file named in ENV_FILE) that is NOT committed to
GitHub. See .env.example for the required keys.
"""
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load variables from the .env file in the project root.
# To use a different file (for example the one provided by the instructor),
# set ENV_FILE to its path, e.g.  ENV_FILE=sir.env  or  ENV_FILE=C:/path/to/.env
ENV_FILE = os.getenv('ENV_FILE', '.env')
ENV_PATH = Path(ENV_FILE) if Path(ENV_FILE).is_absolute() else BASE_DIR / ENV_FILE
load_dotenv(ENV_PATH)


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

# Vercel sets these automatically: VERCEL_URL is the address of each deployment,
# VERCEL_PROJECT_PRODUCTION_URL is the main link (e.g. cycleprep.vercel.app)
ON_VERCEL = os.getenv('VERCEL') == '1'
VERCEL_HOSTS = [
    host for host in (os.getenv('VERCEL_URL'), os.getenv('VERCEL_PROJECT_PRODUCTION_URL'))
    if host
]
ALLOWED_HOSTS += VERCEL_HOSTS

# Full origins (with https://) that may submit forms, e.g. https://cycleprep.vercel.app
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
CSRF_TRUSTED_ORIGINS += [f'https://{host}' for host in VERCEL_HOSTS]

# Browser security headers and cookies
X_FRAME_OPTIONS = 'DENY'                 # the site cannot be shown inside another site's frame
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_HTTPONLY = True           # JavaScript cannot read the session cookie
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
# Turn these on in .env once the site runs on HTTPS (they break plain http://)
SESSION_COOKIE_SECURE = os.getenv('SECURE_COOKIES', 'False') == 'True'
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
# The hosting platform ends HTTPS at its proxy and forwards plain HTTP to
# the app, so trust its X-Forwarded-Proto header to know the request was HTTPS.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = os.getenv('SECURE_SSL_REDIRECT', 'False') == 'True'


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
    'whitenoise.middleware.WhiteNoiseMiddleware',   # serves static files in production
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


# Database
# The settings are picked in this order:
#   1. DATABASE_URL   e.g. postgresql://user:password@host:5432/postgres
#   2. DB_HOST + DB_USER + DB_PASSWORD (+ DB_NAME, DB_PORT)  (Supabase pooler values)
#   3. SQLite file db.sqlite3, only when no PostgreSQL settings are given
# If PostgreSQL is set but cannot be reached and USE_SQLITE_FALLBACK=True,
# the app falls back to SQLite instead of crashing.
SQLITE_DATABASE = {
    'ENGINE': 'django.db.backends.sqlite3',
    'NAME': BASE_DIR / 'db.sqlite3',
}


def postgres_from_url(url):
    """Turn a DATABASE_URL into Django's database settings."""
    parts = urlparse(url)
    return {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': unquote(parts.path.lstrip('/')) or 'postgres',
        'USER': unquote(parts.username or ''),
        'PASSWORD': unquote(parts.password or ''),
        'HOST': parts.hostname or '',
        'PORT': str(parts.port or 5432),
        'OPTIONS': {'sslmode': os.getenv('DB_SSLMODE', 'require')},
    }


def postgres_from_parts():
    """Build the database settings from separate DB_* values."""
    return {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DB_NAME', 'postgres'),
        'USER': os.getenv('DB_USER'),
        'PASSWORD': os.getenv('DB_PASSWORD'),
        'HOST': os.getenv('DB_HOST'),
        'PORT': os.getenv('DB_PORT', '5432'),
        'OPTIONS': {'sslmode': os.getenv('DB_SSLMODE', 'require')},
    }


def postgres_is_reachable(db):
    """Try a quick connection so a broken PostgreSQL setup can fall back to SQLite."""
    try:
        import psycopg2
        conn = psycopg2.connect(
            dbname=db['NAME'], user=db['USER'], password=db['PASSWORD'],
            host=db['HOST'], port=db['PORT'], sslmode=db['OPTIONS']['sslmode'],
            connect_timeout=5,
        )
        conn.close()
        return True
    except Exception as error:  # wrong password, no internet, host down, ...
        print(f'PostgreSQL connection failed ({error}). Using SQLite instead.')
        return False


DATABASE_URL = os.getenv('DATABASE_URL', '').strip()

if DATABASE_URL.startswith(('postgres://', 'postgresql://')):
    DATABASE = postgres_from_url(DATABASE_URL)
elif DATABASE_URL.startswith('sqlite'):
    DATABASE = SQLITE_DATABASE
elif os.getenv('DB_HOST'):
    DATABASE = postgres_from_parts()
else:
    print('No PostgreSQL settings found in the env file. Using SQLite (db.sqlite3).')
    DATABASE = SQLITE_DATABASE

# Fallback is on by default while developing (DEBUG=True) and off on the
# deployed site, where the data must stay in the hosted PostgreSQL database.
USE_SQLITE_FALLBACK = os.getenv('USE_SQLITE_FALLBACK', str(DEBUG)) == 'True'

if (
    DATABASE['ENGINE'] == 'django.db.backends.postgresql'
    and USE_SQLITE_FALLBACK
    and not postgres_is_reachable(DATABASE)
):
    DATABASE = SQLITE_DATABASE

DATABASES = {'default': DATABASE}
# `manage.py test` creates a separate test database and deletes it afterwards,
# so tests never touch the real data.

# Run tests in memory without internet access: set TEST_WITH_SQLITE=True.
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
STATIC_ROOT = BASE_DIR / 'staticfiles'    # collectstatic copies everything here
# Vercel has no build step for collectstatic, so WhiteNoise also finds the files
# directly in static/ and the Django admin app.
WHITENOISE_USE_FINDERS = True

STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    # WhiteNoise serves the collected files compressed when DEBUG=False
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage'},
}

# User-uploaded files (profile photos)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
if ON_VERCEL:
    # The project folder is read-only on Vercel; /tmp is the only writable place.
    # Photos saved there are temporary and disappear when the server restarts.
    MEDIA_ROOT = Path('/tmp/media')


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
