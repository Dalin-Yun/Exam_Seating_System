import os
import requests
import io
import random
import json
import csv
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.shortcuts import render, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.hashers import check_password
from django.contrib.auth.tokens import default_token_generator
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.middleware.csrf import get_token
from .serializers import RegisterSerializer
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .models import (
    LoginHistory, ExamHall, Student, SeatingArrangement, SeatingPlan,
    Profile, ActivityLog, SystemConfiguration, PasswordResetOTP
)
from .decorators import role_required
from .utils import log_activity

# ---------------------------------------------------------------------------
# CSRF token endpoint - needed for external clients (Postman, your future
# frontend) to make POST/PUT/DELETE requests against a session-authenticated
# Django backend. See testing instructions for usage.
# ---------------------------------------------------------------------------

@ensure_csrf_cookie
def get_csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})

@api_view(['POST'])
@permission_classes([AllowAny])
def request_password_reset(request):
    email = request.data.get('email', '').strip()
    if not email:
        return Response({'status': 'error', 'message': 'Email is required.'}, status=400)

    user = User.objects.filter(email__iexact=email).first()
    
    if user:
        try:
            # 1. Generate a random 6-digit code
            six_digit_code = str(random.randint(100000, 999999))
            
            # 2. Save it to the database (overwrite if they already have one)
            PasswordResetOTP.objects.update_or_create(
                user=user,
                defaults={'code': six_digit_code, 'created_at': timezone.now()}
            )
            
            # 3. Fire the Brevo Email
            url = "https://api.brevo.com/v3/smtp/email"
            payload = {
                "sender": {"name": "Online Exam Hall Seating Generator System", "email": "examseatingsystemonline@gmail.com"},
                "to": [{"email": email}],
                "subject": "Your Password Reset Code",
                "htmlContent": f"<h2>Password Reset</h2><p>Your 6-digit reset code is: <strong style='font-size:24px;'>{six_digit_code}</strong></p><p>This code will expire in 15 minutes.</p>"
            }
            headers = {
                "accept": "application/json",
                "api-key": os.environ.get('BREVO_API_KEY'),
                "content-type": "application/json"
            }
            
            api_response = requests.post(url, json=payload, headers=headers)
            if not api_response.ok:
                return Response({'status': 'error', 'message': 'Failed to send email.'}, status=500)
                
        except Exception as e:
            return Response({'status': 'error', 'message': f"Backend Error: {str(e)}"}, status=500)

    return Response({'status': 'success', 'message': 'If registered, a code has been sent.'})

@api_view(['POST'])
@permission_classes([AllowAny])
def confirm_password_reset(request):
    """
    Step 2: Upgraded to DRF to handle the new password JSON from Vue.
    """
    from django.contrib.auth.tokens import default_token_generator
    from django.utils.http import urlsafe_base64_decode
    from django.utils.encoding import force_str

    # UPGRADE: request.data reads the JSON payload from Vue
    uidb64 = request.data.get('uid', '')
    token = request.data.get('token', '')
    new_password = request.data.get('new_password', '')

    if len(new_password) < 8:
        return Response({'status': 'error', 'message': 'Password must be at least 8 characters.'}, status=400)

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(user, token):
        return Response({'status': 'error', 'message': 'This password reset link is invalid or has expired.'}, status=400)

    user.set_password(new_password)
    user.save()
    log_activity(user, 'PASSWORD_RESET_COMPLETED', '')
    
    return Response({'status': 'success', 'message': 'Password updated. You can now log in.'})

# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def portal_login(request):
    if request.method == 'POST':
        user_id = request.POST.get('username', '').strip()
        raw_pass = request.POST.get('password', '')

        user = authenticate(request, username=user_id, password=raw_pass)
        if user is not None:
            login(request, user)

            ip = request.META.get('REMOTE_ADDR')
            browser = request.META.get('HTTP_USER_AGENT')
            LoginHistory.objects.create(user=user, ip_address=ip, user_agent=browser)
            log_activity(user, 'LOGIN', f'Logged in from {ip}')

            # Django's own admin access (separate from the app's in-house Super Admin role)
            if user.is_superuser or user.is_staff:
                return JsonResponse({'status': 'success', 'redirect': '/admin/'})

            profile = getattr(user, 'profile', None)
            role = profile.role if profile else 'teacher'

            redirect_map = {
                'teacher': '/dashboard/teacher/',
                'officer': '/dashboard/officer/',
                'super_admin': '/dashboard/super-admin/',
            }
            return JsonResponse({
                'status': 'success',
                'redirect': redirect_map.get(role, '/dashboard/teacher/'),
                'role': role,
                'username': user.username,
            })
        return JsonResponse({'status': 'error', 'message': 'Invalid credentials.'}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

def portal_register(request):
    if request.method == 'POST':
        config = SystemConfiguration.load()
        if not config.allow_self_registration:
            return JsonResponse({'status': 'error', 'message': 'Self-registration is currently disabled. Contact your Super Admin.'}, status=403)

        # 1. Unpack the JSON data sent from Vue
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            data = request.POST # Fallback just in case

        # 2. Pass the data to your DRF Serializer
        serializer = RegisterSerializer(data=data)

        if not serializer.is_valid():
            # Extract the specific error so Vue can show it
            error_msg = "Invalid registration data."
            if 'email' in serializer.errors:
                error_msg = serializer.errors['email'][0]
            elif 'username' in serializer.errors:
                error_msg = serializer.errors['username'][0]
            elif 'password' in serializer.errors:
                error_msg = serializer.errors['password'][0]
            return JsonResponse({'status': 'error', 'message': error_msg}, status=400)

        # 3. If everything is valid, safely create the user
        user_id = serializer.validated_data['username']
        email = serializer.validated_data['email']
        raw_pass = serializer.validated_data['password']

        user = User.objects.create_user(username=user_id, email=email, password=raw_pass)
        
        log_activity(user, 'REGISTER', 'Self-registered new account')
        return JsonResponse({'status': 'success', 'message': 'Registration completed.'})
        
    return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

def portal_logout(request):
    if request.user.is_authenticated:
        log_activity(request.user, 'LOGOUT', '')
    logout(request)
    return JsonResponse({'status': 'success', 'message': 'Logged out.'})


@role_required(['teacher', 'officer', 'super_admin'])
def current_user_info(request):
    """
    Lets the frontend ask 'who am I logged in as' - needed so a page
    refresh can restore the right dashboard/role without re-submitting
    credentials, since the session cookie itself can't be read by JS.
    """
    profile = getattr(request.user, 'profile', None)
    return JsonResponse({
        'status': 'success',
        'username': request.user.username,
        'role': profile.role if profile else None,
    })


# ---------------------------------------------------------------------------
# Dashboards
# ---------------------------------------------------------------------------

@role_required(['teacher'])
def teacher_dashboard(request):
    return JsonResponse({'status': 'success', 'message': 'Welcome to the Teacher dashboard'})

@role_required(['officer'])
def officer_dashboard(request):
    return JsonResponse({'status': 'success', 'message': 'Welcome to the Officer dashboard'})

@role_required(['super_admin'])
def super_admin_dashboard(request):
    return JsonResponse({'status': 'success', 'message': 'Welcome to the Super Admin dashboard'})


# ---------------------------------------------------------------------------
# Student Management (Officer + Super Admin manage; Teacher views read-only)
# ---------------------------------------------------------------------------

REQUIRED_STUDENT_FIELDS = ['student_id', 'name', 'subject', 'class_name']


def _student_to_dict(student, active_cutoff=None):
    """
    `active_cutoff` is the datetime below which plans are considered expired.
    Since a student can now appear in many SeatingArrangement rows over time
    (one per generation they were included in), we show whichever one is
    most recent among the currently-active plans - matching what the
    student would actually see "live" right now.
    """
    seat_number = None
    if active_cutoff is not None:
        recent = (SeatingArrangement.objects
                  .filter(student=student, plan__generated_at__gte=active_cutoff)
                  .select_related('plan')
                  .order_by('-plan__generated_at')
                  .first())
        if recent:
            seat_number = recent.seat_number
    return {
        'id': student.id,
        'student_id': student.student_id,
        'name': student.name,
        'subject': student.subject,
        'class_name': student.class_name,
        'seat': seat_number,
    }


@role_required(['teacher', 'officer', 'super_admin'])
def list_students(request):
    """
    Read-only listing for all 3 roles (Teacher uses this for the
    'Student Lists' read-only screen; Officer/Super Admin use it for
    the 'Student Management' table). Supports search + pagination.
    """
    search = request.GET.get('search', '').strip()
    page_number = request.GET.get('page', 1)
    page_size = request.GET.get('page_size', 9)  # matches "Showing 1 to 9" in the mockup

    qs = Student.objects.all().order_by('student_id')
    if search:
        qs = qs.filter(
            Q(student_id__icontains=search) |
            Q(name__icontains=search) |
            Q(subject__icontains=search) |
            Q(class_name__icontains=search)
        )

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(page_number)

    config = SystemConfiguration.load()
    cutoff = timezone.now() - timedelta(days=config.seating_plan_active_days)

    return JsonResponse({
        'status': 'success',
        'students': [_student_to_dict(s, cutoff) for s in page_obj],
        'page': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_count': paginator.count,
    })


@role_required(['officer', 'super_admin'])
def add_or_import_students(request):
    if request.method == 'POST':
        if 'csv_file' in request.FILES:
            csv_file = request.FILES['csv_file']
            try:
                decoded_file = csv_file.read().decode('utf-8').splitlines()
            except UnicodeDecodeError:
                return JsonResponse({'status': 'error', 'message': 'Could not read file. Please upload a UTF-8 encoded CSV.'}, status=400)

            reader = csv.DictReader(decoded_file)
            missing_cols = [f for f in REQUIRED_STUDENT_FIELDS if f not in (reader.fieldnames or [])]
            if missing_cols:
                return JsonResponse({'status': 'error', 'message': f'CSV is missing required column(s): {", ".join(missing_cols)}.'}, status=400)

            created, skipped, errors = 0, 0, []
            for i, row in enumerate(reader, start=2):  # row 1 is the header
                s_id = (row.get('student_id') or '').strip()
                name = (row.get('name') or '').strip()
                subject = (row.get('subject') or '').strip()
                class_name = (row.get('class_name') or '').strip()

                if not all([s_id, name, subject, class_name]):
                    errors.append(f'Row {i}: missing required field(s), skipped.')
                    skipped += 1
                    continue

                if Student.objects.filter(student_id=s_id).exists():
                    errors.append(f'Row {i}: Student ID "{s_id}" already exists, skipped.')
                    skipped += 1
                    continue

                Student.objects.create(student_id=s_id, name=name, subject=subject, class_name=class_name)
                created += 1

            log_activity(request.user, 'IMPORT_STUDENTS', f'Imported {created} students, skipped {skipped}')
            return JsonResponse({
                'status': 'success',
                'message': f'Imported {created} students. Skipped {skipped}.',
                'errors': errors,
            })

        else:
            s_id = request.POST.get('student_id', '').strip()
            name = request.POST.get('student_name', '').strip()
            subject = request.POST.get('subject', '').strip()
            class_name = request.POST.get('class_name', '').strip()

            if not all([s_id, name, subject, class_name]):
                return JsonResponse({'status': 'error', 'message': 'All fields (Student ID, Name, Subject, Class) are required.'}, status=400)

            if Student.objects.filter(student_id=s_id).exists():
                return JsonResponse({'status': 'error', 'message': f'Student ID "{s_id}" already exists. Use Edit to update this student instead.'}, status=400)

            Student.objects.create(student_id=s_id, name=name, subject=subject, class_name=class_name)
            log_activity(request.user, 'ADD_STUDENT', f'Added student {s_id}')
            return JsonResponse({'status': 'success', 'message': 'Student record saved.'})
    return JsonResponse({'status': 'error', 'message': 'Invalid operational method.'}, status=405)


@role_required(['officer', 'super_admin'])
def edit_student(request, student_pk):
    if request.method not in ('POST', 'PUT'):
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    try:
        student = Student.objects.get(pk=student_pk)
    except Student.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Student not found.'}, status=404)

    new_id = request.POST.get('student_id', student.student_id).strip()
    name = request.POST.get('student_name', student.name).strip()
    subject = request.POST.get('subject', student.subject).strip()
    class_name = request.POST.get('class_name', student.class_name).strip()

    if not all([new_id, name, subject, class_name]):
        return JsonResponse({'status': 'error', 'message': 'All fields (Student ID, Name, Subject, Class) are required.'}, status=400)

    if new_id != student.student_id and Student.objects.filter(student_id=new_id).exists():
        return JsonResponse({'status': 'error', 'message': f'Student ID "{new_id}" is already in use by another student.'}, status=400)

    student.student_id = new_id
    student.name = name
    student.subject = subject
    student.class_name = class_name
    student.save()

    log_activity(request.user, 'EDIT_STUDENT', f'Edited student {student.student_id}')
    return JsonResponse({'status': 'success', 'message': 'Student updated.', 'student': _student_to_dict(student)})


@role_required(['officer', 'super_admin'])
def delete_student(request, student_pk):
    if request.method not in ('POST', 'DELETE'):
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    try:
        student = Student.objects.get(pk=student_pk)
    except Student.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Student not found.'}, status=404)

    s_id = student.student_id
    student.delete()
    log_activity(request.user, 'DELETE_STUDENT', f'Deleted student {s_id}')
    return JsonResponse({'status': 'success', 'message': f'Student {s_id} deleted.'})


# ---------------------------------------------------------------------------
# Exam Hall Management (Officer + Super Admin manage; everyone can list)
# ---------------------------------------------------------------------------

def _hall_to_dict(hall):
    return {
        'id': hall.id,
        'name': hall.name,
        'rows': hall.rows,
        'columns': hall.columns,
        'total_capacity': hall.total_capacity,
    }


@role_required(['teacher', 'officer', 'super_admin'])
def list_exam_halls(request):
    halls = ExamHall.objects.all().order_by('name')
    return JsonResponse({'status': 'success', 'halls': [_hall_to_dict(h) for h in halls]})


@role_required(['officer', 'super_admin'])
def add_or_update_exam_hall(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    hall_id = request.POST.get('hall_id', '').strip()
    name = request.POST.get('name', '').strip()
    rows = request.POST.get('rows', '').strip()
    columns = request.POST.get('columns', '').strip()

    if not name or not rows or not columns:
        return JsonResponse({'status': 'error', 'message': 'Name, rows, and columns are required.'}, status=400)

    try:
        rows = int(rows)
        columns = int(columns)
        if rows <= 0 or columns <= 0:
            raise ValueError
    except ValueError:
        return JsonResponse({'status': 'error', 'message': 'Rows and columns must be positive whole numbers.'}, status=400)

    if hall_id:
        try:
            hall = ExamHall.objects.get(id=hall_id)
        except ExamHall.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Exam Hall not found.'}, status=404)
        if ExamHall.objects.filter(name=name).exclude(id=hall.id).exists():
            return JsonResponse({'status': 'error', 'message': f'Another hall named "{name}" already exists.'}, status=400)
        hall.name, hall.rows, hall.columns = name, rows, columns
        hall.save()
        log_activity(request.user, 'EDIT_HALL', f'Edited hall {name}')
        return JsonResponse({'status': 'success', 'message': 'Exam hall updated.', 'hall': _hall_to_dict(hall)})

    if ExamHall.objects.filter(name=name).exists():
        return JsonResponse({'status': 'error', 'message': f'A hall named "{name}" already exists.'}, status=400)

    hall = ExamHall.objects.create(name=name, rows=rows, columns=columns)
    log_activity(request.user, 'ADD_HALL', f'Added hall {name}')
    return JsonResponse({'status': 'success', 'message': 'Exam hall created.', 'hall': _hall_to_dict(hall)})


@role_required(['officer', 'super_admin'])
def delete_exam_hall(request, hall_pk):
    if request.method not in ('POST', 'DELETE'):
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)
    try:
        hall = ExamHall.objects.get(pk=hall_pk)
    except ExamHall.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Exam Hall not found.'}, status=404)
    name = hall.name
    hall.delete()
    log_activity(request.user, 'DELETE_HALL', f'Deleted hall {name}')
    return JsonResponse({'status': 'success', 'message': f'Hall {name} deleted.'})


# ---------------------------------------------------------------------------
# Seating Generation + Viewing
#
# ARCHITECTURE NOTE: each call to run_seating_generation() creates a NEW
# SeatingPlan record - it never deletes old ones. Whether a plan is shown
# to users is calculated from (now - generated_at) vs
# SystemConfiguration.seating_plan_active_days, NOT a stored flag. This
# means every plan ever generated stays in the database permanently; it
# just silently stops appearing in dropdowns/views once it "expires".
# ---------------------------------------------------------------------------

def _parse_hall_id(raw_value):
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return None


def _active_cutoff():
    config = SystemConfiguration.load()
    return timezone.now() - timedelta(days=config.seating_plan_active_days), config.seating_plan_active_days


def _assign_seats_with_spacing(students, rows, columns):
    """
    Greedy placement that tries to avoid seating two students from the
    same class_name directly beside each other (left/right neighbor in
    the same row). Falls back to whatever's left in the queue if no
    better candidate is found - this is a best-effort heuristic, not a
    guaranteed-optimal solution.
    """
    queue = students[:]
    random.shuffle(queue)
    placements = []  # list of (row, col, student_or_None)
    last_in_row_class = None

    for r in range(1, rows + 1):
        last_in_row_class = None
        for c in range(1, columns + 1):
            if not queue:
                placements.append((r, c, None))
                continue

            chosen_index = 0
            if last_in_row_class is not None:
                for idx, candidate in enumerate(queue):
                    if candidate.class_name != last_in_row_class:
                        chosen_index = idx
                        break

            student = queue.pop(chosen_index)
            placements.append((r, c, student))
            last_in_row_class = student.class_name

    return placements


def _resolve_plan_or_error(request, allow_expired=False):
    """
    Resolves a SeatingPlan from query params. Accepts either:
      - plan_id directly (precise, e.g. for re-checking a specific plan), or
      - hall_id + subject (the dropdown flow - resolves to the latest
        matching plan, active-only unless allow_expired=True).
    Returns (plan, None) on success, or (None, JsonResponse) on failure.
    """
    plan_id = request.GET.get('plan_id') or request.POST.get('plan_id')
    hall_id = _parse_hall_id(request.GET.get('hall_id') or request.POST.get('hall_id'))
    subject = (request.GET.get('subject') or request.POST.get('subject') or '').strip()

    cutoff, active_days = _active_cutoff()

    if plan_id:
        try:
            plan = SeatingPlan.objects.select_related('hall').get(id=plan_id)
        except SeatingPlan.DoesNotExist:
            return None, JsonResponse({'status': 'error', 'message': 'Seating plan not found.'}, status=404)
        if not allow_expired and plan.generated_at < cutoff:
            return None, JsonResponse({
                'status': 'error',
                'message': f'This seating plan is older than {active_days} days and is no longer shown (the data is still retained).'
            }, status=410)
        return plan, None

    if hall_id is None or not subject:
        return None, JsonResponse({'status': 'error', 'message': 'hall_id and subject (or plan_id) are required.'}, status=400)

    qs = SeatingPlan.objects.filter(hall_id=hall_id, subject=subject)
    if not allow_expired:
        qs = qs.filter(generated_at__gte=cutoff)
    plan = qs.order_by('-generated_at').first()
    if plan is None:
        return None, JsonResponse({'status': 'error', 'message': 'No active seating plan found for this hall and subject.'}, status=404)
    return plan, None


@role_required(['teacher', 'officer', 'super_admin'])
def list_active_seating_plans(request):
    """
    Powers the 'pick any hall, pick any subject' dropdown. Only returns
    plans generated within the active window - this is what makes expired
    plans disappear from the interface while staying in the database.
    """
    cutoff, active_days = _active_cutoff()

    plans = (SeatingPlan.objects
             .filter(generated_at__gte=cutoff)
             .select_related('hall')
             .order_by('hall__name', 'subject', '-generated_at'))

    seen = set()
    result = []
    for plan in plans:
        key = (plan.hall_id, plan.subject)
        if key in seen:
            continue  # only the latest plan per hall+subject combo, in case of regenerations
        seen.add(key)
        result.append({
            'plan_id': plan.id,
            'hall_id': plan.hall_id,
            'hall_name': plan.hall.name,
            'subject': plan.subject,
            'generated_at': plan.generated_at.isoformat(),
        })

    return JsonResponse({'status': 'success', 'active_plans': result, 'active_days_window': active_days})


@role_required(['officer', 'super_admin'])
def run_seating_generation(request):
    if request.method == 'POST':
        hall_id = _parse_hall_id(request.POST.get('hall_id'))
        subject_filter = request.POST.get('subject', '').strip()

        if hall_id is None:
            return JsonResponse({'status': 'error', 'message': 'A valid Exam Hall must be selected.'}, status=400)
        if not subject_filter:
            return JsonResponse({'status': 'error', 'message': 'Subject is required.'}, status=400)

        try:
            hall = ExamHall.objects.get(id=hall_id)
        except ExamHall.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Exam Hall not found.'}, status=404)

        students = list(Student.objects.filter(subject=subject_filter))
        if not students:
            return JsonResponse({'status': 'error', 'message': 'No student records match selected subject.'}, status=400)

        if len(students) > hall.total_capacity:
            return JsonResponse({'status': 'error', 'message': f'Capacity overflow! Hall holds {hall.total_capacity}, but you have {len(students)} students.'}, status=400)

        config = SystemConfiguration.load()
        if config.enforce_spacing_rules:
            placements = _assign_seats_with_spacing(students, hall.rows, hall.columns)
        else:
            random.shuffle(students)
            placements = []
            student_index = 0
            for r in range(1, hall.rows + 1):
                for c in range(1, hall.columns + 1):
                    current_student = students[student_index] if student_index < len(students) else None
                    if current_student is not None:
                        student_index += 1
                    placements.append((r, c, current_student))

        # NEW: create a permanent plan record instead of deleting old ones.
        plan = SeatingPlan.objects.create(hall=hall, subject=subject_filter, generated_by=request.user)

        seat_counter = 1
        for r, c, student in placements:
            SeatingArrangement.objects.create(
                plan=plan, student=student, seat_number=seat_counter, row_index=r, column_index=c
            )
            seat_counter += 1

        log_activity(request.user, 'GENERATE_SEATING',
                     f'Generated seating plan #{plan.id} for hall {hall.name} ({len(students)} students, subject={subject_filter})')
        return JsonResponse({'status': 'success', 'message': 'Seating plan generated successfully.', 'plan_id': plan.id})
    return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)


