# main/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import ScheduleEntry, Plan, ClassRoom, Subject, DAYS_OF_WEEK, TIME_SLOTS
from .forms import UploadScheduleForm, UploadPlanForm
from datetime import date, timedelta
import csv, io
from django.contrib.auth import get_user_model

User = get_user_model()

def is_admin(user):
    return user.is_superuser or user.groups.filter(name='admins').exists()

def is_teacher(user):
    return user.groups.filter(name='teachers').exists()

def is_student(user):
    return user.groups.filter(name='students').exists()

def get_week_dates(start_date=None):
    """Возвращает список дат текущей недели (понедельник-воскресенье)"""
    today = start_date or date.today()
    monday = today - timedelta(days=today.weekday())
    return [monday + timedelta(days=i) for i in range(7)]

@login_required
def schedule_for_user(request):
    """Главный экран: различается по типу пользователя."""
    user = request.user
    if is_admin(user):
        return redirect('main:admin_dashboard')
    elif is_teacher(user):
        return redirect('main:teacher_dashboard')
    else:
        return redirect('main:student_schedule')

# -------------------- ADMIN --------------------
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Главная админка с кнопками"""
    week_dates = get_week_dates()
    entries = ScheduleEntry.objects.all()
    teachers = User.objects.filter(groups__name='teachers')
    subjects = Subject.objects.all()
    classes = ClassRoom.objects.all()
    
    # Словарь для отображения: teacher -> subject -> list of (class, day, timeslot, plan)
    plans_map = {}
    for teacher in teachers:
        plans_map[teacher.id] = {}
        for subject in subjects:
            plans_map[teacher.id][subject.id] = []
    for entry in entries:
        for plan in entry.plans.all():
            plans_map[entry.teacher.id][entry.subject.id].append({
                'classroom': entry.classroom,
                'day_of_week': entry.day_of_week,
                'time_slot': entry.time_slot,
                'plan': plan,
                'overdue': entry.date and entry.date < date.today() and not plan.checked
            })

    context = {
        'teachers': teachers,
        'subjects': subjects,
        'classes': classes,
        'week_dates': week_dates,
        'plans_map': plans_map,
    }
    return render(request, 'main/admin_dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def upload_schedule(request):
    """Загрузка расписания (админ)"""
    if request.method == 'POST':
        form = UploadScheduleForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = form.cleaned_data['csv_file']
            decoded = csv_file.read().decode('utf-8')
            reader = csv.reader(io.StringIO(decoded))
            created = 0
            for row in reader:
                # формат: day_of_week(1-7),time_slot,subject,class,teacher_username(optional)
                if not row or len(row) < 4:
                    continue
                day_str, time_slot, subject_name, class_name = row[:4]
                teacher_username = row[4] if len(row) >=5 else ''
                try:
                    day_of_week = int(day_str)
                except:
                    continue
                subj, _ = Subject.objects.get_or_create(name=subject_name)
                cls, _ = ClassRoom.objects.get_or_create(name=class_name)
                teacher = None
                if teacher_username:
                    try:
                        teacher = User.objects.get(username=teacher_username)
                    except User.DoesNotExist:
                        teacher = None
                # создаем или обновляем
                obj, created_flag = ScheduleEntry.objects.get_or_create(
                    classroom=cls,
                    subject=subj,
                    day_of_week=day_of_week,
                    time_slot=time_slot,
                    defaults={'teacher': teacher}
                )
                if not created_flag:
                    obj.teacher = teacher
                    obj.save()
                if created_flag:
                    created +=1
            messages.success(request, f'Импорт завершён. Создано записей: {created}')
            return redirect('main:admin_dashboard')
    else:
        form = UploadScheduleForm()
    return render(request, 'main/upload_schedule.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def admin_view_plans(request):
    """Просмотр всех планов админом"""
    plans = Plan.objects.select_related('schedule_entry', 'teacher').order_by('-uploaded_at')
    return render(request, 'main/admin_plans.html', {'plans': plans})

@login_required
@user_passes_test(is_admin)
def mark_checked(request, plan_id):
    """Отметить план как проверенный"""
    plan = get_object_or_404(Plan, pk=plan_id)
    plan.checked = True
    plan.save()
    messages.success(request, 'План отмечен как проверенный.')
    return redirect('main:admin_view_plans')

# -------------------- TEACHER --------------------
@login_required
@user_passes_test(is_teacher)
def teacher_dashboard(request):
    """Показываем расписание и свои планы преподавателю"""
    user = request.user
    week_dates = get_week_dates()
    entries = ScheduleEntry.objects.filter(teacher=user).order_by('day_of_week', 'time_slot')
    plans_map = {p.schedule_entry_id: p for p in Plan.objects.filter(teacher=user, schedule_entry__in=entries)}
    overdue = [e.id for e in entries if (e.date and e.date < date.today() and e.id not in plans_map)]
    context = {
        'entries': entries,
        'plans_map': plans_map,
        'overdue': set(overdue),
        'week_dates': week_dates,
        'time_slots': [ts[0] for ts in TIME_SLOTS],
    }
    return render(request, 'main/teacher_dashboard.html', context)

@login_required
@user_passes_test(is_teacher)
def upload_plan(request, entry_id):
    """Загрузка плана преподавателем"""
    entry = get_object_or_404(ScheduleEntry, pk=entry_id)
    if entry.teacher != request.user:
        messages.error(request, 'Вы не назначены на этот урок.')
        return redirect('main:teacher_dashboard')
    if request.method == 'POST':
        form = UploadPlanForm(request.POST, request.FILES, schedule_entry=entry, teacher=request.user)
        if form.is_valid():
            plan, created = Plan.objects.update_or_create(
                schedule_entry=entry,
                teacher=request.user,
                defaults={'file': form.cleaned_data['file'], 'comment': form.cleaned_data.get('comment',''), 'checked': False}
            )
            messages.success(request, 'План загружен.')
            return redirect('main:teacher_dashboard')
    else:
        form = UploadPlanForm()
    return render(request, 'main/upload_plan.html', {'form': form, 'entry': entry})

# -------------------- STUDENT --------------------
@login_required
def student_schedule(request):
    """Расписание для учеников"""
    week_dates = get_week_dates()
    entries = ScheduleEntry.objects.order_by('day_of_week','time_slot')
    context = {'entries': entries, 'week_dates': week_dates, 'time_slots': [ts[0] for ts in TIME_SLOTS]}
    return render(request, 'main/student_schedule.html', context)
