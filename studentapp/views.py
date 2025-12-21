from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils import timezone

import json, base64, cv2
import numpy as np
from numpy.linalg import norm
from scipy.spatial.distance import cosine

from deepface.DeepFace import represent
from .models import Attendance
from adminpanel.models import Student
from .models import Attendance
from .utils import is_entry_allowed, is_exit_allowed , evaluate_attendance



def l2_normalize(x):
    return x / norm(x)


def attendance_page(request):
    return render(request, "studentapp/attendance_page.html")


@csrf_exempt
def mark_attendance(request):
    if request.method != "POST":
        return JsonResponse({"matched": False, "message": "Invalid request"})

    data = json.loads(request.body)
    img_data = data["image"]
    shift = data.get("shift")

    if not shift:
        return JsonResponse({"matched": False, "message": "Please select a shift"})

    # Decode image
    header, encoded = img_data.split(",", 1)
    frame = cv2.imdecode(
        np.frombuffer(base64.b64decode(encoded), np.uint8),
        cv2.IMREAD_COLOR
    )

    frame = cv2.resize(frame, (640, 480))
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    cv2.imwrite("temp_attendance.jpg", frame)

    # 1️⃣ Face embedding
    try:
        rep = represent(
            img_path="temp_attendance.jpg",
            model_name="Facenet",
            detector_backend="retinaface",
            align=True,
            enforce_detection=True
        )
        captured_embedding = l2_normalize(np.asarray(rep[0]["embedding"]))
    except:
        return JsonResponse({"matched": False, "message": "Face not detected"})

    # 2️⃣ Compare embeddings
    best_match = None
    best_score = 1.0

    for student in Student.objects.exclude(face_encoding__isnull=True):
        db_embedding = l2_normalize(
            np.frombuffer(student.face_encoding, dtype=np.float32)
        )
        distance = cosine(captured_embedding, db_embedding)

        if distance < best_score:
            best_score = distance
            best_match = student
    THRESHOLD = 0.7 
    if best_match is None or best_score > THRESHOLD:
        return JsonResponse({
            "matched": False,
            "score": round(best_score, 3),
            "message": "Face not recognized"
        })
     # Shift & time logic
    now = timezone.localtime()
    current_time = now.time()
    today = now.date()

    print("SERVER TIME:", timezone.localtime())


    # Try to get today's attendance for this student & shift
    attendance = Attendance.objects.filter(student=best_match, date=today, shift=shift).first()

    # ENTRY
    if not attendance:
        if not is_entry_allowed(current_time, shift):
            return JsonResponse({
                "matched": True,
                "message": "⏳ Entry time window is closed for this shift"
            })
        attendance = Attendance.objects.create(
            student=best_match,
            date=today,
            shift=shift,
            entry_time=current_time,
            status="Present"
        )
        return JsonResponse({
            "matched": True,
            "already": False,
            "action": "entry",
            "name": best_match.name,
            "shift": shift,
            "message": "✅ Entry recorded successfully"
        })

    # EXIT
    if attendance.exit_time is None:
        if not is_exit_allowed(current_time, shift):
            return JsonResponse({
                "matched": True,
                "message": "Exit time not allowed yet"
            })
        attendance.exit_time = current_time
        attendance.status = evaluate_attendance(attendance.entry_time, attendance.exit_time, shift)
        attendance.save()
        return JsonResponse({
            "matched": True,
            "already": True,
            "action": "exit",
            "name": best_match.name,
            "shift": shift,
            "status": attendance.status,
            "message": "✅ Exit recorded successfully"
        })

    # Already recorded
    return JsonResponse({
        "matched": True,
        "already": True,
        "name": best_match.name,
        "shift": shift,
        "message": "ℹ️ Attendance already completed for this shift"
    })
