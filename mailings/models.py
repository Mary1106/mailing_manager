from django.db import models
from django.utils import timezone

from config import settings


class Recipient(models.Model):
    email = models.EmailField(verbose_name='Электронная почта')
    full_name = models.CharField(max_length=200, verbose_name='ФИО')
    comment = models.TextField(blank=True, null=True, verbose_name='Комментарий')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='Владелец контакта')

    class Meta:
        verbose_name = 'Получатель'
        verbose_name_plural = 'Получатели'
        unique_together = ('email', 'owner')

    def __str__(self):
        return f"{self.full_name} ({self.email})"


class Message(models.Model):
    subject = models.CharField(max_length=255, verbose_name="Тема письма")
    body = models.TextField(verbose_name="Тело письма")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Создатель")

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"

    def __str__(self):
        return self.subject


class Mailing(models.Model):
    # Константы для статуса рассылки
    STATUS_CREATED = "created"
    STATUS_STARTED = "started"
    STATUS_FINISHED = "finished"

    STATUS_CHOICES = [
        (STATUS_CREATED, "Создана"),
        (STATUS_STARTED, "Запущена"),
        (STATUS_FINISHED, "Завершена"),
    ]

    # Константы для типа отправки
    TYPE_ONCE = "once"
    TYPE_PERIODIC = "periodic"

    TYPE_CHOICES = [
        (TYPE_ONCE, "Разово (До первой успешной доставки)"),
        (TYPE_PERIODIC, "Периодично (Регулярное повторение)"),
    ]

    # Константы для периодичных рассылок
    PERIOD_DAILY = "daily"
    PERIOD_WEEKLY = "weekly"
    PERIOD_MONTHLY = "monthly"

    PERIOD_CHOICES = [
        (PERIOD_DAILY, "Раз в день"),
        (PERIOD_WEEKLY, "Раз в неделю"),
        (PERIOD_MONTHLY, "Раз в месяц"),
    ]

    start_time = models.DateTimeField(verbose_name='Начало рассылки')
    end_time = models.DateTimeField(verbose_name='Окончание рассылки')
    status = models.CharField(max_length=9, choices=STATUS_CHOICES, default=STATUS_CREATED, verbose_name="Статус")
    sending_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_PERIODIC,
                                    verbose_name="Тип отправки")
    periodicity = models.CharField(max_length=20, choices=PERIOD_CHOICES, default=PERIOD_DAILY,
                                   verbose_name="Периодичность")
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    is_blocked_by_moderator = models.BooleanField(default=False, verbose_name="Заблокирована модератором")
    message = models.ForeignKey(Message, on_delete=models.CASCADE, verbose_name='Сообщение')
    recipients = models.ManyToManyField(Recipient, verbose_name='Получатели')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name="Создатель")

    def update_status_by_time(self):
        """Обновляет статус рассылки в БД"""
        # Если рассылка забанена модератором — её статус Создана
        if self.is_blocked_by_moderator:
            if self.status != self.STATUS_CREATED:
                self.status = self.STATUS_CREATED
                self.save(update_fields=['status'])
            return self.status

        # Если пользователь сам выключил рассылку
        if not self.is_active:
            if self.status != self.STATUS_CREATED:
                self.status = self.STATUS_CREATED
                self.save(update_fields=['status'])
            return self.status

        now = timezone.now()
        if now < self.start_time:
            new_status = self.STATUS_CREATED
        elif self.start_time <= now <= self.end_time:
            new_status = self.STATUS_STARTED
        else:
            new_status = self.STATUS_FINISHED

        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])
        return self.status


class MailingLog(models.Model):

    STATUS_SUCCESS = 'success'
    STATUS_FAILED = 'failed'

    STATUS_CHOICES = [
        (STATUS_SUCCESS, 'Успешно'),
        (STATUS_FAILED, 'Не успешно'),
    ]

    attempt_time = models.DateTimeField(auto_now_add=True, verbose_name='Дата и время последней попытки')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, verbose_name='Статус попытки')
    server_response = models.TextField(blank=True, null=True, verbose_name='Ответ почтового сервера')
    mailing = models.ForeignKey(Mailing, on_delete=models.CASCADE, related_name='logs', verbose_name='Рассылка')
    recipient = models.ForeignKey(Recipient, on_delete=models.CASCADE, verbose_name='Получатель (Клиент)')

    class Meta:
        verbose_name = 'Лог рассылки'
        verbose_name_plural = 'Логи рассылок'
        ordering = ['-attempt_time']

    def __str__(self):
        return f"Лог #{self.id} для рассылки #{self.mailing.id} ({self.get_status_display()})"
