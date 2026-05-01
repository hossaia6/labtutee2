from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('register/verify/', views.register_verify, name='register_verify'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Student
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('join/', views.join_session, name='join_session'),
    path('room/<str:room_code>/student/<int:student_id>/', views.student_view, name='student_view'),
    path('room/<str:room_code>/student/<int:student_id>/hand/', views.student_hand_action, name='student_hand_action'),
    path('room/<str:room_code>/status/', views.check_session_status, name='check_session_status'),
    path('room/<str:room_code>/leave/<int:student_id>/', views.leave_room, name='leave_room'),

    # Tutor
    path('tutor/', views.tutor_dashboard, name='tutor_dashboard'),
    path('room/<str:room_code>/', views.room_view, name='room_view'),
    path('claim/<int:request_id>/', views.claim_request, name='claim_request'),
    path('unclaim/<int:request_id>/', views.unclaim_request, name='unclaim_request'),
    path('resolve/<int:request_id>/', views.resolve_request, name='resolve_request'),

    # Site admin
    path('site-admin/', views.site_admin, name='site_admin'),
    path('site-admin/whitelist/entries/', views.admin_whitelist_json, name='admin_whitelist_json'),
    path('site-admin/whitelist/add/', views.admin_whitelist_add, name='admin_whitelist_add'),
    path('site-admin/lecturer-whitelist/add/', views.admin_lecturer_whitelist_add, name='admin_lecturer_whitelist_add'),
    path('site-admin/lecturer-whitelist/<int:entry_id>/remove/', views.admin_lecturer_whitelist_remove, name='admin_lecturer_whitelist_remove'),
    path('site-admin/whitelist/<int:entry_id>/remove/', views.admin_whitelist_remove, name='admin_whitelist_remove'),
    path('site-admin/user/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('site-admin/degree/add/', views.admin_degree_add, name='admin_degree_add'),
    path('site-admin/degree/<int:degree_id>/toggle/', views.admin_degree_toggle, name='admin_degree_toggle'),
    path('site-admin/degree/<int:degree_id>/delete/', views.admin_degree_delete, name='admin_degree_delete'),
    path('site-admin/degrees/reset/', views.admin_reset_degrees, name='admin_reset_degrees'),
    path('site-admin/room/<str:room_code>/tutors/', views.admin_update_room_tutors, name='admin_update_room_tutors'),

    # Lecturer
    path('lecturer/', views.lecturer_dashboard, name='lecturer_dashboard'),
    path('lecturer/students/', views.student_analytics, name='student_analytics'),
    path('lecturer/students/<int:user_id>/', views.student_detail, name='student_detail'),
    path('lecturer/whitelist/', views.manage_whitelist, name='manage_whitelist'),
    path('lecturer/whitelist/entries/', views.whitelist_entries_json, name='whitelist_entries_json'),
    path('lecturer/whitelist/<int:entry_id>/remove/', views.remove_whitelist, name='remove_whitelist'),
    path('session/create/', views.create_session, name='create_session'),
    path('session/<int:session_id>/', views.session_detail, name='session_detail'),
    path('session/<int:session_id>/end/', views.end_session, name='end_session'),
    path('session/<int:session_id>/delete/', views.delete_session, name='delete_session'),
    path('session/<int:session_id>/add-room/', views.add_room, name='add_room'),
    path('room/<str:room_code>/end/', views.end_room, name='end_room'),
    path('room/<str:room_code>/delete/', views.delete_room, name='delete_room'),
    path('room/<str:room_code>/tutors/', views.update_room_tutors, name='update_room_tutors'),

    # JSON APIs
    path('api/room/<str:room_code>/requests/', views.get_student_requests, name='get_student_requests'),
    path('api/room/<str:room_code>/students/', views.get_students, name='get_students'),
    path('api/room/<str:room_code>/analytics/', views.get_room_analytics, name='get_room_analytics'),
    path('api/tutor/rooms/', views.get_tutor_rooms, name='get_tutor_rooms'),
    path('api/tutors/', views.get_all_tutors, name='get_all_tutors'),
    path('lecturer/students/download/', views.download_student_analytics_csv, name='download_student_analytics_csv'),
    path('session/<int:session_id>/download/', views.download_session_csv, name='download_session_csv'),
    path('session/<int:session_id>/edit-name/', views.edit_session_name, name='edit_session_name'),
    path('api/lecturer/dashboard-stats/', views.lecturer_dashboard_stats, name='lecturer_dashboard_stats'),
    path('session/<int:session_id>/edit-name/', views.edit_session_name, name='edit_session_name'),
    path('api/session/<int:session_id>/room-stats/', views.session_room_stats, name='session_room_stats'),
    path('api/session/<int:session_id>/info/', views.get_session_info, name='get_session_info'),
]