from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid
from django.utils import timezone
from datetime import timedelta


class CustomUserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Поле Email должно быть заполнено!')
        email = self.normalize_email(email)

        extra_fields.setdefault('is_active', False)
        extra_fields.setdefault('status', 'unverified')

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('status', 'active')

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Суперпользователь должен иметь is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Суперпользователь должен иметь is_superuser=True.')
        if extra_fields.get('is_active') is not True:
            raise ValueError('Суперпользователь должен иметь is_active=True.')

        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    STATUS_CHOICES = [
        ('unverified', 'Ожидает подтверждения почты'),
        ('active', 'Активен'),
        ('banned', 'Заблокирован модератором'),
        ('moderator', 'Модератор рассылок'),
    ]

    username = models.CharField(max_length=150, unique=False, blank=True, null=True)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='unverified')

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []
    objects = CustomUserManager()


