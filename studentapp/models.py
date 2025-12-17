from django.db import models
from adminpanel.models import Student

class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    
    date = models.DateField(auto_now_add=True)
    time = models.TimeField(auto_now_add=True)

    status = models.CharField(max_length=20, default="Present")  # Always present

    def __str__(self):
        return f"{self.student.name} - {self.date}"
