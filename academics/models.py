from django.db import models
from schools.models import School


class AcademicLevel(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='levels')
    name = models.CharField(max_length=100)
    order = models.PositiveIntegerField()

    class Meta:
        ordering = ['order']
        unique_together = ('school', 'name')

    def __str__(self):
        return f"{self.name} ({self.school.name})"


class AcademicSession(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='sessions')
    name = models.CharField(max_length=20)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.school.name})"


class Term(models.Model):
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name='terms')
    name = models.CharField(max_length=50)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} - {self.session.name}"
class Class(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='classes')
    level = models.ForeignKey(AcademicLevel, on_delete=models.CASCADE, related_name='classes')
    name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.name}"


class Subject(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20)

    class Meta:
        unique_together = ('school', 'code')

    def __str__(self):
        return f"{self.name} ({self.code})"