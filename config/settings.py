"""Базовые настройки проекта веб-сервиса резервирования билетов."""

from pathlib import Path


# Базовый путь проекта используется для построения относительных путей.
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-s_+vb=ku$#1bapcof=%3-$3z)z%uafji91ef3rsb)+f64==)d5'

DEBUG = True

# Допустимые хосты для локальной разработки и тестового клиента Django.
ALLOWED_HOSTS = ['localhost', '127.0.0.1', 'testserver']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Инструменты для REST API и автоматической OpenAPI-документации.
    'rest_framework',
    'drf_spectacular',
    # Приложение предметной области резервирования билетов.
    'reservations',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Просроченные брони снимаются при обычных запросах к API и админке.
    'reservations.middleware.ExpiredReservationCleanupMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'config.wsgi.application'

# Настройки основной базы данных проекта.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Стандартные валидаторы паролей встроенной аутентификации Django.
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

LANGUAGE_CODE = 'ru-ru'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True

# Путь раздачи статических файлов в режиме разработки.
STATIC_URL = 'static/'

# Базовые настройки Django REST Framework для генерации схемы API.
REST_FRAMEWORK = {
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# Метаданные OpenAPI-документации, отображаемые в Swagger UI.
SPECTACULAR_SETTINGS = {
    'TITLE': 'Ticket Reservation API',
    'DESCRIPTION': 'API веб-сервиса резервирования билетов.',
    'VERSION': '1.0.0',
}

# Тип первичного ключа по умолчанию для новых моделей.
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
