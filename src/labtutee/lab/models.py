from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import random
import string


class LabSession(models.Model):
    session_name = models.CharField(max_length=100)
    created_by   = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_sessions')
    created_at   = models.DateTimeField(auto_now_add=True)
    is_active    = models.BooleanField(default=True)
    starts_at    = models.DateTimeField(null=True, blank=True)
    ends_at      = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.session_name

    def check_auto_end(self):
        # closes the session and all rooms if the end time has passed
        if self.is_active and self.ends_at and timezone.now() >= self.ends_at:
            self.is_active = False
            self.save()
            now = timezone.now()
            for room in self.rooms.filter(is_active=True):
                room.is_active = False
                room.ended_at  = now
                room.save()
            return True
        return False

    def get_analytics(self):
        total_requests    = 0
        resolved_requests = 0
        resolved_times    = []
        for room in self.rooms.all():
            requests = StudentRequest.objects.filter(room=room)
            total_requests    += requests.count()
            resolved_requests += requests.filter(is_resolved=True).count()
            for req in requests.filter(is_resolved=True):
                t = req.resolution_time()
                if t is not None:
                    resolved_times.append(t)
        return {
            'total_requests':          total_requests,
            'resolved_requests':       resolved_requests,
            'unresolved_requests':     total_requests - resolved_requests,
            'average_resolution_time': (
                round(sum(resolved_times) / len(resolved_times), 2)
                if resolved_times else 0
            ),
        }


class Room(models.Model):
    session                 = models.ForeignKey(LabSession, on_delete=models.CASCADE, related_name='rooms')
    room_number             = models.CharField(max_length=20)
    code                    = models.CharField(max_length=6, unique=True, blank=True)
    tutors                  = models.ManyToManyField(User, related_name='assigned_rooms', blank=True)
    is_active               = models.BooleanField(default=True)
    average_resolution_time = models.PositiveIntegerField(default=3)
    ended_at                = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        # generate a unique 6-digit code if one isn't set yet
        if not self.code:
            while True:
                code = ''.join(random.choices(string.digits, k=6))
                if not Room.objects.filter(code=code).exists():
                    self.code = code
                    break
        super().save(*args, **kwargs)

    def get_analytics(self):
        requests = StudentRequest.objects.filter(room=self)
        total    = requests.count()
        resolved = requests.filter(is_resolved=True).count()
        times    = [
            r.resolution_time() for r in requests.filter(is_resolved=True)
            if r.resolution_time() is not None
        ]
        return {
            'total_requests':          total,
            'resolved_requests':       resolved,
            'unresolved_requests':     total - resolved,
            'average_resolution_time': (
                round(sum(times) / len(times), 2) if times else self.average_resolution_time
            ),
        }

    def get_detailed_analytics(self):
        base         = self.get_analytics()
        student_stats = {}
        for req in StudentRequest.objects.filter(room=self):
            key = f"{req.student_name} (Seat {req.seat_number})"
            if key not in student_stats:
                student_stats[key] = {'total': 0, 'resolved': 0}
            student_stats[key]['total'] += 1
            if req.is_resolved:
                student_stats[key]['resolved'] += 1
        tutor_stats = {}
        for req in StudentRequest.objects.filter(room=self, is_resolved=True).select_related('resolved_by'):
            if req.resolved_by:
                name = req.resolved_by.get_full_name() or req.resolved_by.username
                tutor_stats[name] = tutor_stats.get(name, 0) + 1
        base['student_stats'] = [
            {'name': k, 'total': v['total'], 'resolved': v['resolved']}
            for k, v in sorted(student_stats.items(), key=lambda x: -x[1]['total'])
        ]
        base['tutor_stats'] = [
            {'name': k, 'resolved': v}
            for k, v in sorted(tutor_stats.items(), key=lambda x: -x[1])
        ]
        return base

    def __str__(self):
        return f"{self.session.session_name} - Room {self.room_number}"


class Student(models.Model):
    room        = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='students')
    user        = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='lab_sessions_attended')
    name        = models.CharField(max_length=100)
    seat_number = models.CharField(max_length=10)
    created_at  = models.DateTimeField(auto_now_add=True)
    left_at     = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} (Seat {self.seat_number}) in {self.room}"


class StudentRequest(models.Model):
    room         = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='requests')
    student_name = models.CharField(max_length=100)
    seat_number  = models.CharField(max_length=10)
    raised_at    = models.DateTimeField(auto_now_add=True)
    is_resolved  = models.BooleanField(default=False)
    resolved_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='resolved_requests')
    resolved_at  = models.DateTimeField(null=True, blank=True)
    claimed_by   = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='claimed_requests')

    def resolution_time(self):
        if self.is_resolved and self.resolved_at:
            return (self.resolved_at - self.raised_at).total_seconds() / 60
        return None

    def __str__(self):
        return f"{self.student_name} (Seat {self.seat_number}) in {self.room}"


# models used for secure registration

class LecturerWhitelist(models.Model):
    """A @dcu.ie email that the admin has approved for lecturer registration."""
    email    = models.EmailField(unique=True)
    added_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='whitelisted_lecturers')
    added_at = models.DateTimeField(auto_now_add=True)
    is_used  = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.email} (added by {self.added_by.get_full_name() or self.added_by.username})"


class TutorWhitelist(models.Model):
    # lecturers add emails here so only approved tutors can register
    email    = models.EmailField(unique=True)
    added_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='whitelisted_tutors')
    added_at = models.DateTimeField(auto_now_add=True)
    is_used  = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.email} (whitelisted by {self.added_by.get_full_name() or self.added_by.username})"


class EmailVerification(models.Model):
    # holds the 6-digit code sent during registration, expires after 15 mins
    email      = models.EmailField()
    code       = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used    = models.BooleanField(default=False)
    attempts   = models.PositiveIntegerField(default=0)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def is_valid(self, code):
        return (
            not self.is_used
            and not self.is_expired()
            and self.attempts < 5
            and self.code == code
        )

    @classmethod
    def create_for(cls, email):
        cls.objects.filter(email__iexact=email).delete()
        code = ''.join(random.choices(string.digits, k=6))
        return cls.objects.create(
            email=email,
            code=code,
            expires_at=timezone.now() + timezone.timedelta(minutes=15),
        )

    def __str__(self):
        return f"Verification for {self.email}"


class Degree(models.Model):
    # degree names managed by admin, shown as a dropdown during student registration
    name       = models.CharField(max_length=200, unique=True)
    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    # extra student info collected at registration
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    student_id = models.CharField(max_length=20, unique=True)
    degree     = models.ForeignKey(Degree, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} — {self.student_id}"