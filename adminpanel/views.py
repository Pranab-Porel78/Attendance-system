
import pandas as pd
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from .models import Student
from studentapp.models import Attendance
from django.db.models import Count
from django.http import HttpResponse
import base64
from django.core.files.base import ContentFile
from deepface.DeepFace import represent
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST, require_GET
import os
import numpy as np
from numpy.linalg import norm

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
    # Fetch all attendance records
    records = Attendance.objects.all().order_by('-date')

    # Export CSV if requested
    if 'export' in request.GET:
        df = pd.DataFrame(list(records.values(
            'student__student_id',
            'student__name',
            'date',
            'time',
            'status'
        )))
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename=attendance_report.csv'
        df.to_csv(path_or_buf=response, index=False)
        return response

    context = {
        'records': records
    }
    return render(request, "adminpanel/attendance_report.html", context)

def dashboard(request):
    return render(request, "adminpanel/dashboard.html")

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


