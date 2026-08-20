from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # Поля, которые будут видны в общей таблице пользователей
    list_display = ('email', 'is_staff', 'is_active', 'is_banned', 'date_joined')

    list_display_links = ('email',)
    list_filter = ('is_staff', 'is_active', 'is_banned')
    search_fields = ('email',)
    ordering = ('-date_joined',)

    # Настройка полей внутри профиля пользователя в админке
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Персональная информация', {'fields': ('first_name', 'last_name', 'avatar', 'country', 'city', 'comment')}),
        ('Статусы и Права', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_banned')}),
        ('Модерация', {'fields': ('ban_reason', 'banned_by')}),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )
