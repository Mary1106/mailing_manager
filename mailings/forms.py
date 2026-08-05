from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Row, Column, Fieldset, HTML
from django.utils import timezone  # Важно: используем время Django

from .models import Mailing, Message, Recipient


class MailingForm(forms.ModelForm):

    class Meta:
        model = Mailing
        fields = ("start_time", "end_time", "sending_type", "periodicity", "message", "recipients")

        widgets = {
            # Добавляем виджеты календаря для полей времени
            "start_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"}
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local", "class": "form-control"}
            ),
            "recipients": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        # 1. Извлекаем пользователя из переданных аргументов (kwargs)
        user = kwargs.pop('user', None)

        # 2. Вызываем стандартный родительский метод __init__
        super().__init__(*args, **kwargs)

        # 3. Если пользователь передан — фильтруем выпадающие списки
        if user:
            # Показываем только те сообщения, которые создал этот пользователь
            self.fields['message'].queryset = Message.objects.filter(owner=user)

            # Показываем только тех получателей, которых создал этот пользователь
            self.fields['recipients'].queryset = Recipient.objects.filter(owner=user)

        self.helper = FormHelper()
        self.helper.form_method = 'post'

        # Добавляем человеческие подсказки прямо под полями
        self.fields['sending_type'].help_text = (
            "<strong>Разово:</strong> письмо уйдет клиенту 1 раз. "
            "<strong>Периодично:</strong> будет приходить повторно (например, каждое утро)."
        )
        self.fields['periodicity'].help_text = (
            "Для разовых рассылок это частота, с которой робот будет пытаться "
            "достучаться до клиентов в случае технических ошибок сервера."
        )

        # Выстраиваем поля в красивую двухколоночную сетку Bootstrap
        self.helper.layout = Layout(
            Fieldset(
                '📅 Сроки проведения кампании',
                Row(
                    Column('start_time', css_class='form-group col-md-6 mb-3'),
                    Column('end_time', css_class='form-group col-md-6 mb-3'),
                ),
            ),
            Fieldset(
                '⚙️ Алгоритм отправки',
                Row(
                    Column('sending_type', css_class='form-group col-md-6 mb-3'),
                    Column('periodicity', css_class='form-group col-md-6 mb-3'),
                ),
            ),
            Fieldset(
                '📝 Содержимое и Получатели',
                'message',
                HTML('''
                                    <div class="d-flex justify-content-between align-items-center mt-3 mb-2">
                                        <label class="form-label fw-bold mb-0">Выберите получателей:</label>
                                        <div class="btn-group btn-group-sm">
                                            <button type="button" class="btn btn-outline-primary" onclick="toggleAllRecipients(true)">✅ Выбрать всех</button>
                                            <button type="button" class="btn btn-outline-secondary" onclick="toggleAllRecipients(false)">❌ Снять все</button>
                                        </div>
                                    </div>
                                '''),

                'recipients',
            )
        )

    def clean(self):
        cleaned_data = super().clean()

        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        now = timezone.now()

        # 2. Проверка №1: Время начала не должно быть в прошлом
        if start_time and start_time < now:
            self.add_error('start_time', 'Время начала рассылки не может быть раньше текущего времени!')

        # 3. Проверка №2: Время окончания не должно быть в прошлом
        if end_time and end_time < now:
            self.add_error('end_time', 'Время окончания рассылки не может быть в прошлом!')

        # 4. Проверка №3: Сравнение начала и конца между собой
        if start_time and end_time and end_time <= start_time:
            self.add_error('end_time', 'Время окончания должно быть позже времени начала!')

        # Обязательно возвращаем словарь в конце
        return cleaned_data



