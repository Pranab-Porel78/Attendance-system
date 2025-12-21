from django.db import models
from adminpanel.models import Student

class Attendance(models.Model):
    SHIFT_CHOICES = (
        ("SHIFT_1", "10AM - 1PM"),
        ("SHIFT_2", "2PM - 5PM"),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE)

    date = models.DateField(auto_now_add=True)

    shift = models.CharField(
        max_length=20,
        choices=SHIFT_CHOICES
    )
    
    entry_time = models.TimeField(null=True, blank=True)
    exit_time = models.TimeField(null=True, blank=True)

    

    status = models.CharField(max_length=20, default="Absent")
    

    class Meta:
        unique_together = ("student", "date", "shift")

    def __str__(self):
        return f"{self.student.name} - {self.date} - {self.shift}"
