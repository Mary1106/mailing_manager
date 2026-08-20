from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


def send_activation_email(user, request) -> None:
    """Сервис для генерации токена и отправки письма активации"""

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    current_site = request.get_host()
    activation_url = f"http://{current_site}/users/activate/{uid}/{token}/"

    subject = 'Подтверждение регистрации'
    message = f'Для активации вашего аккаунта перейдите по ссылке: {activation_url}'
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [user.email]

    send_mail(
        subject=subject,
        message=message,
        from_email=from_email,
        recipient_list=recipient_list,
        fail_silently=False
    )


def ban_user_with_reason_service(user_id, reason, moderator_email):
    """Сервис блокировки пользователя с записью причины и email модератора и отправкой уведомления"""
    User = get_user_model()

    user = User.objects.get(pk=user_id)
    user.is_banned = True  # Бан
    user.is_active = False  # Полный запрет на вход на сайт
    user.ban_reason = reason  # Причина бана
    user.banned_by = moderator_email  # Email модератора
    user.save()

    # Отправка письма
    subject = "Уведомление о блокировке аккаунта"
    message = (
        f"Здравствуйте!\n\n"
        f"Ваш аккаунт ({user.email}) в Сервисе Рассылок был заблокирован модератором {moderator_email}.\n"
        f"Причина блокировки:\n{reason}\n"
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL or "webmaster@localhost",
        recipient_list=[user.email],
        fail_silently=False
    )


def unban_user_service(user_id):
    """Сервис разблокировки пользователя"""
    User = get_user_model()

    user = User.objects.get(pk=user_id)
    user.is_banned = False  # Снятие бана
    user.is_active = True  # Возвращаем доступ к сайту
    user.ban_reason = None  # Стираем причину
    user.banned_by = None  # Стираем модератора
    user.save()

    # Отправка письма об успешной разблокировке
    subject = "Ваш аккаунт успешно разблокирован"
    message = (f"Здравствуйте!\n\nВаш аккаунт ({user.email}) на Сервисе Рассылок был успешно разблокирован "
               f"модератором. Доступ к личному кабинету восстановлен!")
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL or "webmaster@localhost",
        recipient_list=[user.email],
        fail_silently=False
    )
