from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User, Group
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.utils.timezone import make_aware, localtime, is_naive
import json
from django.core.serializers.json import DjangoJSONEncoder

from .models import (
    LabSession, Room, Student, StudentRequest,
    TutorWhitelist, LecturerWhitelist, EmailVerification, Degree, StudentProfile,
)
from .forms import (
    RegistrationEmailForm, VerificationCodeForm,
    CompleteRegistrationForm, StudentCompleteRegistrationForm,
    TutorWhitelistForm, CreateSessionForm, DegreeForm,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def is_admin(user):
    return user.is_superuser or user.is_staff

def is_lecturer(user):
    if is_admin(user):
        return False
    return user.groups.filter(name='Lecturers').exists()

def is_tutor(user):
    if is_admin(user):
        return False
    return user.groups.filter(name='Tutors').exists()

def is_student(user):
    if is_admin(user):
        return False
    return user.groups.filter(name='Students').exists()


# ---------------------------------------------------------------------------
# Public views
# ---------------------------------------------------------------------------

def home(request):
    # bounce logged-in students back to their active room if they have one
    if request.user.is_authenticated and is_student(request.user):
        active = Student.objects.filter(
            user=request.user,
            room__is_active=True,
            room__session__is_active=True,
            left_at__isnull=True,
        ).select_related('room').first()
        if active:
            request.session['student_id'] = active.id
            return redirect('student_view', room_code=active.room.code, student_id=active.id)
    return render(request, 'lab/home.html')


# ---------------------------------------------------------------------------
# Registration — 2-step email verification
# ---------------------------------------------------------------------------

def register(request):
    """Step 1: collect email, validate, send verification code."""
    if request.method == 'POST':
        form = RegistrationEmailForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            verification = EmailVerification.create_for(email)

            # determine role label for the verification email
            if email.endswith('@mail.dcu.ie'):
                role_label = 'Student'
            elif TutorWhitelist.objects.filter(email__iexact=email).exists():
                role_label = 'Tutor'
            else:
                role_label = 'Lecturer'
            try:
                send_mail(
                    subject='LabTutee — Your verification code',
                    message=(
                        f"Hi,\n\n"
                        f"Your LabTutee {role_label} registration code is:\n\n"
                        f"    {verification.code}\n\n"
                        f"This code expires in 15 minutes. Do not share it with anyone.\n\n"
                        f"— LabTutee, DCU"
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                    fail_silently=False,
                )
            except Exception:
                messages.error(request, "Failed to send verification email. Please try again.")
                return render(request, 'lab/register.html', {'form': form})

            request.session['pending_registration_email'] = email
            request.session.pop('code_verified', None)
            messages.success(request, f"A 6-digit code has been sent to {email}.")
            return redirect('register_verify')
    else:
        form = RegistrationEmailForm()
    return render(request, 'lab/register.html', {'form': form})


def register_verify(request):
    """Step 2: verify code, then collect account details."""
    email = request.session.get('pending_registration_email')
    if not email:
        messages.error(request, "Session expired. Please start registration again.")
        return redirect('register')

    try:
        verification = EmailVerification.objects.get(email__iexact=email, is_used=False)
    except EmailVerification.DoesNotExist:
        messages.error(request, "No pending verification found. Please start again.")
        return redirect('register')

    # Determine role — tutor whitelist checked first so @dcu.ie tutors
    # are not incorrectly assigned as lecturers
    if TutorWhitelist.objects.filter(email__iexact=email).exists():
        role_label   = 'Tutor'
        pending_role = 'Tutors'
    elif email.endswith('@dcu.ie') and not email.endswith('@mail.dcu.ie'):
        role_label   = 'Lecturer'
        pending_role = 'Lecturers'
    else:
        role_label   = 'Student'
        pending_role = 'Students'

    is_student_reg = (pending_role == 'Students')
    FormClass = StudentCompleteRegistrationForm if is_student_reg else CompleteRegistrationForm

    code_form    = VerificationCodeForm(request.POST or None, prefix='code')
    details_form = FormClass(request.POST or None, prefix='details')
    code_verified = request.session.get('code_verified', False)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'verify_code':
            if code_form.is_valid():
                entered = code_form.cleaned_data['code']
                if verification.is_expired():
                    messages.error(request, "Your code has expired. Please request a new one.")
                    return redirect('register')
                if verification.attempts >= 5:
                    messages.error(request, "Too many failed attempts. Please start again.")
                    EmailVerification.objects.filter(email__iexact=email).delete()
                    return redirect('register')
                if verification.code != entered:
                    verification.attempts += 1
                    verification.save()
                    remaining = 5 - verification.attempts
                    code_form.add_error('code', f"Incorrect code. {remaining} attempt(s) remaining.")
                else:
                    request.session['code_verified'] = True
                    code_verified = True

        elif action == 'complete' and code_verified:
            if details_form.is_valid():
                user = details_form.save(commit=False)
                user.email      = email
                user.first_name = details_form.cleaned_data['first_name']
                user.last_name  = details_form.cleaned_data['last_name']
                user.username   = user.username.lower()
                user.save()

                group, _ = Group.objects.get_or_create(name=pending_role)
                user.groups.add(group)

                if pending_role == 'Tutors':
                    TutorWhitelist.objects.filter(email__iexact=email).update(is_used=True)
                    LecturerWhitelist.objects.filter(email__iexact=email).update(is_used=True)

                if pending_role == 'Students':
                    StudentProfile.objects.create(
                        user=user,
                        student_id=details_form.cleaned_data['student_id'],
                        degree=details_form.cleaned_data['degree'],
                    )

                verification.is_used = True
                verification.save()

                del request.session['pending_registration_email']
                request.session.pop('code_verified', None)

                login(request, user)
                messages.success(request, f"Welcome, {user.first_name}! Your account has been created.")
                if pending_role == 'Lecturers':
                    return redirect('lecturer_dashboard')
                elif pending_role == 'Tutors':
                    return redirect('tutor_dashboard')
                else:
                    return redirect('student_dashboard')

        elif action == 'resend':
            verification = EmailVerification.create_for(email)
            send_mail(
                subject='LabTutee — Your new verification code',
                message=(
                    f"Your new LabTutee verification code is:\n\n"
                    f"    {verification.code}\n\n"
                    f"This code expires in 15 minutes.\n\n— LabTutee, DCU"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=True,
            )
            request.session.pop('code_verified', None)
            code_verified = False
            messages.success(request, "A new code has been sent.")

    return render(request, 'lab/register_verify.html', {
        'email':         email,
        'code_form':     code_form,
        'details_form':  details_form,
        'code_verified': code_verified,
        'role':          role_label,
        'is_student':    is_student_reg,
    })


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'lab/login.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('home')


# ---------------------------------------------------------------------------
# Student views
# ---------------------------------------------------------------------------

@login_required
def student_dashboard(request):
    if not is_student(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')
    # if already in an active room, send them straight back to it
    active = Student.objects.filter(
        user=request.user,
        room__is_active=True,
        room__session__is_active=True,
        left_at__isnull=True,
    ).select_related('room').first()
    if active:
        request.session['student_id'] = active.id
        return redirect('student_view', room_code=active.room.code, student_id=active.id)
    return render(request, 'lab/student_dashboard.html')


@login_required
def join_session(request):
    if not is_student(request.user):
        messages.error(request, "Only registered students can join rooms.")
        return redirect('home')

    def render_error(error):
        return render(request, 'lab/student_dashboard.html', {'error': error})

    if request.method == 'POST':
        room_code   = request.POST.get('room_code', '').strip()
        seat_number = request.POST.get('seat_number', '').strip()
        student_name = request.user.get_full_name() or request.user.username

        if not all([room_code, seat_number]):
            return render_error('Room code and seat number are required.')

        if not seat_number.isdigit() or not (1 <= int(seat_number) <= 100):
            return render_error('Seat number must be a whole number between 1 and 100.')

        try:
            room = Room.objects.get(code=room_code)
        except Room.DoesNotExist:
            return render_error('Invalid room code. Please check and try again.')

        room.session.check_auto_end()
        room.refresh_from_db()

        if not room.is_active or not room.session.is_active:
            return render_error('This session is no longer active.')

        # if already in this room (and haven't left), just take them back
        existing = Student.objects.filter(user=request.user, room=room, left_at__isnull=True).first()
        if existing:
            request.session['student_id'] = existing.id
            return redirect('student_view', room_code=room.code, student_id=existing.id)

        # block if this seat is already taken by someone else
        seat_taken = Student.objects.filter(
            room=room,
            seat_number=seat_number,
            left_at__isnull=True,
        ).exclude(user=request.user).exists()
        if seat_taken:
            return render_error(f'Seat {seat_number} is already taken. Please choose a different seat.')

        # block joining a second active room
        other = Student.objects.filter(
            user=request.user,
            room__is_active=True,
            room__session__is_active=True,
            left_at__isnull=True,
        ).exclude(room=room).first()
        if other:
            return render_error(
                f'You are already in room {other.room.room_number}. '
                'You can only be in one room at a time.'
            )

        student = Student.objects.create(
            room=room,
            user=request.user,
            name=student_name,
            seat_number=seat_number,
        )
        request.session['student_id'] = student.id
        return redirect('student_view', room_code=room.code, student_id=student.id)

    return redirect('student_dashboard')


@login_required
def leave_room(request, room_code, student_id):
    if request.method == 'POST':
        student = get_object_or_404(Student, id=student_id, user=request.user)
        # cancel any open requests
        StudentRequest.objects.filter(
            room=student.room,
            seat_number=student.seat_number,
            is_resolved=False,
        ).delete()
        # mark as left — keep the record so it appears in CSV/analytics
        student.left_at = timezone.now()
        student.save()
        request.session.pop('student_id', None)
    return redirect('home')


def student_view(request, room_code, student_id):
    room    = get_object_or_404(Room, code=room_code)
    student = get_object_or_404(Student, id=student_id, room=room)
    room.session.check_auto_end()
    room.refresh_from_db()
    if not room.is_active or not room.session.is_active:
        messages.info(request, "This session has been ended.")
        return redirect('join_session')
    existing = StudentRequest.objects.filter(
        room=room, student_name=student.name,
        seat_number=student.seat_number, is_resolved=False
    ).first()
    return render(request, 'lab/student_view.html', {
        'room': room, 'student': student, 'can_raise_hand': existing is None,
    })


@csrf_exempt
def student_hand_action(request, room_code, student_id):
    if request.method == 'POST':
        action  = request.POST.get('action')
        room    = get_object_or_404(Room, code=room_code)
        student = get_object_or_404(Student, id=student_id)
        if action == 'raise_hand':
            StudentRequest.objects.get_or_create(
                room=room, student_name=student.name,
                seat_number=student.seat_number, is_resolved=False)
        elif action == 'lower_hand':
            StudentRequest.objects.filter(
                room=room, student_name=student.name,
                seat_number=student.seat_number, is_resolved=False).delete()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


def check_session_status(request, room_code):
    try:
        room = Room.objects.get(code=room_code)
    except Room.DoesNotExist:
        return JsonResponse({'is_active': False, 'ends_at': None})
    room.session.check_auto_end()
    room.refresh_from_db()
    ends_at_iso = room.session.ends_at.isoformat() if room.session.ends_at else None
    return JsonResponse({
        'is_active': room.is_active and room.session.is_active,
        'ends_at':   ends_at_iso,
    })


# ---------------------------------------------------------------------------
# Tutor views
# ---------------------------------------------------------------------------

@login_required
def tutor_dashboard(request):
    if not is_tutor(request.user):
        messages.error(request, "Access denied. Tutors only.")
        return redirect('home')
    assigned_rooms = request.user.assigned_rooms.select_related('session').filter(
        session__is_active=True)
    return render(request, 'lab/tutor_dashboard.html', {'assigned_rooms': assigned_rooms})


@login_required
def room_view(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    if not is_tutor(request.user) and not is_lecturer(request.user) and not is_admin(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')
    if is_tutor(request.user) and request.user not in room.tutors.all():
        messages.error(request, "You are not assigned to this room.")
        return redirect('tutor_dashboard')
    room.session.check_auto_end()
    room.refresh_from_db()
    return render(request, 'lab/room_view.html', {
        'room':      room,
        'analytics': room.get_detailed_analytics(),
        'students':  room.students.filter(left_at__isnull=True),
    })


@csrf_exempt
@login_required
def claim_request(request, request_id):
    if request.method == 'POST':
        sr = get_object_or_404(StudentRequest, id=request_id)
        if sr.claimed_by and sr.claimed_by != request.user:
            return JsonResponse({'success': False, 'error': 'Already claimed by another tutor.'})
        # block if this tutor already has a different active claim
        existing = StudentRequest.objects.filter(
            claimed_by=request.user, is_resolved=False
        ).exclude(id=sr.id).first()
        if existing:
            return JsonResponse({
                'success': False,
                'error': f'You already have an active claim (seat {existing.seat_number}). Resolve or unclaim it first.'
            })
        sr.claimed_by = request.user
        sr.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@csrf_exempt
@login_required
def unclaim_request(request, request_id):
    if request.method == 'POST':
        sr = get_object_or_404(StudentRequest, id=request_id)
        if sr.claimed_by != request.user:
            return JsonResponse({'success': False, 'error': 'You did not claim this request.'})
        sr.claimed_by = None
        sr.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


@csrf_exempt
@login_required
def resolve_request(request, request_id):
    if request.method == 'POST':
        sr = get_object_or_404(StudentRequest, id=request_id)
        if sr.claimed_by and sr.claimed_by != request.user:
            return JsonResponse({'success': False, 'error': 'Cannot resolve a request claimed by another tutor.'})
        sr.is_resolved  = True
        sr.resolved_by  = request.user
        sr.resolved_at  = timezone.now()
        sr.save()
        return JsonResponse({'success': True})
    return JsonResponse({'success': False}, status=400)


# ---------------------------------------------------------------------------
# Site admin views
# ---------------------------------------------------------------------------

@login_required
def site_admin(request):
    if not is_admin(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')
    lecturers   = User.objects.filter(groups__name='Lecturers').order_by('last_name', 'first_name')
    tutors      = User.objects.filter(groups__name='Tutors').order_by('last_name', 'first_name')
    students    = User.objects.filter(groups__name='Students').select_related(
                      'student_profile__degree').order_by('last_name', 'first_name')
    whitelist   = TutorWhitelist.objects.select_related('added_by').order_by('-added_at')
    sessions     = LabSession.objects.select_related('created_by').prefetch_related('rooms').order_by('-created_at')
    degrees              = Degree.objects.all()
    lecturer_whitelist   = LecturerWhitelist.objects.select_related('added_by').order_by('-added_at')
    degree_form  = DegreeForm()
    active_rooms = (Room.objects
                    .filter(is_active=True, session__is_active=True)
                    .select_related('session__created_by')
                    .prefetch_related('tutors')
                    .order_by('session__session_name', 'room_number'))
    return render(request, 'lab/site_admin.html', {
        'lecturers':    lecturers,
        'tutors':       tutors,
        'students':     students,
        'whitelist':    whitelist,
        'sessions':     sessions,
        'degrees':              degrees,
        'lecturer_whitelist':   lecturer_whitelist,
        'degree_form':  degree_form,
        'active_rooms': active_rooms,
    })


@login_required
def admin_whitelist_add(request):
    if not is_admin(request.user):
        return redirect('home')
    if request.method == 'POST':
        email       = request.POST.get('email', '').strip().lower()
        lecturer_id = request.POST.get('lecturer_id', '').strip()
        if not email.endswith('@dcu.ie') or email.endswith('@mail.dcu.ie'):
            messages.error(request, "Only @dcu.ie addresses can be whitelisted as tutors.")
        elif TutorWhitelist.objects.filter(email__iexact=email).exists():
            messages.error(request, "That email is already on the whitelist.")
        elif User.objects.filter(email__iexact=email).exists():
            messages.error(request, "An account with that email already exists.")
        else:
            lecturer = None
            if lecturer_id:
                try:
                    lecturer = User.objects.get(id=int(lecturer_id), groups__name='Lecturers')
                except (User.DoesNotExist, ValueError):
                    pass
            # No lecturer selected = "All" — use the admin as owner
            if not lecturer:
                lecturer = request.user
            TutorWhitelist.objects.create(email=email, added_by=lecturer)
            messages.success(request, f"{email} whitelisted successfully.")
    return redirect('site_admin')


@login_required
def admin_whitelist_remove(request, entry_id):
    if not is_admin(request.user):
        return redirect('home')
    entry = get_object_or_404(TutorWhitelist, id=entry_id)
    entry.delete()
    messages.success(request, "Whitelist entry removed.")
    return redirect('site_admin')


@login_required
def admin_delete_user(request, user_id):
    if not is_admin(request.user):
        return redirect('home')
    user = get_object_or_404(User, id=user_id)
    if user.is_superuser:
        messages.error(request, "Cannot delete a superuser account.")
        return redirect('site_admin')
    name = user.get_full_name() or user.username
    user.delete()
    messages.success(request, f"User '{name}' has been deleted.")
    return redirect('site_admin')


@login_required
def admin_lecturer_whitelist_add(request):
    if not is_admin(request.user):
        return redirect('home')
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        if not email.endswith('@dcu.ie') or email.endswith('@mail.dcu.ie'):
            messages.error(request, "Only @dcu.ie addresses can be added to the lecturer whitelist.")
        elif LecturerWhitelist.objects.filter(email__iexact=email).exists():
            messages.error(request, f"{email} is already on the lecturer whitelist.")
        else:
            LecturerWhitelist.objects.create(email=email, added_by=request.user)
            messages.success(request, f"{email} added to lecturer whitelist.")
    return redirect('site_admin')


@login_required
def admin_lecturer_whitelist_remove(request, entry_id):
    if not is_admin(request.user):
        return redirect('home')
    entry = get_object_or_404(LecturerWhitelist, id=entry_id)
    email = entry.email
    entry.delete()
    # optionally demote the lecturer to student if already registered
    try:
        lec_user = User.objects.get(email__iexact=email)
        if lec_user.groups.filter(name='Lecturers').exists():
            lec_user.groups.filter(name='Lecturers').delete()
            students_group, _ = Group.objects.get_or_create(name='Students')
            lec_user.groups.add(students_group)
    except User.DoesNotExist:
        pass
    messages.success(request, f"{email} removed from lecturer whitelist.")
    return redirect('site_admin')



@login_required
def admin_degree_add(request):
    if not is_admin(request.user):
        return redirect('home')
    if request.method == 'POST':
        form = DegreeForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f"Degree '{form.cleaned_data['name']}' added.")
        else:
            for error in form.errors.values():
                messages.error(request, error.as_text())
    return redirect('site_admin')


@login_required
def admin_degree_toggle(request, degree_id):
    if not is_admin(request.user):
        return redirect('home')
    degree = get_object_or_404(Degree, id=degree_id)
    degree.is_active = not degree.is_active
    degree.save()
    messages.success(request, f"Degree '{degree.name}' {'enabled' if degree.is_active else 'disabled'}.")
    return redirect('site_admin')


@login_required
def admin_degree_delete(request, degree_id):
    if not is_admin(request.user):
        return redirect('home')
    degree = get_object_or_404(Degree, id=degree_id)
    name = degree.name
    degree.delete()
    messages.success(request, f"Degree '{name}' deleted.")
    return redirect('site_admin')


@login_required
def admin_update_room_tutors(request, room_code):
    if not is_admin(request.user):
        return JsonResponse({'success': False}, status=403)
    room = get_object_or_404(Room, code=room_code)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            tutor_ids = [int(x) for x in data.get('tutor_ids', [])]
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'success': False, 'error': 'Bad data.'}, status=400)
        room.tutors.set(User.objects.filter(id__in=tutor_ids, groups__name='Tutors'))
        return JsonResponse({'success': True, 'tutors': [
            {'id': t.id, 'name': t.get_full_name() or t.username}
            for t in room.tutors.all()
        ]})
    return JsonResponse({'success': False}, status=400)



@login_required
def admin_reset_degrees(request):
    if not is_admin(request.user):
        return redirect('home')
    if request.method == 'POST':
        dcu_degrees = ['BS — Business Studies', 'AF — Accounting and Finance', 'INTB — Business Studies International', 'MINT — Marketing, Innovation and Technology', 'DBI — Digital Business and Innovation', 'EBF — Global Business (France)', 'EBT — Global Business (USA)', 'EBC — Global Business (Canada)', 'EBG — Global Business (Germany)', 'EBS — Global Business (Spain)', 'GG — Gnó agus Gaeilge', 'CES — Common Entry into Science', 'AS — Analytical Science', 'AC — Chemical and Pharmaceutical Sciences', 'BT — Biotechnology', 'EST — Environmental Science and Technology', 'GP — Genetics and Cell Biology', 'PHA — Physics with Biomedical Sciences', 'AP — Applied Physics', 'ACM — Actuarial Mathematics', 'MS — Mathematical Sciences', 'SSH — Sport Science and Health', 'ATT — Athletic Therapy and Training', 'BPY — Psychology', 'BNGN — General Nursing', 'BNPY — Psychiatric Nursing', 'BNID — Intellectual Disability Nursing', "BNCG — Children's and General Nursing (Integrated)", 'HMS — Health and Society', 'CECE — Common Entry into Engineering', 'ME — Mechatronic Engineering', 'BMED — Biomedical Engineering', 'MEM — Mechanical and Manufacturing Engineering', 'ECE — Electronic and Computer Engineering', 'COMSCI — Computer Science', 'DS — Data Science & AI', 'EC — Enterprise Computing', 'BAJH — Bachelor of Arts (Joint Honours)', 'CS — Communication Studies', 'JR — Journalism', 'MMA — Multimedia', 'ALTS — Applied Languages and Translation Studies', 'BCL — Law and Society', 'IR — International Relations', 'BSSCI — Social Sciences and Cultural Innovation', 'GSA — Global Challenges', 'BED — Bachelor of Education (Primary)', 'BECE — Early Childhood Education', 'SE — Science Education', 'PEB — Physical Education with Biology', 'PEM — Physical Education with Mathematics', 'ET — Education and Training', 'ER — Education and Training (Distance/Flexible)']
        Degree.objects.all().delete()
        for name in dcu_degrees:
            Degree.objects.create(name=name)
        messages.success(request, f"Degrees reset. {len(dcu_degrees)} DCU programmes loaded.")
    return redirect('site_admin')



# ---------------------------------------------------------------------------
# Lecturer views
# ---------------------------------------------------------------------------

@login_required
def lecturer_dashboard(request):
    if not is_lecturer(request.user):
        messages.error(request, "Access denied. Lecturers only.")
        return redirect('home')
    for sess in LabSession.objects.filter(created_by=request.user, is_active=True):
        sess.check_auto_end()
    sort = request.GET.get('sort', 'newest')
    order = 'created_at' if sort == 'oldest' else '-created_at'
    sessions = (LabSession.objects.filter(created_by=request.user)
                .prefetch_related('rooms__tutors').order_by(order))
    return render(request, 'lab/lecturer_dashboard.html', {
        'sessions': sessions,
        'sort': sort,
    })


@login_required
def student_analytics(request):
    """Lecturer sees a table of all students who attended their sessions, with stats."""
    if not is_lecturer(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')

    # All sessions belonging to this lecturer
    my_sessions = LabSession.objects.filter(created_by=request.user)

    # Optional filter by a single session
    filter_session_id = request.GET.get('session')
    if filter_session_id:
        try:
            my_sessions = my_sessions.filter(id=int(filter_session_id))
        except (ValueError, TypeError):
            pass

    # Gather all rooms in scope
    room_ids = Room.objects.filter(session__in=my_sessions).values_list('id', flat=True)

    # All Student records that have a linked user account
    student_records = (
        Student.objects
        .filter(room_id__in=room_ids, user__isnull=False)
        .select_related('user__student_profile__degree', 'room__session')
    )

    # Aggregate per user
    stats_by_user = {}
    for record in student_records:
        uid = record.user_id
        if uid not in stats_by_user:
            profile = getattr(record.user, 'student_profile', None)
            stats_by_user[uid] = {
                'user':        record.user,
                'student_id':  profile.student_id if profile else '—',
                'degree':      profile.degree.name if profile and profile.degree else '—',
                'sessions':    set(),
                'requests':    0,
                'resolved':    0,
                'total_mins':  0.0,
            }
        stats_by_user[uid]['sessions'].add(record.room.session_id)

        # Requests for this student in this room
        reqs = StudentRequest.objects.filter(
            room=record.room, student_name=record.name
        )
        stats_by_user[uid]['requests'] += reqs.count()
        resolved = reqs.filter(is_resolved=True)
        stats_by_user[uid]['resolved'] += resolved.count()
        for req in resolved:
            t = req.resolution_time()
            if t:
                stats_by_user[uid]['total_mins'] += t

    # Build final list
    student_stats = []
    for uid, s in stats_by_user.items():
        sessions_count = len(s['sessions'])
        avg_time = round(s['total_mins'] / s['resolved'], 1) if s['resolved'] else 0
        student_stats.append({
            'user':          s['user'],
            'student_id':    s['student_id'],
            'degree':        s['degree'],
            'sessions':      sessions_count,
            'requests':      s['requests'],
            'resolved':      s['resolved'],
            'total_mins':    round(s['total_mins'], 1),
            'avg_time':      avg_time,
        })

    # Sort by most requests (students needing most help first)
    student_stats.sort(key=lambda x: -x['requests'])

    total_requests = sum(s['requests'] for s in student_stats)
    total_resolved = sum(s['resolved'] for s in student_stats)

    all_sessions = LabSession.objects.filter(created_by=request.user).order_by('-created_at')

    return render(request, 'lab/student_analytics.html', {
        'student_stats':     student_stats,
        'all_sessions':      all_sessions,
        'filter_session_id': filter_session_id,
        'total_requests':    total_requests,
        'total_resolved':    total_resolved,
    })


@login_required
def student_detail(request, user_id):
    """Lecturer sees detailed stats for one specific student across all their sessions."""
    if not is_lecturer(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')

    target_user = get_object_or_404(User, id=user_id)
    profile     = getattr(target_user, 'student_profile', None)
    my_sessions = LabSession.objects.filter(created_by=request.user)
    room_ids    = Room.objects.filter(session__in=my_sessions).values_list('id', flat=True)

    records = (
        Student.objects
        .filter(room_id__in=room_ids, user=target_user)
        .select_related('room__session')
        .order_by('-created_at')
    )

    # Per-session breakdown
    session_breakdown = []
    for record in records:
        reqs = StudentRequest.objects.filter(room=record.room, student_name=record.name)
        resolved = reqs.filter(is_resolved=True)
        times = [r.resolution_time() for r in resolved if r.resolution_time()]
        avg = round(sum(times) / len(times), 1) if times else 0
        session_breakdown.append({
            'session_name': record.room.session.session_name,
            'room':         record.room.room_number,
            'date':         record.created_at,
            'requests':     reqs.count(),
            'resolved':     resolved.count(),
            'avg_time':     avg,
            'total_mins':   round(sum(times), 1),
        })

    # Totals
    total_requests = sum(s['requests'] for s in session_breakdown)
    total_resolved = sum(s['resolved'] for s in session_breakdown)
    total_mins     = sum(s['total_mins'] for s in session_breakdown)
    avg_overall    = round(total_mins / total_resolved, 1) if total_resolved else 0

    return render(request, 'lab/student_detail.html', {
        'target_user':       target_user,
        'profile':           profile,
        'session_breakdown': session_breakdown,
        'total_requests':    total_requests,
        'total_resolved':    total_resolved,
        'total_mins':        round(total_mins, 1),
        'avg_overall':       avg_overall,
        'sessions_attended': len(session_breakdown),
    })




@login_required
def manage_whitelist(request):
    if not is_lecturer(request.user) and not is_admin(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')
    form = TutorWhitelistForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            TutorWhitelist.objects.create(
                email=form.cleaned_data['email'],
                added_by=request.user,
            )
            messages.success(request, f"{form.cleaned_data['email']} has been whitelisted.")
            return redirect('manage_whitelist')
        # form invalid — fall through and re-render with errors
    entries = TutorWhitelist.objects.filter(
        Q(added_by=request.user) | Q(added_by__is_superuser=True) | Q(added_by__is_staff=True)
    ).order_by('-added_at').select_related('added_by')
    return render(request, 'lab/whitelist.html', {'form': form, 'entries': entries})


@login_required
def whitelist_entries_json(request):
    """Returns current whitelist entries as JSON for live table refresh."""
    if not is_lecturer(request.user) and not is_admin(request.user):
        return JsonResponse([], safe=False)
    entries = TutorWhitelist.objects.filter(
        Q(added_by=request.user) | Q(added_by__is_superuser=True) | Q(added_by__is_staff=True)
    ).order_by('-added_at').select_related('added_by')
    return JsonResponse([{
        'id':       e.id,
        'email':    e.email,
        'is_used':  e.is_used,
        'is_mine':  e.added_by_id == request.user.id,
        'is_admin': e.added_by.is_superuser or e.added_by.is_staff,
        'added_at': e.added_at.strftime('%d %b %Y'),
        'added_by': e.added_by.get_full_name() or e.added_by.username,
    } for e in entries], safe=False)


@login_required
def admin_whitelist_json(request):
    """Admin-only: full whitelist entries for site admin page polling."""
    if not is_admin(request.user):
        return JsonResponse([], safe=False)
    entries = TutorWhitelist.objects.all().order_by('-added_at').select_related('added_by')
    return JsonResponse([{
        'id':       e.id,
        'email':    e.email,
        'is_used':  e.is_used,
        'added_by': e.added_by.get_full_name() or e.added_by.username,
        'is_admin_owner': e.added_by.is_superuser or e.added_by.is_staff,
        'added_at': e.added_at.strftime('%d %b %Y'),
    } for e in entries], safe=False)


@login_required
def remove_whitelist(request, entry_id):
    if not is_lecturer(request.user) and not is_admin(request.user):
        messages.error(request, "Access denied.")
        return redirect('home')
    entry = get_object_or_404(TutorWhitelist, id=entry_id, added_by=request.user)
    email = entry.email
    entry.delete()
    # if the tutor has already registered, demote them to student
    try:
        tutor_user = User.objects.get(email__iexact=email)
        tutors_group  = Group.objects.get(name='Tutors')
        students_group, _ = Group.objects.get_or_create(name='Students')
        if tutor_user.groups.filter(name='Tutors').exists():
            tutor_user.groups.remove(tutors_group)
            tutor_user.groups.add(students_group)
            messages.success(request, f"{email} removed from whitelist and demoted to student.")
        else:
            messages.success(request, f"{email} removed from whitelist.")
    except User.DoesNotExist:
        messages.success(request, f"{email} removed from whitelist.")
    return redirect('manage_whitelist')


@login_required
def create_session(request):
    if not is_lecturer(request.user):
        messages.error(request, "Only lecturers can create sessions.")
        return redirect('home')
    tutors = User.objects.filter(groups__name='Tutors')
    if request.method == 'POST':
        form = CreateSessionForm(request.POST)
        if form.is_valid():
            lab_session = form.save(commit=False)
            lab_session.created_by = request.user
            # form datetimes are naive — treat them as Dublin local time
            if lab_session.starts_at and is_naive(lab_session.starts_at):
                lab_session.starts_at = make_aware(lab_session.starts_at)
            if lab_session.ends_at and is_naive(lab_session.ends_at):
                lab_session.ends_at = make_aware(lab_session.ends_at)
            lab_session.save()
            room_index = 0
            while True:
                room_number = request.POST.get(f'room_number_{room_index}', '').strip()
                if not room_number:
                    break
                room = Room.objects.create(session=lab_session, room_number=room_number)
                for tid in request.POST.getlist(f'tutors_{room_index}'):
                    try:
                        room.tutors.add(User.objects.get(id=int(tid)))
                    except (User.DoesNotExist, ValueError):
                        pass
                room_index += 1
            if room_index == 0:
                lab_session.delete()
                form.add_error(None, "You must add at least one room.")
            else:
                messages.success(request, f"Session '{lab_session.session_name}' created with {room_index} room(s).")
                return redirect('session_detail', session_id=lab_session.id)
    else:
        form = CreateSessionForm()

    prev_sessions_qs = (
        LabSession.objects.filter(created_by=request.user)
        .prefetch_related('rooms__tutors')
        .order_by('-id')[:20]
    )
    prev_sessions = []
    seen_names = set()
    for s in prev_sessions_qs:
        if s.session_name in seen_names:
            continue
        seen_names.add(s.session_name)
        prev_sessions.append({
            'name':      s.session_name,
            'starts_at': localtime(s.starts_at).strftime('%Y-%m-%dT%H:%M') if s.starts_at else '',
            'ends_at':   localtime(s.ends_at).strftime('%Y-%m-%dT%H:%M')   if s.ends_at   else '',
            'rooms': [
                {'room_number': r.room_number, 'tutor_ids': list(r.tutors.values_list('id', flat=True))}
                for r in s.rooms.all()
            ],
        })

    return render(request, 'lab/create_session.html', {
        'form':              form,
        'tutors':            tutors,
        'prev_sessions':     prev_sessions,
        'prev_sessions_json': json.dumps(prev_sessions, cls=DjangoJSONEncoder),
    })


@login_required
def session_detail(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    lab_session.check_auto_end()
    rooms      = lab_session.rooms.prefetch_related('tutors', 'students', 'requests')
    all_tutors = User.objects.filter(groups__name='Tutors')
    rooms_with_analytics = [
        {'room': room, 'analytics': room.get_detailed_analytics()}
        for room in rooms
    ]
    return render(request, 'lab/session_detail.html', {
        'lab_session':          lab_session,
        'rooms_with_analytics': rooms_with_analytics,
        'analytics':            lab_session.get_analytics(),
        'all_tutors':           all_tutors,
    })


@login_required
def add_room(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    if not lab_session.is_active:
        messages.error(request, "Cannot add rooms to an ended session.")
        return redirect('session_detail', session_id=session_id)
    if request.method == 'POST':
        room_number = request.POST.get('room_number', '').strip()
        if not room_number:
            messages.error(request, "Room number is required.")
            return redirect('session_detail', session_id=session_id)
        room = Room.objects.create(session=lab_session, room_number=room_number)
        for tid in request.POST.getlist('tutors'):
            try:
                room.tutors.add(User.objects.get(id=int(tid)))
            except (User.DoesNotExist, ValueError):
                pass
        messages.success(request, f"Room {room_number} added (code: {room.code}).")
    return redirect('session_detail', session_id=session_id)


@login_required
def update_room_tutors(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    if room.session.created_by != request.user:
        return JsonResponse({'success': False, 'error': 'Access denied.'}, status=403)
    if request.method == 'POST':
        try:
            data      = json.loads(request.body)
            tutor_ids = [int(x) for x in data.get('tutor_ids', [])]
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'success': False, 'error': 'Bad data.'}, status=400)
        room.tutors.set(User.objects.filter(id__in=tutor_ids, groups__name='Tutors'))
        return JsonResponse({'success': True, 'tutors': [
            {'id': t.id, 'name': t.get_full_name() or t.username}
            for t in room.tutors.all()
        ]})
    return JsonResponse({'success': False}, status=400)


@login_required
def end_room(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    if not is_lecturer(request.user) or room.session.created_by != request.user:
        messages.error(request, "Access denied.")
        return redirect('home')
    room.is_active = False
    room.ended_at  = timezone.now()
    room.save()
    messages.success(request, f"Room {room.room_number} has been ended.")
    return redirect('session_detail', session_id=room.session.id)


@login_required
def delete_room(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    if room.session.created_by != request.user:
        messages.error(request, "Access denied.")
        return redirect('home')
    session_id  = room.session.id
    room_number = room.room_number
    room.delete()
    messages.success(request, f"Room {room_number} has been deleted.")
    return redirect('session_detail', session_id=session_id)


@login_required
def end_session(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    lab_session.is_active = False
    lab_session.save()
    now = timezone.now()
    for room in lab_session.rooms.filter(is_active=True):
        room.is_active = False
        room.ended_at  = now
        room.save()
    messages.success(request, f"Session '{lab_session.session_name}' has been ended.")
    return redirect('lecturer_dashboard')


@login_required
def delete_session(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    name = lab_session.session_name
    lab_session.delete()
    messages.success(request, f"Session '{name}' has been permanently deleted.")
    return redirect('lecturer_dashboard')


# ---------------------------------------------------------------------------
# JSON API endpoints
# ---------------------------------------------------------------------------

def get_student_requests(request, room_code):
    try:
        room = Room.objects.get(code=room_code)
    except Room.DoesNotExist:
        return JsonResponse([], safe=False)
    pending = StudentRequest.objects.filter(room=room, is_resolved=False)
    return JsonResponse([
        {
            'id':           req.id,
            'student_name': req.student_name,
            'seat_number':  req.seat_number,
            'raised_at':    req.raised_at.isoformat(),
            'claimed_by': {
                'user_id': req.claimed_by.id,
                'name':    req.claimed_by.get_full_name() or req.claimed_by.username,
            } if req.claimed_by else None,
        }
        for req in pending
    ], safe=False)


def get_students(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    return JsonResponse([
        {
            'name':          s.name,
            'seat_number':   s.seat_number,
            'request_count':  StudentRequest.objects.filter(room=room, student_name=s.name).count(),
            'resolved_count': StudentRequest.objects.filter(room=room, student_name=s.name, is_resolved=True).count(),
        }
        for s in room.students.filter(left_at__isnull=True)
    ], safe=False)


def get_room_analytics(request, room_code):
    room = get_object_or_404(Room, code=room_code)
    return JsonResponse(room.get_detailed_analytics())


@login_required
def get_tutor_rooms(request):
    rooms = request.user.assigned_rooms.select_related('session').filter(
        session__is_active=True, is_active=True)
    data = []
    for room in rooms:
        room.session.check_auto_end()
        room.refresh_from_db()
        if not room.is_active:
            continue
        tutors_qs = list(room.tutors.all())
        data.append({
            'code':          room.code,
            'session_name':  room.session.session_name,
            'room_number':   room.room_number,
            'student_count': room.students.count(),
            'pending_count': StudentRequest.objects.filter(room=room, is_resolved=False).count(),
            'is_active':     room.is_active,
            'tutors':        [t.get_full_name() or t.username for t in tutors_qs],
            'tutor_ids':     [t.id for t in tutors_qs],
            'ends_at':       room.session.ends_at.isoformat() if room.session.ends_at else None,
        })
    return JsonResponse(data, safe=False)


@login_required
def get_all_tutors(request):
    tutors = User.objects.filter(groups__name='Tutors').order_by('first_name', 'last_name')
    return JsonResponse([
        {'id': t.id, 'name': t.get_full_name() or t.username, 'email': t.email}
        for t in tutors
    ], safe=False)
import csv
from django.http import HttpResponse


@login_required
def download_student_analytics_csv(request):
    if not is_lecturer(request.user):
        return redirect('home')

    my_sessions = LabSession.objects.filter(created_by=request.user)
    filter_session_id = request.GET.get('session')
    if filter_session_id:
        try:
            my_sessions = my_sessions.filter(id=int(filter_session_id))
        except (ValueError, TypeError):
            pass

    room_ids = Room.objects.filter(session__in=my_sessions).values_list('id', flat=True)
    student_records = (
        Student.objects
        .filter(room_id__in=room_ids, user__isnull=False)
        .select_related('user__student_profile__degree', 'room__session')
    )

    stats_by_user = {}
    for record in student_records:
        uid = record.user_id
        if uid not in stats_by_user:
            profile = getattr(record.user, 'student_profile', None)
            stats_by_user[uid] = {
                'user':       record.user,
                'student_id': profile.student_id if profile else '',
                'degree':     profile.degree.name if profile and profile.degree else '',
                'sessions':   set(),
                'requests':   0,
                'resolved':   0,
                'total_mins': 0.0,
            }
        stats_by_user[uid]['sessions'].add(record.room.session_id)
        reqs = StudentRequest.objects.filter(room=record.room, student_name=record.name)
        stats_by_user[uid]['requests'] += reqs.count()
        resolved = reqs.filter(is_resolved=True)
        stats_by_user[uid]['resolved'] += resolved.count()
        for req in resolved:
            t = req.resolution_time()
            if t:
                stats_by_user[uid]['total_mins'] += t

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="student_analytics.csv"'
    writer = csv.writer(response)
    writer.writerow(['Name', 'Email', 'Student ID', 'Degree', 'Sessions Attended',
                     'Requests Made', 'Requests Resolved', 'Total Tutor Time (min)', 'Avg Time (min)'])
    for uid, s in stats_by_user.items():
        avg = round(s['total_mins'] / s['resolved'], 1) if s['resolved'] else 0
        writer.writerow([
            s['user'].get_full_name() or s['user'].username,
            s['user'].email,
            s['student_id'],
            s['degree'],
            len(s['sessions']),
            s['requests'],
            s['resolved'],
            round(s['total_mins'], 1),
            avg,
        ])
    return response


@login_required
def download_session_csv(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)

    response = HttpResponse(content_type='text/csv')
    filename = f"{lab_session.session_name.replace(' ', '_')}_results.csv"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    writer.writerow(['Room', 'Student Name', 'Seat Number', 'Joined',
                     'Requests Made', 'Requests Resolved',
                     'Total Tutor Time (min)', 'Avg Time (min)'])

    for room in lab_session.rooms.prefetch_related('students').all():
        for student in room.students.all():
            # match by seat+name to catch students who never made a request too
            reqs = StudentRequest.objects.filter(
                room=room,
                seat_number=student.seat_number,
            )
            resolved = reqs.filter(is_resolved=True)
            times = [r.resolution_time() for r in resolved if r.resolution_time()]
            total = round(sum(times), 1) if times else 0
            avg   = round(total / len(times), 1) if times else 0
            writer.writerow([
                room.room_number,
                student.name,
                student.seat_number,
                'Yes',
                reqs.count(),
                resolved.count(),
                total,
                avg,
            ])
    return response

@login_required
def edit_session_name(request, session_id):
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    if request.method == 'POST':
        name = request.POST.get('session_name', '').strip()
        if name:
            lab_session.session_name = name
            lab_session.save()
            return JsonResponse({'success': True, 'name': name})
        return JsonResponse({'success': False, 'error': 'Name cannot be empty.'})
    return JsonResponse({'success': False}, status=400)

@login_required
def session_room_stats(request, session_id):
    """returns live per-room stats for the session detail page"""
    lab_session = get_object_or_404(LabSession, id=session_id, created_by=request.user)
    lab_session.check_auto_end()
    data = {}
    for room in lab_session.rooms.prefetch_related('students', 'requests'):
        reqs = room.requests.all()
        resolved = reqs.filter(is_resolved=True)
        avg = 0
        if resolved.exists():
            times = [
                (r.resolved_at - r.raised_at).total_seconds() / 60
                for r in resolved.filter(resolved_at__isnull=False)
            ]
            avg = round(sum(times) / len(times), 1) if times else 0
        data[room.code] = {
            'students': room.students.filter(left_at__isnull=True).count(),
            'total_requests': reqs.count(),
            'resolved': resolved.count(),
            'avg_min': avg,
            'is_active': room.is_active,
        }
    return JsonResponse({'rooms': data, 'session_active': lab_session.is_active})


@login_required
def lecturer_dashboard_stats(request):
    if not is_lecturer(request.user):
        return JsonResponse({'error': 'forbidden'}, status=403)
    sessions = LabSession.objects.filter(created_by=request.user, is_active=True).prefetch_related('rooms__students', 'rooms__requests')
    data = {}
    for session in sessions:
        for room in session.rooms.all():
            data[room.code] = {
                'students': room.students.filter(left_at__isnull=True).count(),
                'pending':  room.requests.filter(is_resolved=False).count(),
                'resolved': room.requests.filter(is_resolved=True).count(),
            }
    return JsonResponse(data)


def get_session_info(request, session_id):
    # lightweight endpoint — returns session name and active state for live polling
    try:
        lab_session = LabSession.objects.get(id=session_id)
    except LabSession.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)
    return JsonResponse({'name': lab_session.session_name, 'is_active': lab_session.is_active})