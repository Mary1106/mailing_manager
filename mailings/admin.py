from django.contrib import admin
from .models import Recipient, Message, Mailing, MailingLog


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'owner')
    search_fields = ('full_name', 'email')
    list_filter = ('owner',)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('subject', 'owner')
    search_fields = ('subject', 'body')
    list_filter = ('owner',)


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    list_display = ('id', 'start_time', 'end_time', 'status', 'is_active', 'message', 'owner')
    list_filter = ('status', 'is_active', 'owner')
    search_fields = ('id', 'message__subject')

    # Горизонтальное окошко со стрелочками
    filter_horizontal = ('recipients',)


@admin.register(MailingLog)
class MailingLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'attempt_time', 'status', 'mailing', 'recipient')
    list_filter = ('status', 'attempt_time')
    # Запрет редактировать логи вручную из админки
    readonly_fields = ('attempt_time', 'status', 'server_response', 'mailing', 'recipient')
