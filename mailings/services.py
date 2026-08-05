from datetime import timedelta

from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import MailingLog, Mailing


def send_mailing_service(mailing_id) -> None:
    """
    Сервисная функция для отправки конкретной рассылки.
    Принимает ID рассылки, отправляет письма всем получателям и пишет логи.
    """
    mailing = Mailing.objects.get(pk=mailing_id)
    current_status = mailing.update_status_by_time()

    # 1. Базовые предохранители
    if (
            not mailing.is_active
            or mailing.is_blocked_by_moderator
            or current_status != Mailing.STATUS_STARTED
    ):
        return

    now = timezone.now()

    # 2. Пробегаемся по получателям
    for recipient in mailing.recipients.all():

        # ================= ЛОГИКА А: РАЗОВАЯ ОТПРАВКА =================
        if mailing.sending_type == Mailing.TYPE_ONCE:
            # Ищем ХОТЯ БЫ ОДИН успешный лог за ВСЁ время
            already_delivered = MailingLog.objects.filter(
                mailing=mailing, recipient=recipient, status=MailingLog.STATUS_SUCCESS
            ).exists()

            if already_delivered:
                continue  # Больше не спамим этого клиента

        # ================= ЛОГИКА Б: ПЕРИОДИЧЕСКАЯ ОТПРАВКА =================
        elif mailing.sending_type == Mailing.TYPE_PERIODIC:
            # Высчитываем скользящее окно защиты на основе периодичности
            if mailing.periodicity == "daily":
                time_threshold = now - timedelta(days=1)
            elif mailing.periodicity == "weekly":
                time_threshold = now - timedelta(days=7)
            elif mailing.periodicity == "monthly":
                time_threshold = now - timedelta(days=30)
            else:
                continue

            # Ищем успешный лог строго внутри текущего временного окна
            already_sent_in_period = MailingLog.objects.filter(
                mailing=mailing,
                recipient=recipient,
                status=MailingLog.STATUS_SUCCESS,
                attempt_time__gte=time_threshold,
            ).exists()

            if already_sent_in_period:
                continue  # В текущем дне/неделе/месяце клиент уже получил письмо

        # 3. НЕПОСРЕДСТВЕННАЯ ОТПРАВКА (если проверки выше пропущены)
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )

            MailingLog.objects.create(
                mailing=mailing,
                recipient=recipient,
                status=MailingLog.STATUS_SUCCESS,
                server_response="250 OK: Delivered successfully",
            )

        except Exception as e:
            MailingLog.objects.create(
                mailing=mailing,
                recipient=recipient,
                status=MailingLog.STATUS_FAILED,
                server_response=str(e),
            )


def stop_mailing_by_moderator_service(mailing_id, reason):
    """Сервис для принудительной остановки рассылки модератором с уведомлением владельца"""
    mailing = Mailing.objects.get(pk=mailing_id)

    # 1. Выключаем рубильник активности и переводим в Черновик
    mailing.is_active = False
    mailing.is_blocked_by_moderator = True
    mailing.status = Mailing.STATUS_CREATED
    mailing.save(update_fields=['is_active', 'is_blocked_by_moderator', 'status'])

    # 2. Отправляем письмо автору рассылки
    send_mail(
        subject=f'Ваша рассылка #{mailing.id} приостановлена',
        message=(
            f'Здравствуйте!\n\n'
            f'Ваша кампания рассылки #{mailing.id} была принудительно остановлена модератором.\n'
            f'Причина остановки: {reason}\n\n'
            f'Пожалуйста, исправьте нарушения или свяжитесь с администрацией сайта для разъяснения деталей.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[mailing.owner.email],
        fail_silently=False,
    )
