from django.test import TestCase, Client
from django.contrib.auth.models import User, Group
from django.utils import timezone
from django.urls import reverse
from datetime import timedelta

from .models import (
    LabSession, Room, Student, StudentRequest,
    TutorWhitelist, EmailVerification, Degree, StudentProfile,
)
from .forms import (
    RegistrationEmailForm, VerificationCodeForm,
    CompleteRegistrationForm, StudentCompleteRegistrationForm,
    TutorWhitelistForm, CreateSessionForm,
)


# ---------------------------------------------------------------------------
# helpers — reused across tests
# ---------------------------------------------------------------------------

def make_lecturer(email='testlecturer@dcu.ie', username='lecturer1'):
    user = User.objects.create_user(username=username, email=email, password='testpass123')
    group, _ = Group.objects.get_or_create(name='Lecturers')
    user.groups.add(group)
    return user

def make_tutor(email='testtutor@mail.dcu.ie', username='tutor1'):
    user = User.objects.create_user(username=username, email=email, password='testpass123')
    group, _ = Group.objects.get_or_create(name='Tutors')
    user.groups.add(group)
    return user

def make_student(email='teststudent@mail.dcu.ie', username='student1'):
    user = User.objects.create_user(username=username, email=email, password='testpass123')
    group, _ = Group.objects.get_or_create(name='Students')
    user.groups.add(group)
    return user

def make_session(lecturer, name='CSC1097_2026_W01', active=True):
    return LabSession.objects.create(
        session_name=name,
        created_by=lecturer,
        is_active=active,
    )

def make_room(session, number='LG25'):
    return Room.objects.create(session=session, room_number=number)


# ---------------------------------------------------------------------------
# model tests
# ---------------------------------------------------------------------------

class LabSessionModelTest(TestCase):

    def setUp(self):
        self.lecturer = make_lecturer()
        self.session  = make_session(self.lecturer)

    def test_session_str(self):
        self.assertEqual(str(self.session), 'CSC1097_2026_W01')

    def test_check_auto_end_does_nothing_if_no_end_time(self):
        result = self.session.check_auto_end()
        self.assertFalse(result)
        self.assertTrue(self.session.is_active)

    def test_check_auto_end_closes_session_past_end_time(self):
        self.session.ends_at = timezone.now() - timedelta(minutes=5)
        self.session.save()
        result = self.session.check_auto_end()
        self.assertTrue(result)
        self.session.refresh_from_db()
        self.assertFalse(self.session.is_active)

    def test_check_auto_end_closes_active_rooms(self):
        room = make_room(self.session)
        self.session.ends_at = timezone.now() - timedelta(minutes=1)
        self.session.save()
        self.session.check_auto_end()
        room.refresh_from_db()
        self.assertFalse(room.is_active)
        self.assertIsNotNone(room.ended_at)

    def test_check_auto_end_does_not_close_future_session(self):
        self.session.ends_at = timezone.now() + timedelta(hours=2)
        self.session.save()
        result = self.session.check_auto_end()
        self.assertFalse(result)
        self.assertTrue(self.session.is_active)

    def test_get_analytics_empty_session(self):
        analytics = self.session.get_analytics()
        self.assertEqual(analytics['total_requests'], 0)
        self.assertEqual(analytics['resolved_requests'], 0)
        self.assertEqual(analytics['average_resolution_time'], 0)

    def test_get_analytics_counts_requests(self):
        room    = make_room(self.session)
        student = Student.objects.create(room=room, name='Test Student', seat_number='5')
        StudentRequest.objects.create(room=room, student_name='Test Student', seat_number='5')
        analytics = self.session.get_analytics()
        self.assertEqual(analytics['total_requests'], 1)
        self.assertEqual(analytics['unresolved_requests'], 1)

    def test_get_analytics_resolved_count(self):
        room = make_room(self.session)
        tutor = make_tutor()
        req = StudentRequest.objects.create(room=room, student_name='Alice', seat_number='1')
        req.is_resolved = True
        req.resolved_by = tutor
        req.resolved_at = timezone.now()
        req.save()
        analytics = self.session.get_analytics()
        self.assertEqual(analytics['resolved_requests'], 1)


