from django.db import models
from django.contrib.auth.models import AbstractUser

class AdminUser(AbstractUser):
    # You can add extra admin fields here later
    pass
class Student(models.Model):
    student_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=100)
    semester = models.CharField(max_length=50)
    face_image = models.ImageField(upload_to='student_faces/')  # for DeepFace
    face_encoding = models.BinaryField(null=True, blank=True)
    date_added = models.DateTimeField(auto_now_add=True)
    

    def __str__(self):
        return f"{self.student_id} - {self.name}"