@role_required(['teacher', 'officer', 'super_admin'])
def get_seating_plan(request):
    """
    Returns a seating plan as a 2D grid. Resolve via plan_id, or via
    hall_id + subject (the dropdown flow) - see _resolve_plan_or_error.
    """
    plan, error = _resolve_plan_or_error(request)
    if error:
        return error

    hall = plan.hall
    arrangements = SeatingArrangement.objects.filter(plan=plan).select_related('student').order_by('row_index', 'column_index')

    grid = [[None for _ in range(hall.columns)] for _ in range(hall.rows)]
    for arr in arrangements:
        grid[arr.row_index - 1][arr.column_index - 1] = {
            'seat_number': arr.seat_number,
            'student_id': arr.student.student_id if arr.student else None,
            'student_name': arr.student.name if arr.student else None,
        }

    return JsonResponse({
        'status': 'success',
        'plan_id': plan.id,
        'hall': _hall_to_dict(hall),
        'subject': plan.subject,
        'generated_at': plan.generated_at.isoformat(),
        'grid': grid,
    })


@role_required(['teacher', 'officer', 'super_admin'])
def export_seating_data(request):
    plan, error = _resolve_plan_or_error(request)
    if error:
        return error

    inc_numbers = request.GET.get('inc_numbers') == 'true'
    inc_ids = request.GET.get('inc_ids') == 'true'
    inc_details = request.GET.get('inc_details') == 'true'

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="seating_plan_{plan.hall.name}_{plan.subject}.csv"'

    writer = csv.writer(response)

    header = []
    if inc_numbers: header.append('Seat Number')
    if inc_ids: header.append('Student ID')
    if inc_details:
        header.extend(['Student Name', 'Subject', 'Class'])
    writer.writerow(header)

    arrangements = SeatingArrangement.objects.filter(plan=plan).select_related('student').order_by('seat_number')
    for arr in arrangements:
        row_data = []
        if inc_numbers: row_data.append(arr.seat_number)
        if inc_ids:
            row_data.append(arr.student.student_id if arr.student else 'EMPTY')
        if inc_details:
            if arr.student:
                row_data.extend([arr.student.name, arr.student.subject, arr.student.class_name])
            else:
                row_data.extend(['EMPTY', 'EMPTY', 'EMPTY'])
        writer.writerow(row_data)

    log_activity(request.user, 'EXPORT_SEATING_CSV', f'Exported seating CSV for plan #{plan.id} ({plan.hall.name}, {plan.subject})')
    return response


