from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.admin_login, name='admin_login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register-student/', views.register_student, name='register_student'),
    path('attendance-report/', views.attendance_report, name='attendance_report'),
]
