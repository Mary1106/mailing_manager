from celery import shared_task

from .models import Mailing
from .services import send_mailing_service


@shared_task
def check_and_run_mailings_task():
    """Фоновая периодическая задача: находит запущенные рассылки и передает их в сервис отправки."""

    active_mailings = Mailing.objects.filter(is_active=True)

    for mailing in active_mailings:
        # Отправляем ID рассылки в наш интеллектуальный конвейер
        send_mailing_service(mailing_id=mailing.pk)
