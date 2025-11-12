# main/forms.py
from django import forms
from .models import Plan
from django.utils import timezone
from datetime import date

class UploadScheduleForm(forms.Form):
    csv_file = forms.FileField(label='CSV файл расписания (date, time_slot, subject, class, teacher_username)')

class UploadPlanForm(forms.ModelForm):
    class Meta:
        model = Plan
        fields = ['file', 'comment']

    def __init__(self, *args, **kwargs):
        self.schedule_entry = kwargs.pop('schedule_entry', None)
        self.teacher = kwargs.pop('teacher', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if not self.schedule_entry:
            raise forms.ValidationError('Не найдена запись расписания.')

        # Проверки: нельзя загружать на прошедшую дату; можно загружать на сегодня и 3 дня вперед
        schedule_date = self.schedule_entry.date
        today = date.today()
        if schedule_date < today:
            raise forms.ValidationError('Нельзя загружать план на прошедшую дату.')
        if schedule_date > today + timezone.timedelta(days=3):
            raise forms.ValidationError('Можно загружать планы не более чем на 3 дня вперед.')
        return cleaned
