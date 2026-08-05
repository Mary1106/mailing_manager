from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.core.mail import send_mail
from django.conf import settings


def send_activation_email(user, request) -> None:
    """Сервис для генерации токена и отправки письма активации"""

    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    current_site = request.get_host()
    activation_url = f"http://{current_site}/users/activate/{uid}/{token}/"

    send_mail(
        subject='Подтверждение регистрации',
        message=f'Для активации вашего аккаунта перейдите по ссылке: {activation_url}',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def ban_user_with_reason_service(user, reason):
    user.status = 'banned'
    user.is_active = False
    user.save(update_fields=['status', 'is_active'])

    send_mail(
        subject='Ваш аккаунт заблокирован',
        message=f'Здравствуйте! \n\nВаш аккаунт {user.email} заблокирован модератором.\nПричина блокировки: {reason}. \n\nДля восстановления доступа свяжитесь с поддержкой.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

