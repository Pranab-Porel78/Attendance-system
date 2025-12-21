from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.admin_login, name='admin_login'),
    path("logout/", views.admin_logout, name="admin_logout"),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register-student/', views.register_student, name='register_student'),
    path('attendance-report/', views.attendance_report, name='attendance_report'),
    path("attendance-report/export/", views.export_attendance_csv, name="export_attendance_csv"),   
    path("students/", views.student_list, name="student_list"),
    path("students/delete/<student_id>/", views.delete_student, name="delete_student")



]
