from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from lab.models import TutorWhitelist, LecturerWhitelist, Degree, StudentProfile


class Command(BaseCommand):
    help = 'Creates test accounts for development and testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Delete existing test accounts before creating new ones',
        )

    def handle(self, *args, **options):
        if options['clear']:
            User.objects.filter(username__startswith='test').delete()
            TutorWhitelist.objects.filter(email__in=[
                'testtutor1@dcu.ie',
                'testtutor2@dcu.ie',
                'testtutor3@dcu.ie',
            ]).delete()
            LecturerWhitelist.objects.filter(email__in=[
                'testlecturer1@dcu.ie',
                'testlecturer2@dcu.ie',
            ]).delete()
            self.stdout.write(self.style.WARNING('Deleted existing test accounts.'))

        lecturers_group, _ = Group.objects.get_or_create(name='Lecturers')
        tutors_group,    _ = Group.objects.get_or_create(name='Tutors')
        students_group,  _ = Group.objects.get_or_create(name='Students')
        degree, _          = Degree.objects.get_or_create(name='BSc Computer Science')

        # use superuser as whitelist owner so entries show as "All" scope
        superuser = User.objects.filter(is_superuser=True).first()

        created = 0

        for email, username, first, last in [
            ('testlecturer1@dcu.ie', 'testlec1', 'Test', 'Lecturer One'),
            ('testlecturer2@dcu.ie', 'testlec2', 'Test', 'Lecturer Two'),
        ]:
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(username=username, email=email,
                    password='Testpass1!', first_name=first, last_name=last)
                u.groups.add(lecturers_group)
                self.stdout.write(self.style.SUCCESS(f'  created lecturer: {username}'))
                created += 1
            # whitelist entry so test lecturers can also go through the
            # registration flow during manual testing
            wl_owner = superuser or User.objects.filter(username=username).first()
            LecturerWhitelist.objects.get_or_create(
                email=email,
                defaults={'added_by': wl_owner, 'is_used': True},
            )

        for email, username, first, last in [
            ('testtutor1@dcu.ie', 'testtutor1', 'Test', 'Tutor One'),
            ('testtutor2@dcu.ie', 'testtutor2', 'Test', 'Tutor Two'),
            ('testtutor3@dcu.ie', 'testtutor3', 'Test', 'Tutor Three'),
        ]:
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(username=username, email=email,
                    password='Testpass1!', first_name=first, last_name=last)
                u.groups.add(tutors_group)
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  created tutor: {username}'))

            wl_owner = superuser or User.objects.filter(username=username).first()
            TutorWhitelist.objects.get_or_create(
                email=email,
                defaults={'added_by': wl_owner, 'is_used': True},
            )

        for email, username, first, last, sid in [
            ('teststudent1@mail.dcu.ie', 'teststudent1', 'Test', 'Student One',   '11111111'),
            ('teststudent2@mail.dcu.ie', 'teststudent2', 'Test', 'Student Two',   '22222222'),
            ('teststudent3@mail.dcu.ie', 'teststudent3', 'Test', 'Student Three', '33333333'),
            ('teststudent4@mail.dcu.ie', 'teststudent4', 'Test', 'Student Four',  '44444444'),
            ('teststudent5@mail.dcu.ie', 'teststudent5', 'Test', 'Student Five',  '55555555'),
        ]:
            if not User.objects.filter(username=username).exists():
                u = User.objects.create_user(username=username, email=email,
                    password='Testpass1!', first_name=first, last_name=last)
                u.groups.add(students_group)
                StudentProfile.objects.get_or_create(user=u,
                    defaults={'student_id': sid, 'degree': degree})
                self.stdout.write(self.style.SUCCESS(f'  created student: {username}'))
                created += 1

        if created == 0:
            self.stdout.write('All test accounts already exist.')
        else:
            self.stdout.write(self.style.SUCCESS(
                f'''\nDone. Created {created} account(s). Password for all: Testpass1!'''
            ))