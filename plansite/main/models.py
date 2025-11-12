# main/models.py
from django.db import models
from django.contrib.auth import get_user_model
from datetime import date

User = get_user_model()

# Список дней недели для выбора
DAYS_OF_WEEK = [
    (1, 'Понедельник'),
    (2, 'Вторник'),
    (3, 'Среда'),
    (4, 'Четверг'),
    (5, 'Пятница'),
    (6, 'Суббота'),
    (7, 'Воскресенье'),
]

# Временные слоты уроков
TIME_SLOTS = [
    ('08:00-08:45', '08:00-08:45'),
    ('08:50-09:35', '08:50-09:35'),
    ('09:50-10:35', '09:50-10:35'),
    ('10:40-11:25', '10:40-11:25'),
    ('11:30-12:15', '11:30-12:15'),
    ('12:20-13:05', '12:20-13:05'),
    ('13:10-13:55', '13:10-13:55'),
    ('14:00-14:45', '14:00-14:45'),
]

class ClassRoom(models.Model):
    """Класс (например, 5а, 7б)"""
    name = models.CharField('Класс', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Класс'
        verbose_name_plural = 'Классы'

    def __str__(self):
        return self.name

class Subject(models.Model):
    """Предмет (например, Математика, Информатика)"""
    name = models.CharField('Предмет', max_length=100, unique=True)

    class Meta:
        verbose_name = 'Предмет'
        verbose_name_plural = 'Предметы'

    def __str__(self):
        return self.name

class ScheduleEntry(models.Model):
    """
    Расписание на неделю:
    - Привязка к классу
    - День недели
    - Временной слот
    - Предмет
    - Преподаватель
    """
    classroom = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, verbose_name='Класс')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, verbose_name='Предмет')
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Преподаватель')
    day_of_week = models.IntegerField('День недели', choices=DAYS_OF_WEEK)
    time_slot = models.CharField('Время урока', max_length=20, choices=TIME_SLOTS)
    date = models.DateField('Конкретная дата', null=True, blank=True)  # для планов и отслеживания просрочек

    class Meta:
        verbose_name = 'Запись расписания'
        verbose_name_plural = 'Расписание'
        ordering = ['day_of_week', 'time_slot']

    def __str__(self):
        return f'{self.classroom} | {self.subject} | {self.get_day_of_week_display()} {self.time_slot}'

    def is_past(self):
        """Является ли дата прошедшей"""
        if self.date:
            return self.date < date.today()
        return False

    def is_today(self):
        """Сегодняшний день"""
        if self.date:
            return self.date == date.today()
        return False

class Plan(models.Model):
    """
    Учебный план, загруженный преподавателем
    - Каждая запись привязана к ScheduleEntry и преподавателю
    """
    schedule_entry = models.ForeignKey(ScheduleEntry, on_delete=models.CASCADE, related_name='plans', verbose_name='Запись расписания')
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Преподаватель')
    file = models.FileField('Файл плана', upload_to='plans/')
    uploaded_at = models.DateTimeField('Время загрузки', auto_now_add=True)
    comment = models.TextField('Комментарий', blank=True)
    checked = models.BooleanField('Проверено админом', default=False)

    class Meta:
        verbose_name = 'План'
        verbose_name_plural = 'Планы'
        unique_together = ('schedule_entry', 'teacher')  # один план от преподавателя на одну запись

    def __str__(self):
        return f'План: {self.schedule_entry} от {self.teacher}'
    
    def is_overdue(self):
        """Проверка, просрочен ли план (нет плана для прошедшей даты)"""
        return self.schedule_entry.date and self.schedule_entry.date < date.today() and not self.checked
