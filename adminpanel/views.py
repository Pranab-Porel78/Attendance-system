
from collections import defaultdict
import pandas as pd
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.utils import timezone
from datetime import date
from studentapp.utils import calculate_daily_percentage
from .models import Student
from studentapp.models import Attendance
from django.db.models import Count
import base64
from django.core.files.base import ContentFile
from deepface.DeepFace import represent
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST, require_GET
import os
import numpy as np
from numpy.linalg import norm
from django.contrib.auth.decorators import login_required

def l2_normalize(x):
    return x / norm(x)

def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")  # redirect after login
        else:
            messages.error(request, "Invalid Username or Password")

    return render(request, "adminpanel/login.html")

from django.contrib.auth import logout

def admin_logout(request):
    logout(request)
    return redirect("admin_login")

def register_student(request):
    if request.method == "POST":
        student_id = request.POST.get("student_id")
        name = request.POST.get("name")
        email = request.POST.get("email")
        department = request.POST.get("department")
        semester = request.POST.get("semester")
        # NEW: Webcam captured image (base64)
        webcam_image = request.POST.get("captured_image")

        # OLD: File upload fallback  
        uploaded_image = request.FILES.get("face_image")  

        
        # prevent duplicate ID
        if Student.objects.filter(student_id=student_id).exists():
            messages.error(request, "Student ID already exists")
            return redirect("register_student")

        # --------------------------------------------
        # STEP 1: PROCESS IMAGE (Webcam or Upload)
        # --------------------------------------------

        if webcam_image and webcam_image != "":
            # decoding base64 webcam image
            format, imgstr = webcam_image.split(";base64,")
            ext = format.split("/")[-1]

            image_file = ContentFile(
                base64.b64decode(imgstr),
                name=f"{student_id}.{ext}"
            )

        elif uploaded_image:
            # use the uploaded file normally
            image_file = uploaded_image

        else:
            messages.error(request, "No image provided!")
            return redirect("register_student")

        # --------------------------------------------
        # STEP 2: SAVE THE STUDENT
        # --------------------------------------------
        student = Student.objects.create(
            student_id=student_id,
            name=name,
            email=email,
            department=department,
            semester=semester,
            face_image=image_file
        )

        # --------------------------------------------
        # STEP 3: ENCODE FACE USING DEEPFACE
        # --------------------------------------------
        try:

            if not student.face_image or not student.face_image.path:
                raise ValueError("Face image not saved properly")
            
            rep = represent(img_path=student.face_image.path, 
                            model_name="Facenet",
                            detector_backend="retinaface",
                            align=True,
                            enforce_detection=True
                            )
            embedding = np.array(rep[0]["embedding"], dtype=np.float32)
            print("✅ FACE ENCODED SUCCESSFULLY")
            print("Embedding length:", len(embedding))
            print("First 5 values:", embedding[:5])
            # L2 normalize
            embedding = embedding / norm(embedding)
            student.face_encoding = embedding.tobytes()
            student.save()                    
            print("DEBUG: Face encoding saved for", student.name)
        except Exception as e:
            print("❌ FACE ENCODING FAILED:", e)
            messages.error(request, f"Face encoding failed: {str(e)}")

        messages.success(request, f"Student {student.name} registered successfully!")
        return redirect("register_student")

    return render(request, "adminpanel/register_student.html")

def attendance_report(request):
    # OPTIONAL: remove date filter to see all records
    today = timezone.localdate()   # ✅ FIXED
    report = []
    records = Attendance.objects.select_related("student").order_by(
        "student__student_id", "date", "shift"
    )

    print("DEBUG Attendance QS:", records)

    for att in records:
        daily_percentage = calculate_daily_percentage(att.student, att.date)

        report.append({
            "student_id": att.student.student_id,
            "name": att.student.name,
            "date": att.date,
            "shift": att.shift,
            "entry_time": att.entry_time,
            "exit_time": att.exit_time,
            "status": att.status,
            "percentage": daily_percentage
        })

    return render(
        request,
        "adminpanel/attendance_report.html",
        {"report": report}
    )
from django.http import HttpResponse
import csv

def export_attendance_csv(request):
    today = timezone.now().date()
    records = Attendance.objects.select_related("student").filter(date=today)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="attendance_report.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Student ID", "Name", "Date", "Shift",
        "Entry Time", "Exit Time", "Status", "Percentage"
    ])

    for att in records:
        percentage = calculate_daily_percentage(att.student, att.date)
        writer.writerow([
            att.student.student_id,
            att.student.name,
            att.date,
            att.shift,
            att.entry_time,
            att.exit_time,
            att.status,
            percentage
        ])

    return response

from studentapp.utils import calculate_range_percentage
@login_required(login_url="admin_login")
def dashboard(request):
    today = timezone.localdate()

    # 1️⃣ Total students
    total_students = Student.objects.count()

    # 2️⃣ Students present today (at least one completed shift)
    present_today = Attendance.objects.filter(
        date=today,
        status__in=["Present", "Late"]
    ).values("student").distinct().count()

    # 3️⃣ Absent today
    absent_today = total_students - present_today

    # 4️⃣ Attendance rate
    attendance_rate = 0
    if total_students > 0:
        attendance_rate = round((present_today / total_students) * 100, 2)

    # 5️⃣ Recent attendance (latest 10 records)
    recent_attendance = Attendance.objects.select_related("student") \
        .order_by("-date", "-entry_time")[:10]
    
    filtered_data = []

    if request.GET.get("filter") == "1":
        start_date = request.GET.get("start_date")
        end_date = request.GET.get("end_date")
        department = request.GET.get("department")
        student_id = request.GET.get("student_id")

        students = Student.objects.all()

        if department:
            students = students.filter(department=department)
        if student_id:
            students = students.filter(student_id=student_id)
       

        for student in students:
            percentage = calculate_range_percentage(student,start_date,end_date)
            filtered_data.append({
                "student_id": student.student_id,
                "name": student.name,
                "department": student.department,
                "percentage": percentage
            })
    departments = Student.objects.values_list(
           "department", flat=True
        ).distinct()
    context = {
        "total_students": total_students,
        "present_today": present_today,
        "absent_today": absent_today,
        "attendance_rate": attendance_rate,
        "recent_attendance": recent_attendance,
        "filtered_data": filtered_data,
        "departments": departments,
    }
    
    return render(request, "adminpanel/dashboard.html",context)

def student_list(request):
    students = Student.objects.all()
    return render(request, "adminpanel/student_list.html", {
        "students": students
    })

@require_GET
def delete_student(request, student_id):
    student = get_object_or_404(Student, student_id=student_id)
    
    
    try:
        if student.face_image and os.path.isfile(student.face_image.path):
               os.remove(student.face_image.path)
    except:
            pass
    finally:
    # Delete attendance records first
        Attendance.objects.filter(student=student).delete()
        # Delete student
        student.delete()
        messages.success(request, "Student deleted successfully!")
    return redirect("student_list")
