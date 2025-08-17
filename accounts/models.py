# models.py (updated)
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.utils.timezone import now

class CustomUser(AbstractUser):
    full_name = models.CharField(max_length=255, blank=True, null=True, help_text="Employee's full name")
    username = models.CharField(
        max_length=150,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[\w.@+-]+\s*[\w.@+-]*$',
                message='Enter a valid username. This value may contain letters, numbers, and @/./+/-/_ with optional spaces.'
            )
        ],
        help_text='Required. 150 characters or fewer. Letters, numbers, and @/./+/-/_ with optional spaces are allowed.'
    )
    phone_number = models.CharField(max_length=15, blank=True, null=True, help_text="Optional phone number")
    department = models.CharField(max_length=100, blank=True, null=True, help_text="Employee department")
    job_title = models.CharField(max_length=100, blank=True, null=True, help_text="Employee job title")
    date_of_joining = models.DateField(blank=True, null=True, help_text="Date of joining")

    def __str__(self):
        return self.full_name or self.username

class Employee(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='employee_profile')
    created_at = models.DateTimeField(default=now)

    def __str__(self):
        return f"Employee {self.user.username}"

class DynamicField(models.Model):
    label = models.CharField(max_length=255)
    field_type = models.CharField(max_length=50, choices=[
        ('text', 'Text'),
        ('number', 'Number'),
        ('date', 'Date'),
        ('password', 'Password'),
    ])
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.label} ({self.field_type})"