@role_required(['teacher', 'officer', 'super_admin'])
def export_seating_pdf(request):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm

    plan, error = _resolve_plan_or_error(request)
    if error:
        return error

    hall = plan.hall
    arrangements = SeatingArrangement.objects.filter(plan=plan).select_related('student').order_by('row_index', 'column_index')
    grid = [[None for _ in range(hall.columns)] for _ in range(hall.rows)]
    for arr in arrangements:
        label = arr.student.student_id if arr.student else "EMPTY"
        grid[arr.row_index - 1][arr.column_index - 1] = f"Seat {arr.seat_number}\n{label}"

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph(f"Seating Plan - {hall.name} ({plan.subject})", styles['Title']),
        Paragraph(f"Total Seats: {hall.total_capacity} | Rows: {hall.rows} | Columns: {hall.columns} | Generated: {plan.generated_at:%Y-%m-%d %H:%M}", styles['Normal']),
        Spacer(1, 0.5*cm),
    ]

    table = Table(grid, colWidths=[2.5*cm] * hall.columns)
    table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#E0F7FA')),
    ]))
    elements.append(table)
    doc.build(elements)

    buffer.seek(0)
    log_activity(request.user, 'EXPORT_SEATING_PDF', f'Exported seating PDF for plan #{plan.id} ({hall.name}, {plan.subject})')
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="seating_plan_{hall.name}_{plan.subject}.pdf"'
    return response

