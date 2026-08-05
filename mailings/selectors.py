# mailings/selectors.py
from django.utils import timezone
from .models import Mailing, Recipient

def get_user_dashboard_stats(user) -> dict:
    """
    Селектор для сбора статистики личного кабинета конкретного пользователя.
    Возвращает словарь с количеством рассылок и клиентов.
    """
    # Если пользователь не авторизован (гость), возвращаем нулевую статистику
    if not user.is_authenticated:
        return {
            'total_mailings': 0,
            'active_mailings': 0,
            'total_recipients': 0,
        }

    now = timezone.now()

    # 1. Считаем общее количество рассылок этого пользователя
    total_mailings = Mailing.objects.filter(owner=user).count()

    # 2. Считаем активные рассылки (время начала уже прошло, а время конца еще нет)
    active_mailings = Mailing.objects.filter(
        owner=user,
        start_time__lte=now,
        end_time__gte=now
    ).count()

    # 3. Считаем размер клиентской базы этого пользователя
    total_recipients = Recipient.objects.filter(owner=user).count()

    return {
        'total_mailings': total_mailings,
        'active_mailings': active_mailings,
        'total_recipients': total_recipients,
    }