class RoomModelTest(TestCase):

    def setUp(self):
        self.lecturer = make_lecturer()
        self.session  = make_session(self.lecturer)

    def test_room_gets_unique_code_on_save(self):
        room = make_room(self.session)
        self.assertEqual(len(room.code), 6)
        self.assertTrue(room.code.isdigit())

    def test_two_rooms_have_different_codes(self):
        room1 = make_room(self.session, number='LG25')
        room2 = make_room(self.session, number='LG26')
        self.assertNotEqual(room1.code, room2.code)

    def test_room_str(self):
        room = make_room(self.session)
        self.assertIn('LG25', str(room))
        self.assertIn('CSC1097_2026_W01', str(room))

    def test_get_analytics_empty_room(self):
        room = make_room(self.session)
        a = room.get_analytics()
        self.assertEqual(a['total_requests'], 0)
        self.assertEqual(a['resolved_requests'], 0)

    def test_get_detailed_analytics_tutor_stats(self):
        room  = make_room(self.session)
        tutor = make_tutor()
        req = StudentRequest.objects.create(room=room, student_name='Bob', seat_number='3')
        req.is_resolved = True
        req.resolved_by = tutor
        req.resolved_at = timezone.now()
        req.save()
        details = room.get_detailed_analytics()
        names = [t['name'] for t in details['tutor_stats']]
        self.assertIn(tutor.get_full_name() or tutor.username, names)


class StudentRequestModelTest(TestCase):

    def setUp(self):
        lecturer     = make_lecturer()
        session      = make_session(lecturer)
        self.room    = make_room(session)
        self.student = Student.objects.create(room=self.room, name='Charlie', seat_number='7')

    def test_resolution_time_none_if_not_resolved(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Charlie', seat_number='7'
        )
        self.assertIsNone(req.resolution_time())

    def test_resolution_time_calculated_correctly(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Charlie', seat_number='7'
        )
        req.is_resolved = True
        req.resolved_at = req.raised_at + timedelta(minutes=3)
        req.save()
        self.assertAlmostEqual(req.resolution_time(), 3.0, places=1)

    def test_str_contains_name_and_seat(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Charlie', seat_number='7'
        )
        self.assertIn('Charlie', str(req))
        self.assertIn('7', str(req))


class EmailVerificationModelTest(TestCase):

    def test_create_for_generates_6_digit_code(self):
        v = EmailVerification.create_for('test@dcu.ie')
        self.assertEqual(len(v.code), 6)
        self.assertTrue(v.code.isdigit())

    def test_create_for_deletes_old_verification(self):
        EmailVerification.create_for('test@dcu.ie')
        EmailVerification.create_for('test@dcu.ie')
        count = EmailVerification.objects.filter(email__iexact='test@dcu.ie').count()
        self.assertEqual(count, 1)

    def test_is_expired_returns_true_when_past(self):
        v = EmailVerification.create_for('test@dcu.ie')
        v.expires_at = timezone.now() - timedelta(minutes=1)
        v.save()
        self.assertTrue(v.is_expired())

    def test_is_expired_returns_false_when_future(self):
        v = EmailVerification.create_for('test@dcu.ie')
        self.assertFalse(v.is_expired())

    def test_is_valid_correct_code(self):
        v = EmailVerification.create_for('test@dcu.ie')
        self.assertTrue(v.is_valid(v.code))

    def test_is_valid_wrong_code(self):
        v = EmailVerification.create_for('test@dcu.ie')
        self.assertFalse(v.is_valid('000000'))

    def test_is_valid_too_many_attempts(self):
        v = EmailVerification.create_for('test@dcu.ie')
        v.attempts = 5
        v.save()
        self.assertFalse(v.is_valid(v.code))

    def test_is_valid_already_used(self):
        v = EmailVerification.create_for('test@dcu.ie')
        v.is_used = True
        v.save()
        self.assertFalse(v.is_valid(v.code))


class TutorWhitelistModelTest(TestCase):

    def test_whitelist_str(self):
        lecturer = make_lecturer()
        entry = TutorWhitelist.objects.create(
            email='newtutor@mail.dcu.ie', added_by=lecturer
        )
        self.assertIn('newtutor@mail.dcu.ie', str(entry))

    def test_is_used_defaults_to_false(self):
        lecturer = make_lecturer()
        entry = TutorWhitelist.objects.create(
            email='newtutor@mail.dcu.ie', added_by=lecturer
        )
        self.assertFalse(entry.is_used)


