from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.shortcuts import render
from .models import Student, ExamHall, SeatingArrangement, SeatingPlan, Profile, ActivityLog, SystemConfiguration

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False

class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)

admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    # This adds a custom HTML form to the top of the Student list page
    change_list_template = "admin/student_change_list.html"

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'details')
    list_filter = ('action',)
    ordering = ('-timestamp',)

@admin.register(SeatingPlan)
class SeatingPlanAdmin(admin.ModelAdmin):
    list_display = ('hall', 'subject', 'generated_at', 'generated_by')
    list_filter = ('hall', 'subject')
    ordering = ('-generated_at',)

admin.site.register(ExamHall)
admin.site.register(SeatingArrangement)
admin.site.register(SystemConfiguration)