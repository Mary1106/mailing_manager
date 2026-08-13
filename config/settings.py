from pathlib import Path
import os
from dotenv import load_dotenv
from django.core.mail.backends.filebased import EmailBackend as FileBasedEmailBackend
import datetime
from celery.schedules import crontab

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY')

DEBUG = True if os.getenv('DEBUG') == 'True' else False

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'crispy_forms',
    'crispy_bootstrap5',
    'users',
    'mailings',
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

ROOT_URLCONF = 'config.urls'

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

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.getenv('DATABASE_NAME'),
        'USER': os.getenv('DATABASE_USER'),
        'PASSWORD': os.getenv('DATABASE_PASSWORD'),
        'HOST': os.getenv('DATABASE_HOST'),
        'PORT': os.getenv('DATABASE_PORT'),
    }
}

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

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'

STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static'),]

STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTHENTICATION_BACKENDS = ['django.contrib.auth.backends.ModelBackend',]

AUTH_USER_MODEL = 'users.CustomUser'

DEFAULT_CHARSET = 'utf-8'


if DEBUG:
    # принудительная запись рассылок и уведомлений в файлы в кодировке в UTF-8
    class UTF8FileEmailBackend(FileBasedEmailBackend):
        def write_message(self, message):
            """
            Игнорирует внутренние почтовые шифры Django.
            """

            subject = message.subject
            body = message.body
            to_email = ", ".join(message.to)

            # Формируем красивую, человеческую структуру лога письма
            log_entry = (
                f"=================================================================\n"
                f"📅 ДАТА ОТПРАВКИ: {datetime.datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
                f"👤 КОМУ: {to_email}\n"
                f"📝 ТЕМА ПИСЬМА: {subject}\n"
                f"-----------------------------------------------------------------\n"
                f"{body}\n"
                f"=================================================================\n\n"
            )

            # Открываем файл и принудительно пишем в UTF-8
            with open(self._get_filename(), 'a', encoding='utf-8') as f:
                f.write(log_entry)

    EMAIL_BACKEND = 'config.settings.UTF8FileEmailBackend'
    EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'
else:
    # Письма на реальные адреса
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = os.getenv('EMAIL_HOST')
    EMAIL_PORT = os.getenv('EMAIL_PORT')
    EMAIL_USE_TLS = True if os.getenv('EMAIL_USE_TLS') == 'True' else False
    EMAIL_USE_SSL = True if os.getenv('EMAIL_USE_SSL') == 'True' else False
    EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
    EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
    DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL')

EMAIL_CHARSET = 'utf-8'

LOGIN_REDIRECT_URL = 'home'
LOGIN_URL = 'users:login'

REST_FRAMEWORK = {
    'DEFAULT_PERMISSION_LASSES': [
        'rest_framework.permissions.DjangoModelPermissionOrAnonReadOnly'
    ]
}

PASSWORD_RESET_TIMEOUT = 86400

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"


CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'

CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True

CELERY_BEAT_SCHEDULE = {
    'run-mailings-every-minute': {
        'task': 'mailings.tasks.check_and_run_mailings_task',
        'schedule': 60.0,
    },
}

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/1',
    }
}
