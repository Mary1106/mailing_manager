from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import UserPassesTestMixin, LoginRequiredMixin
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView, PasswordResetDoneView, \
    PasswordResetConfirmView, PasswordResetCompleteView
from django.core.cache import cache
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views import View
from django.views.generic import TemplateView, ListView, DetailView
from django.views.generic.edit import CreateView, FormView, UpdateView

from mailings.selectors import get_user_dashboard_stats
from .forms import CustomUserCreationForm, CustomAuthenticationForm, BanUserForm, UserProfileForm
from .models import CustomUser
from .services import send_activation_email, ban_user_with_reason_service, unban_user_service

User = get_user_model()


class RegisterView(CreateView):
    """Контроллер для регистрации нового пользователя с отправкой ссылки-подтверждения на email"""
    form_class = CustomUserCreationForm
    template_name = 'users/register.html'
    success_url = reverse_lazy('users:login')

    def form_valid(self, form):
        email = form.cleaned_data.get('email')
        existing_user = User.objects.filter(email=email).first()

        if existing_user:
            if existing_user.is_banned:
                form.add_error('email', 'Аккаунт заблокирован!')
                return self.form_invalid(form)
            elif not existing_user.is_active:
                existing_user.delete()
        response = super().form_valid(form)

        # Вызываем сервисную функцию
        send_activation_email(user=self.object, request=self.request)

        return response


class ActivateUserView(View):
    """Контроллер для активации аккаунта пользователя"""
    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = CustomUser.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None

        # Проверяем токен
        if user is not None and default_token_generator.check_token(user, token):
            # Активируем пользователя
            user.is_active = True
            user.last_login = timezone.now()
            user.save()

            messages.success(request, "Ваш аккаунт успешно активирован! Теперь вы можете войти.")
            return redirect('users:login')
        else:
            # Токен не прошел проверку: не активируем пользователя
            return render(request, 'users/activation_failed.html')


class HomeView(TemplateView):
    """Контроллер главной страницы"""
    template_name = 'users/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Авторизован ли пользователь:
        if self.request.user.is_authenticated:
            # Проверяем кэш
            cache_key = f"user_stats_{self.request.user.id}"

            # Готовая статистика из Redis (если есть)
            stats = cache.get(cache_key)

            # Если в кэше пусто
            if stats is None:
                # запрос к БД через селектор:
                stats = get_user_dashboard_stats(self.request.user)
                # сохранение результата в кэш (Redis) на 10 минут:
                cache.set(cache_key, stats, timeout=600)

            context.update(stats)
        return context


class UserLoginView(LoginView):
    """Контроллер входа пользователя в аккаунт"""
    form_class = CustomAuthenticationForm
    template_name = 'users/login.html'


class UserLogoutView(LogoutView):
    """Контроллер выхода пользователя из аккаунта"""
    next_page = reverse_lazy('users:home')


class UserPasswordResetView(PasswordResetView):
    """Контроллер для формы восстановления/смены пароля"""
    template_name = 'users/password_reset_form.html'
    email_template_name = 'users/password_reset_email.html'
    success_url = reverse_lazy('users:password_reset_done')


class UserPasswordResetDoneView(PasswordResetDoneView):
    """Контроллер сброса текущего пароля"""
    template_name = 'users/password_reset_done.html'


class UserPasswordResetConfirmView(PasswordResetConfirmView):
    """Контроллер для подтверждения сброса пароля"""
    template_name = 'users/password_reset_confirm.html'
    success_url = reverse_lazy('users:password_reset_complete')


class UserPasswordResetCompleteView(PasswordResetCompleteView):
    """Контроллер для сохранения нового пароля"""
    template_name = 'users/password_reset_complete.html'


class BanUserView(UserPassesTestMixin, FormView):
    """Контроллер для блокировки пользователя модератором/суперпользователем"""
    template_name = 'users/ban_form.html'
    form_class = BanUserForm
    success_url = reverse_lazy('users:user_list')

    # ТОЛЬКО для модераторов и суперпользователей
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def form_valid(self, form):
        # Получаем ID пользователя
        user_id = self.kwargs['pk']
        reason = form.cleaned_data.get('reason') or "Причина не указана"

        # Вызываем сервисную функцию
        ban_user_with_reason_service(user_id=user_id, reason=reason, moderator_email=self.request.user.email)
        return super().form_valid(form)


class UserUnbanView(LoginRequiredMixin, UserPassesTestMixin, View):
    """Контроллер для снятия блокировки с пользователя"""

    # ТОЛЬКО для модераторов и суперпользователей
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def post(self, request, *args, **kwargs):
        # Получаем ID пользователя
        user_id = self.kwargs['pk']
        # Вызываем сервисную функцию
        unban_user_service(user_id)
        return redirect('users:user_list')


class UserListView(LoginRequiredMixin, UserPassesTestMixin, ListView):
    """Контроллер для отображения списка пользователей"""
    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'site_users'

    # ТОЛЬКО для модераторов и суперпользователей
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

    def get_queryset(self):
        # Базовый список: все пользователи, кроме текущего модератора и суперпользователей
        queryset = get_user_model().objects.exclude(pk=self.request.user.pk).filter(is_superuser=False)

        show_filter = self.request.GET.get('show')
        if show_filter == 'banned':
            return queryset.filter(is_banned=True)

        return queryset  # По умолчанию возвращаем всех

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Передаем текущий активный фильтр в HTML, чтобы подсвечивать кнопки
        context['current_filter'] = self.request.GET.get('show', 'all')
        return context


class UserProfileDetailView(LoginRequiredMixin, DetailView):
    """Страница просмотра профиля"""
    model = get_user_model()
    template_name = 'users/user_profile.html'
    context_object_name = 'profile_user'


class UserProfileUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Страница редактирования профиля (Защита встроена напрямую)"""
    model = get_user_model()
    form_class = UserProfileForm
    template_name = 'users/user_profile_form.html'

    def test_func(self):
        return self.request.user.pk == self.kwargs['pk']

    def get_success_url(self):
        return reverse_lazy('users:profile_detail', kwargs={'pk': self.object.pk})
