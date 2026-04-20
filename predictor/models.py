from django.db import models
from django.contrib.auth.models import User


class PredictionHistory(models.Model):
    """Store prediction history for logged-in users"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    # Student Information
    age = models.IntegerField()
    gender = models.CharField(max_length=10)
    field_of_study = models.CharField(max_length=50)
    gpa = models.FloatField()
    test_score = models.IntegerField()
    attendance_percentage = models.FloatField()
    essay_score = models.IntegerField()
    recommendation_letters = models.IntegerField()
    family_income = models.IntegerField()
    extracurricular_activities = models.IntegerField()
    volunteer_hours = models.IntegerField()
    
    # Boolean fields
    is_minority = models.BooleanField(default=False)
    first_generation = models.BooleanField(default=False)
    disability_status = models.BooleanField(default=False)
    previous_scholarship = models.BooleanField(default=False)
    
    # Prediction results
    prediction = models.IntegerField()  # 0 or 1
    probability_eligible = models.FloatField()
    probability_not_eligible = models.FloatField()
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Prediction Histories'
    
    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        result = "Eligible" if self.prediction == 1 else "Not Eligible"
        return f"{username} - {result} ({self.created_at.strftime('%Y-%m-%d %H:%M')})"
class ContactMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    def __str__(self):
        return f"{self.name} - {self.subject}"