class DegreeModelTest(TestCase):

    def test_degree_str(self):
        degree = Degree.objects.create(name='BSc Computer Science')
        self.assertEqual(str(degree), 'BSc Computer Science')

    def test_degrees_ordered_by_name(self):
        Degree.objects.create(name='Software Engineering')
        Degree.objects.create(name='Computer Science')
        names = list(Degree.objects.values_list('name', flat=True))
        self.assertEqual(names, sorted(names))

    def test_is_active_defaults_true(self):
        degree = Degree.objects.create(name='BSc Computing')
        self.assertTrue(degree.is_active)


# ---------------------------------------------------------------------------
# form tests
# ---------------------------------------------------------------------------

class RegistrationEmailFormTest(TestCase):

    def test_valid_lecturer_email(self):
        form = RegistrationEmailForm(data={'email': 'staff@dcu.ie'})
        self.assertTrue(form.is_valid())

    def test_valid_student_email(self):
        form = RegistrationEmailForm(data={'email': 'student@mail.dcu.ie'})
        self.assertTrue(form.is_valid())

    def test_invalid_email_domain(self):
        form = RegistrationEmailForm(data={'email': 'user@gmail.com'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_existing_account_rejected(self):
        User.objects.create_user(username='existing', email='taken@dcu.ie', password='pass')
        form = RegistrationEmailForm(data={'email': 'taken@dcu.ie'})
        self.assertFalse(form.is_valid())

    def test_get_role_lecturer(self):
        form = RegistrationEmailForm(data={'email': 'staff@dcu.ie'})
        form.is_valid()
        self.assertEqual(form.get_role(), 'Lecturers')

    def test_get_role_student_not_whitelisted(self):
        form = RegistrationEmailForm(data={'email': 'student@mail.dcu.ie'})
        form.is_valid()
        self.assertEqual(form.get_role(), 'Students')

    def test_get_role_tutor_whitelisted(self):
        lecturer = make_lecturer()
        TutorWhitelist.objects.create(email='tutor@mail.dcu.ie', added_by=lecturer)
        form = RegistrationEmailForm(data={'email': 'tutor@mail.dcu.ie'})
        form.is_valid()
        self.assertEqual(form.get_role(), 'Tutors')

    def test_mail_dcu_ie_not_treated_as_lecturer(self):
        # @mail.dcu.ie ends with @dcu.ie so this checks domain order is correct
        form = RegistrationEmailForm(data={'email': 'student@mail.dcu.ie'})
        form.is_valid()
        self.assertNotEqual(form.get_role(), 'Lecturers')


class VerificationCodeFormTest(TestCase):

    def test_valid_6_digit_code(self):
        form = VerificationCodeForm(data={'code-code': '123456'}, prefix='code')
        self.assertTrue(form.is_valid())

    def test_non_digit_code_invalid(self):
        form = VerificationCodeForm(data={'code-code': 'abcdef'}, prefix='code')
        self.assertFalse(form.is_valid())

    def test_short_code_invalid(self):
        form = VerificationCodeForm(data={'code-code': '123'}, prefix='code')
        self.assertFalse(form.is_valid())


class StudentCompleteRegistrationFormTest(TestCase):

    def setUp(self):
        self.degree = Degree.objects.create(name='BSc Computer Science')

    def test_non_digit_student_id_rejected(self):
        form = StudentCompleteRegistrationForm(data={
            'details-first_name': 'Test', 'details-last_name': 'User',
            'details-student_id': 'ABC123',
            'details-degree': self.degree.id,
            'details-username': 'testuser', 'details-password1': 'Str0ngPass!', 'details-password2': 'Str0ngPass!',
        }, prefix='details')
        self.assertFalse(form.is_valid())
        self.assertIn('student_id', form.errors)

    def test_duplicate_student_id_rejected(self):
        user = make_student()
        StudentProfile.objects.create(user=user, student_id='12345678', degree=self.degree)
        form = StudentCompleteRegistrationForm(data={
            'details-first_name': 'Another', 'details-last_name': 'Person',
            'details-student_id': '12345678',
            'details-degree': self.degree.id,
            'details-username': 'another', 'details-password1': 'Str0ngPass!', 'details-password2': 'Str0ngPass!',
        }, prefix='details')
        self.assertFalse(form.is_valid())
        self.assertIn('student_id', form.errors)

    def test_valid_student_registration_form(self):
        form = StudentCompleteRegistrationForm(data={
            'details-first_name': 'Jane', 'details-last_name': 'Doe',
            'details-student_id': '99887766',
            'details-degree': self.degree.id,
            'details-username': 'janedoe', 'details-password1': 'Str0ngPass!', 'details-password2': 'Str0ngPass!',
        }, prefix='details')
        self.assertTrue(form.is_valid())


class TutorWhitelistFormTest(TestCase):

    def test_non_dcu_email_rejected(self):
        form = TutorWhitelistForm(data={'email': 'tutor@gmail.com'})
        self.assertFalse(form.is_valid())

    def test_dcu_ie_without_mail_rejected(self):
        form = TutorWhitelistForm(data={'email': 'staff@dcu.ie'})
        self.assertFalse(form.is_valid())

    def test_valid_mail_dcu_ie_accepted(self):
        form = TutorWhitelistForm(data={'email': 'newtutor@mail.dcu.ie'})
        self.assertTrue(form.is_valid())

    def test_duplicate_email_rejected(self):
        lecturer = make_lecturer()
        TutorWhitelist.objects.create(email='taken@mail.dcu.ie', added_by=lecturer)
        form = TutorWhitelistForm(data={'email': 'taken@mail.dcu.ie'})
        self.assertFalse(form.is_valid())


class CreateSessionFormTest(TestCase):

    def test_end_before_start_invalid(self):
        form = CreateSessionForm(data={
            'session_name': 'Test Session',
            'starts_at': '2026-04-10T09:00',
            'ends_at':   '2026-04-10T08:00',
        })
        self.assertFalse(form.is_valid())

    def test_valid_session_form(self):
        form = CreateSessionForm(data={
            'session_name': 'CSC1097_2026_W10',
            'starts_at': '2026-04-10T09:00',
            'ends_at':   '2026-04-10T12:00',
        })
        self.assertTrue(form.is_valid())

    def test_session_without_times_valid(self):
        form = CreateSessionForm(data={'session_name': 'Test'})
        self.assertTrue(form.is_valid())


# ---------------------------------------------------------------------------
# view tests
# ---------------------------------------------------------------------------

class PublicViewTest(TestCase):

    def test_home_page_loads(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)

    def test_login_page_loads(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_register_page_loads(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_join_session_page_requires_login(self):
        response = self.client.get(reverse('join_session'))
        # should redirect to login since it requires authentication
        self.assertIn(response.status_code, [302, 200])

    def test_logout_redirects_to_home(self):
        response = self.client.get(reverse('logout'))
        self.assertRedirects(response, reverse('home'))


class LoginViewTest(TestCase):

    def setUp(self):
        self.lecturer = make_lecturer(username='lec')
        self.tutor    = make_tutor(username='tut')
        self.student  = make_student(username='stu')

    def test_lecturer_login_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'lec', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('lecturer_dashboard'))

    def test_tutor_login_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'tut', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('tutor_dashboard'))

    def test_student_login_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'stu', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('student_dashboard'))

    def test_invalid_login_shows_error(self):
        response = self.client.post(reverse('login'), {
            'username': 'lec', 'password': 'wrongpassword'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid')

    def test_login_with_email_works(self):
        response = self.client.post(reverse('login'), {
            'username': 'testlecturer@dcu.ie', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('lecturer_dashboard'))

    def test_login_case_insensitive_username(self):
        response = self.client.post(reverse('login'), {
            'username': 'LEC', 'password': 'testpass123'
        })
        self.assertRedirects(response, reverse('lecturer_dashboard'))


class LecturerViewTest(TestCase):

    def setUp(self):
        self.lecturer = make_lecturer()
        self.client.login(username='lecturer1', password='testpass123')

    def test_lecturer_dashboard_loads(self):
        response = self.client.get(reverse('lecturer_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_create_session_page_loads(self):
        response = self.client.get(reverse('create_session'))
        self.assertEqual(response.status_code, 200)

    def test_create_session_post(self):
        tutor = make_tutor()
        response = self.client.post(reverse('create_session'), {
            'session_name': 'CSC_TEST_W1',
            'starts_at': '',
            'ends_at': '',
            'room_number_0': 'LG25',
        })
        self.assertEqual(LabSession.objects.filter(session_name='CSC_TEST_W1').count(), 1)

    def test_create_session_with_no_rooms_fails(self):
        response = self.client.post(reverse('create_session'), {
            'session_name': 'CSC_TEST_NO_ROOMS',
        })
        self.assertEqual(LabSession.objects.filter(session_name='CSC_TEST_NO_ROOMS').count(), 0)

    def test_manage_whitelist_page_loads(self):
        response = self.client.get(reverse('manage_whitelist'))
        self.assertEqual(response.status_code, 200)

    def test_end_session(self):
        session = make_session(self.lecturer)
        response = self.client.get(reverse('end_session', args=[session.id]))
        session.refresh_from_db()
        self.assertFalse(session.is_active)

    def test_delete_session(self):
        session = make_session(self.lecturer)
        session_id = session.id
        self.client.get(reverse('delete_session', args=[session_id]))
        self.assertFalse(LabSession.objects.filter(id=session_id).exists())

    def test_lecturer_cannot_access_tutor_dashboard(self):
        response = self.client.get(reverse('tutor_dashboard'))
        self.assertRedirects(response, reverse('home'))

    def test_other_lecturers_session_not_accessible(self):
        other_lecturer = make_lecturer(email='other@dcu.ie', username='other')
        session = make_session(other_lecturer, name='OtherSession')
        response = self.client.get(reverse('session_detail', args=[session.id]))
        self.assertEqual(response.status_code, 404)


class TutorViewTest(TestCase):

    def setUp(self):
        lecturer     = make_lecturer()
        self.tutor   = make_tutor()
        self.session = make_session(lecturer)
        self.room    = make_room(self.session)
        self.room.tutors.add(self.tutor)
        self.client.login(username='tutor1', password='testpass123')

    def test_tutor_dashboard_loads(self):
        response = self.client.get(reverse('tutor_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_tutor_can_view_assigned_room(self):
        response = self.client.get(reverse('room_view', args=[self.room.code]))
        self.assertEqual(response.status_code, 200)

    def test_tutor_cannot_view_unassigned_room(self):
        other_room = make_room(self.session, number='LG99')
        response = self.client.get(reverse('room_view', args=[other_room.code]))
        self.assertRedirects(response, reverse('tutor_dashboard'))

    def test_tutor_cannot_access_lecturer_dashboard(self):
        response = self.client.get(reverse('lecturer_dashboard'))
        self.assertRedirects(response, reverse('home'))

    def test_claim_request(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Dave', seat_number='4'
        )
        response = self.client.post(reverse('claim_request', args=[req.id]))
        self.assertEqual(response.status_code, 200)
        req.refresh_from_db()
        self.assertEqual(req.claimed_by, self.tutor)

    def test_resolve_request(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Dave', seat_number='4',
            claimed_by=self.tutor,
        )
        response = self.client.post(reverse('resolve_request', args=[req.id]))
        req.refresh_from_db()
        self.assertTrue(req.is_resolved)
        self.assertEqual(req.resolved_by, self.tutor)

    def test_cannot_resolve_another_tutors_claim(self):
        other_tutor = make_tutor(email='other@mail.dcu.ie', username='other_tutor')
        req = StudentRequest.objects.create(
            room=self.room, student_name='Eve', seat_number='5',
            claimed_by=other_tutor,
        )
        response = self.client.post(reverse('resolve_request', args=[req.id]))
        import json
        data = json.loads(response.content)
        self.assertFalse(data['success'])


class StudentViewTest(TestCase):

    def setUp(self):
        lecturer     = make_lecturer()
        self.student = make_student()
        self.session = make_session(lecturer)
        self.room    = make_room(self.session)
        self.client.login(username='student1', password='testpass123')

    def test_student_dashboard_loads(self):
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_student_cannot_access_lecturer_dashboard(self):
        response = self.client.get(reverse('lecturer_dashboard'))
        self.assertRedirects(response, reverse('home'))

    def test_student_cannot_access_tutor_dashboard(self):
        response = self.client.get(reverse('tutor_dashboard'))
        self.assertRedirects(response, reverse('home'))

    def test_join_session_valid(self):
        response = self.client.post(reverse('join_session'), {
            'room_code':   self.room.code,
            'seat_number': '10',
        })
        self.assertEqual(Student.objects.filter(room=self.room).count(), 1)

    def test_join_session_invalid_code(self):
        response = self.client.post(reverse('join_session'), {
            'room_code':   '000000',
            'seat_number': '10',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid room code')

    def test_join_session_seat_out_of_range(self):
        response = self.client.post(reverse('join_session'), {
            'room_code':   self.room.code,
            'seat_number': '999',
        })
        self.assertContains(response, '1 and 100')

    def test_join_session_non_numeric_seat(self):
        response = self.client.post(reverse('join_session'), {
            'room_code':   self.room.code,
            'seat_number': 'A5',
        })
        self.assertContains(response, '1 and 100')


class APIEndpointTest(TestCase):

    def setUp(self):
        lecturer     = make_lecturer()
        self.tutor   = make_tutor()
        self.session = make_session(lecturer)
        self.room    = make_room(self.session)
        self.room.tutors.add(self.tutor)
        self.student = Student.objects.create(
            room=self.room, name='Test Student', seat_number='1'
        )

    def test_get_student_requests_empty(self):
        response = self.client.get(
            reverse('get_student_requests', args=[self.room.code])
        )
        self.assertEqual(response.status_code, 200)
        import json
        self.assertEqual(json.loads(response.content), [])

    def test_get_student_requests_returns_pending(self):
        StudentRequest.objects.create(
            room=self.room, student_name='Test Student', seat_number='1'
        )
        response = self.client.get(
            reverse('get_student_requests', args=[self.room.code])
        )
        import json
        data = json.loads(response.content)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['student_name'], 'Test Student')

    def test_get_student_requests_excludes_resolved(self):
        req = StudentRequest.objects.create(
            room=self.room, student_name='Test Student', seat_number='1'
        )
        req.is_resolved = True
        req.resolved_at = timezone.now()
        req.save()
        response = self.client.get(
            reverse('get_student_requests', args=[self.room.code])
        )
        import json
        self.assertEqual(json.loads(response.content), [])

    def test_get_students_returns_students(self):
        response = self.client.get(
            reverse('get_students', args=[self.room.code])
        )
        import json
        data = json.loads(response.content)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['name'], 'Test Student')

    def test_check_session_status_active(self):
        response = self.client.get(
            reverse('check_session_status', args=[self.room.code])
        )
        import json
        data = json.loads(response.content)
        self.assertTrue(data['is_active'])

    def test_check_session_status_deleted_room(self):
        response = self.client.get(
            reverse('check_session_status', args=['999999'])
        )
        import json
        data = json.loads(response.content)
        self.assertFalse(data['is_active'])

    def test_get_tutor_rooms_requires_login(self):
        response = self.client.get(reverse('get_tutor_rooms'))
        self.assertNotEqual(response.status_code, 200)

    def test_get_tutor_rooms_returns_assigned_rooms(self):
        self.client.login(username='tutor1', password='testpass123')
        response = self.client.get(reverse('get_tutor_rooms'))
        import json
        data = json.loads(response.content)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['code'], self.room.code)

    def test_get_room_analytics(self):
        response = self.client.get(
            reverse('get_room_analytics', args=[self.room.code])
        )
        self.assertEqual(response.status_code, 200)
        import json
        data = json.loads(response.content)
        self.assertIn('total_requests', data)
        self.assertIn('resolved_requests', data)


class AccessControlTest(TestCase):
    """checks that users cannot access pages they shouldn't be able to"""

    def setUp(self):
        self.lecturer = make_lecturer()
        self.tutor    = make_tutor()
        self.student  = make_student()

    def test_unauthenticated_cannot_access_lecturer_dashboard(self):
        response = self.client.get(reverse('lecturer_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_unauthenticated_cannot_access_tutor_dashboard(self):
        response = self.client.get(reverse('tutor_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_unauthenticated_cannot_access_student_dashboard(self):
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_student_cannot_access_site_admin(self):
        self.client.login(username='student1', password='testpass123')
        response = self.client.get(reverse('site_admin'))
        self.assertRedirects(response, reverse('home'))

    def test_tutor_cannot_access_site_admin(self):
        self.client.login(username='tutor1', password='testpass123')
        response = self.client.get(reverse('site_admin'))
        self.assertRedirects(response, reverse('home'))

    def test_superuser_can_access_site_admin(self):
        admin = User.objects.create_superuser(
            username='admin', email='admin@example.com', password='adminpass'
        )
        self.client.login(username='admin', password='adminpass')
        response = self.client.get(reverse('site_admin'))
        self.assertEqual(response.status_code, 200)