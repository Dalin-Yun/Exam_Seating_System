from django.contrib import admin
from django.urls import path
from seating import views

urlpatterns = [
    # CSRF token issuance (needed for Postman / your future frontend)
    path('csrf/', views.get_csrf_token, name='get_csrf_token'),

    # Auth
    path('', views.portal_login, name='portal_login'),
    path('register/', views.portal_register, name='portal_register'),
    path('logout/', views.portal_logout, name='portal_logout'),
    path('me/', views.current_user_info, name='current_user_info'),

    # Dashboards
    path('dashboard/teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('dashboard/officer/', views.officer_dashboard, name='officer_dashboard'),
    path('dashboard/super-admin/', views.super_admin_dashboard, name='super_admin_dashboard'),

    # Django's own admin (separate from the app's in-house Super Admin role)
    path('admin/', admin.site.urls),

    path('portal/', include('portal.urls')),

    # Student Management
    path('students/', views.list_students, name='list_students'),
    path('students/add/', views.add_or_import_students, name='import_students'),
    path('students/<int:student_pk>/edit/', views.edit_student, name='edit_student'),
    path('students/<int:student_pk>/delete/', views.delete_student, name='delete_student'),

    # Exam Hall Management
    path('halls/', views.list_exam_halls, name='list_exam_halls'),
    path('halls/save/', views.add_or_update_exam_hall, name='add_or_update_exam_hall'),
    path('halls/<int:hall_pk>/delete/', views.delete_exam_hall, name='delete_exam_hall'),

    # Seating
    path('generate-seating/', views.run_seating_generation, name='generate_seating'),
    path('seating-plan/', views.get_seating_plan, name='get_seating_plan'),
    path('seating-plans/active/', views.list_active_seating_plans, name='list_active_seating_plans'),
    path('export-seating/', views.export_seating_data, name='export_seating'),
    path('export-seating-pdf/', views.export_seating_pdf, name='export_seating_pdf'),

    # Manage Account (Super Admin)
    path('accounts/', views.list_user_accounts, name='list_user_accounts'),
    path('accounts/create/', views.create_user_account, name='create_user_account'),
    path('accounts/<int:user_pk>/update/', views.update_user_account, name='update_user_account'),
    path('accounts/<int:user_pk>/delete/', views.delete_user_account, name='delete_user_account'),

    # Audit Logs (Super Admin)
    path('audit-logs/', views.view_audit_logs, name='view_audit_logs'),
    path('audit-logs/download/', views.download_audit_logs, name='download_audit_logs'),

    # Settings - own profile (all roles)
    path('settings/profile/', views.update_own_profile, name='update_own_profile'),
    path('settings/password/', views.change_own_password, name='change_own_password'),

    # System Configuration (Super Admin)
    path('settings/system-config/', views.system_configuration, name='system_configuration'),

    # Report (Officer + Super Admin)
    path('report/', views.generate_report, name='generate_report'),

    path('api/reset-password/', views.request_password_reset, name='request_reset'),
    path('api/reset-password/confirm/', views.confirm_password_reset, name='confirm_reset'),
]