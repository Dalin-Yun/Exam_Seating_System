from django.db import models
from django.contrib.auth.models import User
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Profile(models.Model):
    ROLE_CHOICES = [
        ('teacher', 'Teacher'),
        ('officer', 'Examination Officer'),
        ('super_admin', 'Super Admin'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='teacher')

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

class LoginHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_logs')
    login_time = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} - {self.login_time}"

class ExamHall(models.Model):
    name = models.CharField(max_length=100, unique=True)
    rows = models.IntegerField()
    columns = models.IntegerField()

    @property
    def total_capacity(self):
        return self.rows * self.columns

    def __str__(self):
        return f"{self.name} ({self.total_capacity} Seats)"

class Student(models.Model):
    student_id = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    subject = models.CharField(max_length=100)
    class_name = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.student_id} - {self.name}"

class SeatingPlan(models.Model):
    """
    One row per seating-generation event. Replaces the old approach of
    deleting/recreating arrangements in place - now every generation is a
    permanent record. Whether it's currently shown in the UI is calculated
    from `generated_at` + SystemConfiguration.seating_plan_active_days,
    not stored as a flag - so nothing is ever deleted, only hidden.
    """
    hall = models.ForeignKey(ExamHall, on_delete=models.CASCADE, related_name='seating_plans')
    subject = models.CharField(max_length=100)
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-generated_at']

    def is_active(self, active_days=7):
        from django.utils import timezone
        from datetime import timedelta
        return (timezone.now() - self.generated_at) <= timedelta(days=active_days)

    def __str__(self):
        return f"{self.hall.name} - {self.subject} - {self.generated_at:%Y-%m-%d %H:%M}"


class SeatingArrangement(models.Model):
    plan = models.ForeignKey(SeatingPlan, on_delete=models.CASCADE, related_name='seats')
    # ForeignKey (not OneToOne!) - the same student can appear across multiple
    # plans over time (different subjects, different weeks of regeneration).
    student = models.ForeignKey(Student, on_delete=models.CASCADE, null=True, blank=True)
    seat_number = models.IntegerField()
    row_index = models.IntegerField()
    column_index = models.IntegerField()

    class Meta:
        unique_together = ('plan', 'row_index', 'column_index')

    def __str__(self):
        assigned_to = self.student.student_id if self.student else "EMPTY"
        return f"{self.plan} | Seat {self.seat_number} -> {assigned_to}"


class ActivityLog(models.Model):
    """
    General-purpose audit log. LoginHistory already covers logins specifically;
    this covers everything else a Super Admin needs to track: student edits,
    seating generation, exports, account management, etc.
    """
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='activity_logs')
    action = models.CharField(max_length=100)
    details = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        who = self.user.username if self.user else "Unknown user"
        return f"{who} - {self.action} - {self.timestamp}"


class SystemConfiguration(models.Model):
    """
    Single-row global settings table for Super Admin's 'Manage System Configuration'
    screen. Scope for this screen wasn't specified in the SRS/mockups, so these
    fields are a reasonable starting point - tell me if you want different ones.
    """
    enforce_spacing_rules = models.BooleanField(
        default=False,
        help_text="If enabled, seating generation avoids placing same-class students adjacently."
    )
    allow_self_registration = models.BooleanField(
        default=True,
        help_text="If disabled, the public Register page is turned off; Super Admin creates all accounts manually."
    )
    site_announcement = models.CharField(
        max_length=255, blank=True,
        help_text="Optional banner message shown to all users (e.g. 'Exams start Monday')."
    )
    seating_plan_active_days = models.PositiveIntegerField(
        default=7,
        help_text="Number of days a generated seating plan stays visible in dropdowns/views. "
                   "After this, it's hidden from everyone's interface but the data stays in the database permanently."
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "System Configuration"

    @classmethod
    def load(cls):
        """Always returns the single config row, creating it on first use."""
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
    
class PasswordResetOTP(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_valid(self):
        # The code expires after 5 minutes
        expiration_time = self.created_at + timezone.timedelta(minutes=5)
        return timezone.now() < expiration_time