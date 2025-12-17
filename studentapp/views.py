from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json, base64, cv2, numpy as np
from deepface import DeepFace
from django.utils import timezone
from adminpanel.models import Student
from .models import Attendance
import os

def attendance_page(request):
    """
    Renders the student attendance page where camera opens
    and automatic attendance will be taken.
    """
    return render(request, "studentapp/attendance_page.html")

@csrf_exempt
def mark_attendance(request):
    """Handles automatic face recognition and marks attendance"""
    if request.method == "POST":
        data = json.loads(request.body)
        img_data = data['image']

        # Decode base64 image
        header, encoded = img_data.split(',', 1)
        img_bytes = base64.b64decode(encoded)
        np_img = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_img, cv2.IMREAD_COLOR)

        # Save temp image
        temp_path = "temp.jpg"
        cv2.imwrite(temp_path, frame)

        recognized_student = None

        # Loop through students
        for student in Student.objects.all():
            if student.face_image:
                db_img_path = student.face_image.path
                try:
                    result = DeepFace.verify(
                        img1_path=temp_path,
                        img2_path=db_img_path,
                        enforce_detection=False,
                        model_name="Facenet",
                        distance_metric="cosine"
                    )
                    if result["verified"]:
                        recognized_student = student
                        break
                except:
                    continue

        if recognized_student:
            today = timezone.now().date()

            attendance, created = Attendance.objects.get_or_create(
                student=recognized_student,
                date=today,
                defaults={'status': 'Present'}
            )

            if created:
                message = f"✅ Attendance marked for {recognized_student.name} at {timezone.now().strftime('%H:%M:%S')}"
            else:
                message = f"ℹ Attendance already marked today for {recognized_student.name}"

            return JsonResponse({"matched": True, "message": message})

    return JsonResponse({"matched": False, "message": "Face not recognized"})

