from django.contrib.auth.models import User, Group
from lab.models import TutorWhitelist, Degree, StudentProfile

lecturers_group, _ = Group.objects.get_or_create(name='Lecturers')
tutors_group,    _ = Group.objects.get_or_create(name='Tutors')
students_group,  _ = Group.objects.get_or_create(name='Students')
degree, _ = Degree.objects.get_or_create(name='BSc Computer Science')

for email, username, first, last in [
    ('testlecturer1@dcu.ie', 'testlec1', 'Test', 'Lecturer One'),
    ('testlecturer2@dcu.ie', 'testlec2', 'Test', 'Lecturer Two'),
]:
    if not User.objects.filter(username=username).exists():
        u = User.objects.create_user(username=username, email=email, password='Testpass1!', first_name=first, last_name=last)
        u.groups.add(lecturers_group)
        print(f'created {username}')

for email, username, first, last in [
    ('testtutor1@mail.dcu.ie', 'testtutor1', 'Test', 'Tutor One'),
    ('testtutor2@mail.dcu.ie', 'testtutor2', 'Test', 'Tutor Two'),
    ('testtutor3@mail.dcu.ie', 'testtutor3', 'Test', 'Tutor Three'),
]:
    if not User.objects.filter(username=username).exists():
        u = User.objects.create_user(username=username, email=email, password='Testpass1!', first_name=first, last_name=last)
        u.groups.add(tutors_group)
        TutorWhitelist.objects.get_or_create(email=email, defaults={'added_by': u, 'is_used': True})
        print(f'created {username}')

for email, username, first, last, sid in [
    ('teststudent1@mail.dcu.ie', 'teststudent1', 'Test', 'Student One',   '11111111'),
    ('teststudent2@mail.dcu.ie', 'teststudent2', 'Test', 'Student Two',   '22222222'),
    ('teststudent3@mail.dcu.ie', 'teststudent3', 'Test', 'Student Three', '33333333'),
    ('teststudent4@mail.dcu.ie', 'teststudent4', 'Test', 'Student Four',  '44444444'),
    ('teststudent5@mail.dcu.ie', 'teststudent5', 'Test', 'Student Five',  '55555555'),
]:
    if not User.objects.filter(username=username).exists():
        u = User.objects.create_user(username=username, email=email, password='Testpass1!', first_name=first, last_name=last)
        u.groups.add(students_group)
        StudentProfile.objects.get_or_create(user=u, defaults={'student_id': sid, 'degree': degree})
        print(f'created {username}')

print('done — password for all: Testpass1!')