import os
from celery import Celery

# дефолтные настройки Django для Celery
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('mailing_project')

# настройки, связанные с Celery, из settings.py
app.config_from_object('django.conf:settings', namespace='CELERY')

# ищем файлы tasks.py во всех зарегистрированных INSTALLED_APPS
app.autodiscover_tasks()
