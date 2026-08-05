from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # Поля, которые будут видны в общей таблице пользователей
    list_display = ('email', 'status', 'is_active', 'is_staff', 'date_joined')

    list_display_links = ('email',)
    list_filter = ('status', 'is_active', 'is_staff')
    search_fields = ('email',)
    ordering = ('-date_joined',)

    # Настройка полей внутри профиля
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Персональная информация', {'fields': ('first_name', 'last_name')}),
        ('Статусы и Права', {'fields': ('status', 'is_active', 'is_staff', 'is_superuser')}),
        ('Важные даты', {'fields': ('last_login', 'date_joined')}),
    )
