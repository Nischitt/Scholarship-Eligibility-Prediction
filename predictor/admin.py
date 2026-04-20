from django.contrib import admin
from .models import PredictionHistory, ContactMessage

from django.contrib.auth.models import Group
from django.contrib import admin

admin.site.unregister(Group)

@admin.register(PredictionHistory)
class PredictionHistoryAdmin(admin.ModelAdmin):
    list_display = ['user', 'prediction', 'probability_eligible', 'created_at']
    list_filter = ['prediction', 'created_at', 'field_of_study']
    search_fields = ['user__username']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

    fieldsets = (
        ('User Information', {
            'fields': ('user', 'created_at')
        }),
        ('Personal & Academic', {
            'fields': (
                'age', 'gender', 'field_of_study', 'gpa',
                'test_score', 'attendance_percentage',
                'essay_score', 'recommendation_letters'
            )
        }),
        ('Financial & Activities', {
            'fields': (
                'family_income', 'extracurricular_activities',
                'volunteer_hours'
            )
        }),
        ('Additional Information', {
            'fields': (
                'is_minority', 'first_generation',
                'disability_status', 'previous_scholarship'
            )
        }),
        ('Prediction Results', {
            'fields': (
                'prediction',
                'probability_eligible',
                'probability_not_eligible'
            )
        }),
    )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'subject', 'created_at']
    search_fields = ['name', 'email', 'subject']
    list_filter = ['created_at']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

    fieldsets = (
        ('Sender Information', {
            'fields': ('name', 'email', 'created_at')
        }),
        ('Message Details', {
            'fields': ('subject', 'message')
        }),
    )
