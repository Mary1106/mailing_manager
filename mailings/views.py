from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import DetailView, CreateView, UpdateView, ListView, DeleteView, FormView
from django.core.cache import cache

from users.forms import BanUserForm
from .forms import MailingForm
from .models import Mailing, Recipient, Message, MailingLog
from .services import send_mailing_service, stop_mailing_by_moderator_service


class RecipientListView(LoginRequiredMixin, ListView):
    """Просмотр списка получателей рассылок"""
    model = Recipient
    template_name = "mailings/recipient_list.html"
    context_object_name = "recipients"

    def get_queryset(self):
        # Модератор и админ видят всех получателей
        if self.request.user.is_staff or self.request.user.is_superuser:
            return Recipient.objects.all()
        # Пользователи видят только своих получателей
        return Recipient.objects.filter(owner=self.request.user)


class RecipientCreateView(LoginRequiredMixin, CreateView):
    """Создание нового получателя рассылок"""
    model = Recipient
    template_name = "mailings/recipient_form.html"
    fields = ("email", "full_name", "comment")
    success_url = reverse_lazy("mailings:recipient_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        # Сброс кэша, т.к. статистика для Главной изменилось
        cache_key = f"user_stats_{self.request.user.id}"
        cache.delete(cache_key)

        return super().form_valid(form)


class RecipientUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование получателя рассылок"""
    model = Recipient
    template_name = "mailings/recipient_form.html"
    fields = ("email", "full_name", "comment")
    success_url = reverse_lazy("mailings:recipient_list")

    def get_queryset(self):
        return Recipient.objects.filter(owner=self.request.user)


class RecipientDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление получателя рассылок"""
    model = Recipient
    template_name = "mailings/recipient_confirm_delete.html"
    success_url = reverse_lazy("mailings:recipient_list")

    def get_queryset(self):
        return Recipient.objects.filter(owner=self.request.user)

    def form_valid(self, form):
        # Сброс кэша, т.к. статистика для Главной изменилось
        cache_key = f"user_stats_{self.request.user.id}"
        cache.delete(cache_key)

        return super().form_valid(form)


class MessageListView(LoginRequiredMixin, ListView):
    """Просмотр списка всех сообщений"""
    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    """Создание сообщения"""
    model = Message
    template_name = "mailings/message_form.html"
    fields = ("subject", "body")
    success_url = reverse_lazy("mailings:message_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование сообщения"""
    model = Message
    template_name = "mailings/message_form.html"
    fields = ("subject", "body")
    success_url = reverse_lazy("mailings:message_list")

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)


class MessageDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление сообщения"""
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")

    def get_queryset(self):
        return Message.objects.filter(owner=self.request.user)


class MailingDetailView(DetailView):
    """Просмотр рассылки"""
    model = Mailing
    template_name = "mailings/mailing_detail.html"
    context_object_name = "mailing"

    def get_queryset(self):
        if self.request.user.is_staff or self.request.user.is_superuser:
            return Mailing.objects.all()  # Модераторы и админы имеют доступ ко всей таблице

        return Mailing.objects.filter(owner=self.request.user)

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status_by_time()
        return obj


class MailingListView(LoginRequiredMixin, ListView):
    """Просмотра списка рассылок"""
    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        # Если это модератор или суперюзер — отдаем все рассылки из БД
        if self.request.user.is_staff or self.request.user.is_superuser:
            queryset = Mailing.objects.all()
        else:
            # Обычный пользователь видит только свои
            queryset = Mailing.objects.filter(owner=self.request.user)

        # Обновляем статусы перед показом
        for mailing in queryset:
            mailing.update_status_by_time()
        return queryset


class MailingCreateView(LoginRequiredMixin, CreateView):
    """Создание рассылки"""
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy('mailings:mailing_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        # Сброс кэша, т.к. статистика для Главной изменилось
        cache_key = f"user_stats_{self.request.user.id}"
        cache.delete(cache_key)

        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование рассылки"""
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy('mailings:mailing_list')

    def get_queryset(self):
        return Mailing.objects.filter(owner=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


class MailingDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление рассылки"""
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def get_queryset(self):
        return Mailing.objects.filter(owner=self.request.user)

    def form_valid(self, form):
        # Сброс кэша, т.к. статистика для Главной изменилось
        cache_key = f"user_stats_{self.request.user.id}"
        cache.delete(cache_key)

        return super().form_valid(form)


class ToggleMailingActiveView(LoginRequiredMixin, View):
    """Переключатель для "ручного" запуска/остановки рассылки владельцем или модератором"""
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk, owner=request.user)

        if mailing.is_blocked_by_moderator:
            messages.error(
                request,
                f'Рассылка #{mailing.id} заблокирована модератором! Вы не можете возобновить ее самостоятельно.'
            )

        # время окончания рассылки УЖЕ ПРОШЛО
        if not mailing.is_active and mailing.end_time < timezone.now():
            messages.error(
                request,
                f"Невозможно запустить рассылку #{mailing.id}. Время её проведения уже истекло!",
            )
            return redirect(
                request.META.get("HTTP_REFERER", "mailings:mailing_list")
            )

        mailing.is_active = not mailing.is_active
        mailing.save(update_fields=["is_active"])

        if mailing.is_active:
            send_mailing_service(mailing_id=mailing.pk)
            # Можно добавить зеленое уведомление об успешном старте
            messages.success(request, f"Рассылка #{mailing.id} успешно запущена.")
        else:
            messages.info(request, f"Рассылка #{mailing.id} остановлена.")

        return redirect(
            request.META.get("HTTP_REFERER", "mailings:mailing_list")
        )


class ModeratorStopMailingView(UserPassesTestMixin, FormView):
    """Остановка (бан) рассылки модератором"""
    template_name = 'mailings/stop_mailing_form.html'
    form_class = BanUserForm
    success_url = reverse_lazy('mailings:mailing_list')

    def test_func(self):
        # Проверка прав: только модераторы и админы
        return self.request.user.is_staff or self.request.user.is_superuser

    def form_valid(self, form):
        mailing_id = self.kwargs['pk']
        reason = form.cleaned_data.get('reason')

        # Вызываем сервис остановки
        stop_mailing_by_moderator_service(mailing_id=mailing_id, reason=reason)
        return super().form_valid(form)


class MailingLogListView(LoginRequiredMixin, ListView):
    """Статистика по рассылкам с группировкой в блоки по ID"""
    model = MailingLog
    template_name = "mailings/mailinglog_list.html"
    context_object_name = "logs"

    def get_queryset(self):
        """Возвращает логи, отсортированные для правильной группировки"""
        if self.request.user.is_staff or self.request.user.is_superuser:
            base_queryset = MailingLog.objects.all()
        else:
            base_queryset = MailingLog.objects.filter(mailing__owner=self.request.user)

        # Сортируем по ID рассылки, чтобы regroup не дублировал блоки
        return base_queryset.order_by('-mailing__id', '-attempt_time')
