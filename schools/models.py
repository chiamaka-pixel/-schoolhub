from django.db import models


class School(models.Model):
    class SchoolType(models.TextChoices):
        PRIMARY = 'primary', 'Primary'
        SECONDARY = 'secondary', 'Secondary'
        COLLEGE = 'college', 'College'
        UNIVERSITY = 'university', 'University'

    name = models.CharField(max_length=255)
    school_type = models.CharField(
        max_length=20,
        choices=SchoolType.choices,
    )
    logo = models.ImageField(upload_to='logos/', null=True, blank=True)
    logo_data = models.TextField(blank=True, default='')
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name