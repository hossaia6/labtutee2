from django.contrib import admin
from .models import LabSession, Room, Student, StudentRequest

@admin.register(LabSession)
class LabSessionAdmin(admin.ModelAdmin):
    list_display = ['session_name', 'created_by', 'created_at', 'is_active']
    list_filter = ['is_active']

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'session', 'code', 'is_active']
    list_filter = ['is_active', 'session']
    filter_horizontal = ['tutors']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['name', 'seat_number', 'room', 'created_at']

@admin.register(StudentRequest)
class StudentRequestAdmin(admin.ModelAdmin):
    list_display = ['student_name', 'seat_number', 'room', 'raised_at', 'is_resolved', 'claimed_by', 'resolved_by']
    list_filter = ['is_resolved']