# ---------------------------------------------------------------------------
# Manage Account (Super Admin only)
# ---------------------------------------------------------------------------

def _user_to_dict(user):
    profile = getattr(user, 'profile', None)
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'role': profile.role if profile else None,
        'is_active': user.is_active,
        'date_joined': user.date_joined.isoformat(),
    }


@role_required(['super_admin'])
def list_user_accounts(request):
    search = request.GET.get('search', '').strip()
    page_number = request.GET.get('page', 1)

    qs = User.objects.select_related('profile').order_by('username')
    if search:
        qs = qs.filter(Q(username__icontains=search) | Q(email__icontains=search))

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(page_number)

    return JsonResponse({
        'status': 'success',
        'users': [_user_to_dict(u) for u in page_obj],
        'page': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_count': paginator.count,
    })


@role_required(['super_admin'])
def create_user_account(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    username = request.POST.get('username', '').strip()
    email = request.POST.get('email', '').strip()
    password = request.POST.get('password', '')
    role = request.POST.get('role', 'teacher').strip()

    if not username or not password:
        return JsonResponse({'status': 'error', 'message': 'Username and password are required.'}, status=400)

    if role not in dict(Profile.ROLE_CHOICES):
        return JsonResponse({'status': 'error', 'message': 'Invalid role.'}, status=400)

    if User.objects.filter(username=username).exists():
        return JsonResponse({'status': 'error', 'message': 'Username already taken.'}, status=400)

    user = User.objects.create_user(username=username, email=email, password=password)
    user.profile.role = role
    user.profile.save()

    log_activity(request.user, 'CREATE_USER_ACCOUNT', f'Created account {username} with role {role}')
    return JsonResponse({'status': 'success', 'message': 'Account created.', 'user': _user_to_dict(user)})


@role_required(['super_admin'])
def update_user_account(request, user_pk):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    try:
        target = User.objects.get(pk=user_pk)
    except User.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'User not found.'}, status=404)

    email = request.POST.get('email')
    role = request.POST.get('role')
    is_active = request.POST.get('is_active')
    new_password = request.POST.get('password')

    if email is not None:
        target.email = email.strip()
    if is_active is not None:
        target.is_active = is_active == 'true'
    if new_password:
        target.set_password(new_password)
    target.save()

    if role is not None:
        if role not in dict(Profile.ROLE_CHOICES):
            return JsonResponse({'status': 'error', 'message': 'Invalid role.'}, status=400)
        target.profile.role = role
        target.profile.save()

    log_activity(request.user, 'UPDATE_USER_ACCOUNT', f'Updated account {target.username}')
    return JsonResponse({'status': 'success', 'message': 'Account updated.', 'user': _user_to_dict(target)})


