from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json, base64, cv2
from deepface import DeepFace
from django.utils import timezone
from adminpanel.models import Student
from .models import Attendance
from deepface.DeepFace import represent
import numpy as np
from scipy.spatial.distance import cosine

from numpy.linalg import norm
from scipy.spatial.distance import cosine

def l2_normalize(x):
    return x / norm(x)


def attendance_page(request):
    """
    Renders the student attendance page where camera opens
    and automatic attendance will be taken.
    """
    return render(request, "studentapp/attendance_page.html")

@csrf_exempt
def mark_attendance(request):
    if request.method == "POST":
        data = json.loads(request.body)
        img_data = data["image"]

        header, encoded = img_data.split(",", 1)
        frame = cv2.imdecode(
            np.frombuffer(base64.b64decode(encoded), np.uint8),
            cv2.IMREAD_COLOR
        )

        frame = cv2.resize(frame, (640, 480))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        temp_path = "temp_attendance.jpg"
        cv2.imwrite(temp_path, frame)

        # STEP 1: Capture embedding
        try:
            rep = represent(
                img_path=temp_path,
                model_name="Facenet",
                detector_backend="retinaface",
                align=True,
                enforce_detection=True
            )
            captured_embedding = l2_normalize(
                np.asarray(rep[0]["embedding"])
            )
        except Exception as e:
            return JsonResponse({
                "matched": False,
                "message": "Face not detected clearly"
            })

        best_match = None
        best_score = 1.0
        print("DEBUG: Students with encoding =",Student.objects.exclude(face_encoding=None).count())


        # STEP 2: Compare with DB
        for student in Student.objects.exclude(face_encoding__isnull=True):
            db_embedding = l2_normalize(
                np.frombuffer(student.face_encoding, dtype=np.float32)
            )
            distance = cosine(captured_embedding, db_embedding)
            print("DEBUG: Comparing with:", student.name)
            print("DEBUG: Distance:", distance)
            if distance < best_score:
                best_score = distance
                best_match = student

        print("BEST SCORE:", best_score)

        # STEP 3: Threshold
        THRESHOLD = 0.7

        if best_match is None or best_score > THRESHOLD:
            return JsonResponse({
                "matched": False,
                "score": round(best_score, 3),
                "message": "Face not recognized"
            })

        # STEP 4: Mark attendance
        today = timezone.now().date()
        Attendance.objects.get_or_create(
            student=best_match,
            date=today,
            defaults={"status": "Present"}
        )

        return JsonResponse({
            "matched": True,
            "name": best_match.name,
            "score": round(best_score, 3),
            "message": "Attendance marked successfully"
        })
