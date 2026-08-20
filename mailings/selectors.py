from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Mailing, Recipient, MailingLog


def get_user_dashboard_stats(user):
    """
    Селектор для сбора расширенной статистики.
    Для модераторов возвращает глобальные цифры, для клиентов — только личные.
    """
    if not user.is_authenticated:
        return {
            'total_mailings': 0, 'active_mailings': 0, 'total_recipients': 0,
            'success_logs': 0, 'failed_logs': 0, 'total_messages_sent': 0, 'total_users': 0,
        }

    now = timezone.now()
    User = get_user_model()

    # ПРОВЕРКА РОЛИ
    if user.is_staff or user.is_superuser:
        # Считаем глобально по всей БД
        total_mailings = Mailing.objects.count()
        active_mailings = Mailing.objects.filter(start_time__lte=now, end_time__gte=now).count()
        total_recipients = Recipient.objects.count()

        success_logs = MailingLog.objects.filter(status=MailingLog.STATUS_SUCCESS).count()
        failed_logs = MailingLog.objects.filter(status=MailingLog.STATUS_FAILED).count()
        total_users = User.objects.exclude(pk=user.pk).filter(is_superuser=False).count()
    else:
        # Считаем по текущему пользователю
        total_mailings = Mailing.objects.filter(owner=user).count()
        active_mailings = Mailing.objects.filter(owner=user, start_time__lte=now, end_time__gte=now).count()
        total_recipients = Recipient.objects.filter(owner=user).count()

        success_logs = MailingLog.objects.filter(mailing__owner=user, status=MailingLog.STATUS_SUCCESS).count()
        failed_logs = MailingLog.objects.filter(mailing__owner=user, status=MailingLog.STATUS_FAILED).count()

        total_users = 0

    total_messages_sent = success_logs + failed_logs

    return {
        'total_mailings': total_mailings,
        'active_mailings': active_mailings,
        'total_recipients': total_recipients,
        'success_logs': success_logs,
        'failed_logs': failed_logs,
        'total_messages_sent': total_messages_sent,
        'total_users': total_users,
    }