@role_required(['super_admin'])
def delete_user_account(request, user_pk):
    if request.method not in ('POST', 'DELETE'):
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    if int(user_pk) == request.user.pk:
        return JsonResponse({'status': 'error', 'message': 'You cannot delete your own account while logged in.'}, status=400)

    try:
        target = User.objects.get(pk=user_pk)
    except User.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'User not found.'}, status=404)

    username = target.username
    target.delete()
    log_activity(request.user, 'DELETE_USER_ACCOUNT', f'Deleted account {username}')
    return JsonResponse({'status': 'success', 'message': f'Account {username} deleted.'})


# ---------------------------------------------------------------------------
# View Audit Logs (Super Admin only)
# ---------------------------------------------------------------------------

@role_required(['super_admin'])
def view_audit_logs(request):
    page_number = request.GET.get('page', 1)
    user_filter = request.GET.get('user', '').strip()
    action_filter = request.GET.get('action', '').strip()

    qs = ActivityLog.objects.select_related('user').all()
    if user_filter:
        qs = qs.filter(user__username__icontains=user_filter)
    if action_filter:
        qs = qs.filter(action__icontains=action_filter)

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(page_number)

    logs = [{
        'id': log.id,
        'user': log.user.username if log.user else 'Unknown',
        'action': log.action,
        'details': log.details,
        'timestamp': log.timestamp.isoformat(),
    } for log in page_obj]

    return JsonResponse({
        'status': 'success',
        'logs': logs,
        'page': page_obj.number,
        'total_pages': paginator.num_pages,
        'total_count': paginator.count,
    })


