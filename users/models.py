from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


class CustomUserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Поле Email должно быть заполнено!')
        email = self.normalize_email(email)

        extra_fields.setdefault('is_active', False)
        extra_fields.setdefault('is_banned', False)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_banned', False)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')
        if extra_fields.get('is_active') is not True:
            raise ValueError('Суперпользователь должен иметь is_active=True.')

        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):

    username = models.CharField(max_length=150, unique=False, blank=True, null=True)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=False,
                                    verbose_name="Доступ разрешен",
                                    help_text="Флаг автоматически снимается, если пользователь не подтвердил почту "
                                              "или был забанен модератором.")
    is_banned = models.BooleanField(default=False, verbose_name="Заблокирован модератором")
    ban_reason = models.TextField(blank=True, null=True, verbose_name="Причина блокировки")
    banned_by = models.EmailField(blank=True, null=True, verbose_name="Кто заблокировал")
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name="Аватар")
    country = models.CharField(max_length=150, blank=True, null=True, verbose_name="Страна")
    city = models.CharField(max_length=150, blank=True, null=True, verbose_name="Город")
    comment = models.TextField(blank=True, null=True, verbose_name="Комментарий")

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    objects = CustomUserManager()
