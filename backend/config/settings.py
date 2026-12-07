"""
Django settings for insta_analytics project.
"""
from pathlib import Path
from decouple import config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Security
SECRET_KEY = config('SECRET_KEY', default='django-insecure-change-in-production')
DEBUG = config('DEBUG', default=True, cast=bool)
if not DEBUG and SECRET_KEY.startswith('django-insecure'):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('Set a real SECRET_KEY in the environment when DEBUG is off.')
ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "194.60.231.96",
    "192.168.1.69",
    "be.1nsta.ir",
]

# Application definition
INSTALLED_APPS = [
    'unfold',    
    'unfold.contrib.filters',
    'unfold.contrib.forms',
    'unfold.contrib.import_export',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'stories.apps.StoriesConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]



ROOT_URLCONF = 'config.urls'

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

WSGI_APPLICATION = 'config.wsgi.application'

# Database
# Credentials come from the environment (.env), never from source control.
# DB_ENGINE=sqlite gives a local SQLite database for development and tests.
DB_ENGINE = config('DB_ENGINE', default='mysql')

if DB_ENGINE == 'sqlite':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.mysql',
            'NAME': config('DB_NAME'),
            'USER': config('DB_USER'),
            'PASSWORD': config('DB_PASSWORD'),
            'HOST': config('DB_HOST'),
            'PORT': config('DB_PORT', default='3306'),
            # Reuse connections to the remote database instead of opening a
            # new TCP/TLS connection on every request.
            'CONN_MAX_AGE': config('DB_CONN_MAX_AGE', default=60, cast=int),
            'CONN_HEALTH_CHECKS': True,
            'OPTIONS': {
                'charset': 'utf8mb4',
                'init_command': (
                    "SET sql_mode='STRICT_TRANS_TABLES';"
                    "SET default_storage_engine=INNODB;"
                ),
            },
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'fa-ir'

TIME_ZONE = "Asia/Tehran"


USE_I18N = True
USE_L10N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'static'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Hardening that only makes sense behind HTTPS in production.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True

# Uploads larger than this are streamed to disk instead of kept in memory.
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'loggers': {
        'stories': {'handlers': ['console'], 'level': config('LOG_LEVEL', default='INFO')},
    },
}


# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',
    ],

    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 100,

    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],

    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
        'rest_framework.parsers.MultiPartParser',
        'rest_framework.parsers.FormParser',
    ],

    # Public write endpoints (story views / interactions) are rate limited so
    # a single client cannot flood the analytics tables.
    'DEFAULT_THROTTLE_RATES': {
        'story_events': config('STORY_EVENTS_THROTTLE', default='120/min'),
    },
}


# CORS settings
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://194.60.231.96:5173",
    "http://194.60.231.96:8000",
    "http://192.168.1.69:5173",
    "http://192.168.1.69:8000",
    "https://be.1nsta.ir",
    "https://1nsta.ir",
    "http://be.1nsta.ir",
    "http://1nsta.ir",
]

CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ['Content-Type']




# Media processing settings
MAX_VIDEO_DURATION_SECONDS = config('MAX_VIDEO_DURATION_SECONDS', default=60, cast=int)
STORY_EXPIRATION_HOURS = config('STORY_EXPIRATION_HOURS', default=24, cast=int)
IMAGE_MAX_WIDTH = 1080
IMAGE_JPEG_QUALITY = 70
VIDEO_MAX_RESOLUTION = (1280, 720)  # 720p

CSRF_TRUSTED_ORIGINS = [
    "https://be.1nsta.ir",
    "http://1nsta.ir",
    "https://1nsta.ir",

    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",

    "http://192.168.1.69:5173",
    "http://192.168.1.69:8000",

    "http://194.60.231.96:5173",
    "http://194.60.231.96:8000",
]


STATICFILES_DIRS = [
    BASE_DIR / "stati",
]

UNFOLD = {
    "SITE_TITLE": "پنل اینستا کِلون",
    "SITE_HEADER": "مدیریت اینستا کِلون",
    "SITE_SYMBOL": "insights",
    "SHOW_HISTORY": True,
    "RTL": True,
    "STYLES": [
        "/static/css/unfold-custom.css",
    ],
    "COLORS": {
        "primary": {
            "50": "253 242 248",
            "100": "252 231 243",
            "200": "251 207 232",
            "300": "249 168 212",
            "400": "244 114 182",
            "500": "236 72 153",
            "600": "219 39 119",
            "700": "190 24 93",
            "800": "157 23 77",
            "900": "131 24 67",
        },
    },
    "SIDEBAR": {
        "show_search": True,
        "navigation": [
            {
                "title": "مدیریت پیج‌ها",
                "items": [
                    {
                        "title": "پروفایل‌ها",
                        "icon": "person",
                        "link": "/admin/stories/profile/",
                    },
                    {
                        "title": "هایلایت‌ها",
                        "icon": "collections_bookmark",
                        "link": "/admin/stories/highlight/",
                    },
                ],
            },
            {
                "title": "مدیریت استوری",
                "items": [
                    {
                        "title": "استوری‌ها",
                        "icon": "auto_stories",
                        "link": "/admin/stories/story/",
                    },
                    {
                        "title": "افزودن گروهی استوری",
                        "icon": "library_add",
                        "link": "/admin/stories/story/bulk-add/",
                    },
                    {
                        "title": "اهداف منشن",
                        "icon": "alternate_email",
                        "link": "/admin/stories/storymentiontarget/",
                    },
                ],
            },
        ],
    },
}
