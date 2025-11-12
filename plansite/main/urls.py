# main/urls.py
from django.urls import path
from . import views

from django.urls import path
from . import views

app_name = 'main'

urlpatterns = [
    path('', views.schedule_for_user, name='home'),
    # Кастомный админский дашборд
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/admin/upload_schedule/', views.upload_schedule, name='upload_schedule'),
    path('dashboard/admin/plans/', views.admin_view_plans, name='admin_view_plans'),
    path('dashboard/admin/mark_checked/<int:plan_id>/', views.mark_checked, name='mark_checked'),

    # Дашборд преподавателя
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('dashboard/teacher/upload_plan/<int:entry_id>/', views.upload_plan, name='upload_plan'),

    # Школьник
    path('student/schedule/', views.student_schedule, name='student_schedule'),
]