@role_required(['super_admin'])
def download_audit_logs(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="audit_logs.csv"'
    writer = csv.writer(response)
    writer.writerow(['Timestamp', 'User', 'Action', 'Details'])
    for log in ActivityLog.objects.select_related('user').all():
        writer.writerow([log.timestamp.isoformat(), log.user.username if log.user else 'Unknown', log.action, log.details])
    return response


# ---------------------------------------------------------------------------
# Settings - own profile (all roles)
# ---------------------------------------------------------------------------

@role_required(['teacher', 'officer', 'super_admin'])
def update_own_profile(request):
    if request.method == 'GET':
        return JsonResponse({'status': 'success', 'user': _user_to_dict(request.user)})

    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    user = request.user
    first_name = request.POST.get('first_name')
    last_name = request.POST.get('last_name')
    email = request.POST.get('email')

    if first_name is not None:
        user.first_name = first_name.strip()
    if last_name is not None:
        user.last_name = last_name.strip()
    if email is not None:
        user.email = email.strip()
    user.save()

    log_activity(user, 'UPDATE_OWN_PROFILE', '')
    return JsonResponse({'status': 'success', 'message': 'Profile updated.', 'user': _user_to_dict(user)})


@role_required(['teacher', 'officer', 'super_admin'])
def change_own_password(request):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Method not allowed.'}, status=405)

    user = request.user
    current_password = request.POST.get('current_password', '')
    new_password = request.POST.get('new_password', '')

    if not check_password(current_password, user.password):
        return JsonResponse({'status': 'error', 'message': 'Current password is incorrect.'}, status=400)

    if len(new_password) < 8:
        return JsonResponse({'status': 'error', 'message': 'New password must be at least 8 characters.'}, status=400)

    user.set_password(new_password)
    user.save()
    log_activity(user, 'CHANGE_PASSWORD', '')
    return JsonResponse({'status': 'success', 'message': 'Password updated. Please log in again.'})


# ---------------------------------------------------------------------------
# Manage System Configuration (Super Admin only)
# NOTE: exact scope of this screen wasn't specified anywhere in the SRS or
# mockups - these are reasonable starter fields. Tell me if you want
# different/additional settings here.
# ---------------------------------------------------------------------------

@role_required(['super_admin'])
def system_configuration(request):
    config = SystemConfiguration.load()

    if request.method == 'POST':
        config.enforce_spacing_rules = request.POST.get('enforce_spacing_rules') == 'true'
        config.allow_self_registration = request.POST.get('allow_self_registration') == 'true'
        config.site_announcement = request.POST.get('site_announcement', '').strip()

        active_days = request.POST.get('seating_plan_active_days')
        if active_days is not None:
            try:
                active_days = int(active_days)
                if active_days < 1:
                    raise ValueError
                config.seating_plan_active_days = active_days
            except ValueError:
                return JsonResponse({'status': 'error', 'message': 'seating_plan_active_days must be a positive whole number.'}, status=400)

        config.save()
        log_activity(request.user, 'UPDATE_SYSTEM_CONFIG', '')

    return JsonResponse({
        'status': 'success',
        'config': {
            'enforce_spacing_rules': config.enforce_spacing_rules,
            'allow_self_registration': config.allow_self_registration,
            'site_announcement': config.site_announcement,
            'seating_plan_active_days': config.seating_plan_active_days,
        }
    })


# ---------------------------------------------------------------------------
# Report (Officer + Super Admin)
# NOTE: exact content of this screen wasn't specified - this is a basic
# working summary report. Tell me what you actually want shown and I'll
# adjust.
# ---------------------------------------------------------------------------

@role_required(['officer', 'super_admin'])
def generate_report(request):
    cutoff, active_days = _active_cutoff()
    halls = ExamHall.objects.all()
    hall_summaries = []
    for hall in halls:
        # "Current" occupancy = whatever plans are still active for this hall right now.
        active_plans = SeatingPlan.objects.filter(hall=hall, generated_at__gte=cutoff)
        occupied = SeatingArrangement.objects.filter(plan__in=active_plans, student__isnull=False).count()
        hall_summaries.append({
            'hall_name': hall.name,
            'total_capacity': hall.total_capacity,
            'active_plans': active_plans.count(),
            'occupied_seats': occupied,
        })

    return JsonResponse({
        'status': 'success',
        'report': {
            'total_students': Student.objects.count(),
            'total_halls': halls.count(),
            'total_seating_plans_ever_generated': SeatingPlan.objects.count(),
            'currently_active_plans': SeatingPlan.objects.filter(generated_at__gte=cutoff).count(),
            'halls': hall_summaries,
        }
    })

@api_view(['POST'])
@permission_classes([AllowAny])
def confirm_password_reset_with_code(request):
    email = request.data.get('email')
    code = request.data.get('code')
    new_password = request.data.get('new_password')

    # Basic Validation
    if not all([email, code, new_password]):
        return Response({'status': 'error', 'message': 'Email, code, and new password are required.'}, status=400)

    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return Response({'status': 'error', 'message': 'Invalid user.'}, status=400)

    try:
        # Check if the code exists in the database for this user
        otp_record = PasswordResetOTP.objects.get(user=user, code=code)
        
        # Check if it has been more than 15 minutes
        if not otp_record.is_valid():
            return Response({'status': 'error', 'message': 'This code has expired.'}, status=400)

        # SUCCESS! Change the password
        user.set_password(new_password)
        user.save()

        # Delete the code from the database so it can't be used twice
        otp_record.delete()

        return Response({'status': 'success', 'message': 'Password has been successfully reset!'})

    except PasswordResetOTP.DoesNotExist:
        return Response({'status': 'error', 'message': 'Invalid code. Please try again.'}, status=400)