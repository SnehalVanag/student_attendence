from django.db import models
from django.db import models
from django.contrib.auth.models import User


# Custom user table (project uses its own simple User model)
class User(models.Model):
    username = models.CharField(max_length=20)
    password = models.CharField(max_length=20)
    role = models.CharField(max_length=10)


# ---------------------- Teacher ----------------------
class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.full_name


# ---------------------- Student ----------------------
class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=100)
    roll_no = models.CharField(max_length=20, unique=True)
    department = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

    def __str__(self):
        return f"{self.roll_no} - {self.name}"



# ---------------------- Class ----------------------
class Classes(models.Model):
    class_name = models.CharField(max_length=100)
    department = models.CharField(max_length=10)


    def __str__(self):
        return self.class_name



# ---------------------- Attendance ----------------------
class Attendance(models.Model):
    STATUS_CHOICES = (
        ('Present', 'Present'),
        ('Absent', 'Absent'),
        ('Leave', 'Leave'),
    )

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    # Subject removed across project: attendance is per-student per-date
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='Absent')

    def __str__(self):
        return f"{self.student.name} - {self.date} - {self.status}"

    class Meta:
        # Enforce one attendance record per student per date (no subject)
        constraints = [
            models.UniqueConstraint(fields=['student', 'date'], name='unique_student_date'),
        ]
        ordering = ['-date']
