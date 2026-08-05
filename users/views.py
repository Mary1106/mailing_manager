from django.core.cache import cache
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView, PasswordResetDoneView, \
    PasswordResetConfirmView, PasswordResetCompleteView
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views import View
from django.views.generic import TemplateView
from django.views.generic.edit import CreateView, FormView

from mailings.selectors import get_user_dashboard_stats
from .forms import CustomUserCreationForm, CustomAuthenticationForm, BanUserForm
from .models import CustomUser
from .services import send_activation_email, ban_user_with_reason_service

User = get_user_model()


class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        email = form.cleaned_data.get('email')
        existing_user = User.objects.filter(email=email).first()

        if existing_user:
            if existing_user.status == 'banned':
                form.add_error('email', 'Аккаунт заблокирован!')
                return self.form_invalid(form)
            elif existing_user.status == 'unverified':
                existing_user.delete()
        response = super().form_valid(form)

        send_activation_email(user=self.object, request=self.request)

        return response


class ActivateUserView(View):
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = CustomUser.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        # 2. Проверяем токен: валиден ли он и не истекло ли время
        if user is not None and default_token_generator.check_token(user, token):
            # Если всё отлично — активируем пользователя!
            user.is_active = True
            user.status = 'active'
            user.last_login = timezone.now()
            user.save()

            messages.success(request, "Ваш аккаунт успешно активирован! Теперь вы можете войти.")
            return redirect('users:login')
        else:
            return render(request, 'users/activation_failed.html')


class HomeView(TemplateView):
    template_name = 'users/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Авторизован ли пользователь:
        if self.request.user.is_authenticated:
            # 1. Проверяем кэш:
            cache_key = f"user_stats_{self.request.user.id}"

            # 2. Готовая статистика из Redis (если есть):
            stats = cache.get(cache_key)

            # 3. Если в кэше пусто:
            if stats is None:
                # запрос к БД через селектор:
                stats = get_user_dashboard_stats(self.request.user)
                # сохранение результата в кэш (Redis) на 600 секунд:
                cache.set(cache_key, stats, timeout=600)

            context.update(stats)
        return context


class UserLoginView(LoginView):
    form_class = CustomAuthenticationForm
    template_name = 'users/login.html'


class UserLogoutView(LogoutView):
    next_page = reverse_lazy('users:home')


class UserPasswordResetView(PasswordResetView):
    template_name = 'users/password_reset_form.html'
    email_template_name = 'users/password_reset_email.html'
    success_url = reverse_lazy('users:password_reset_done')


class UserPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'users/password_reset_done.html'


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')


class UserPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'users/password_reset_complete.html'


class BanUserView(UserPassesTestMixin, FormView):
    template_name = 'users/ban_form.html'
    form_class = BanUserForm
    success_url = reverse_lazy('users:home')  # или список пользователей

    # Проверка: пускать сюда ТОЛЬКО модераторов и суперюзеров
    def test_func(self):
        return self.request.user.status == 'moderator' or self.request.user.is_superuser

    def form_valid(self, form):
        # Достаем ID пользователя, которого хотим забанить, из URL
        user_to_ban = get_object_or_404(get_user_model(), pk=self.kwargs['pk'])
        reason = form.cleaned_data.get('reason')

        # Вызываем наш сервис
        ban_user_with_reason_service(user=user_to_ban, reason=reason)
        return super().form_valid(form)
