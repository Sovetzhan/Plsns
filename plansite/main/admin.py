from django.contrib import admin

# Register your models here.
# main/admin.py
from django.contrib import admin
from .models import ClassRoom, Subject, ScheduleEntry, Plan

@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name',)

@admin.register(ScheduleEntry)
class ScheduleEntryAdmin(admin.ModelAdmin):
    list_display = ('date','time_slot','subject','classroom','teacher')
    list_filter = ('date','classroom','subject')

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('schedule_entry','teacher','uploaded_at','checked')
    list_filter = ('checked','uploaded_at')
