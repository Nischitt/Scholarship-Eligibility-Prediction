#!/usr/bin/env python
"""
Database Schema Viewer
Shows detailed information about all models and their fields
"""

import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'scholarship_predictor.settings')
django.setup()

from django.apps import apps
from predictor.models import PredictionHistory
from django.contrib.auth.models import User
from django.db import models

def print_separator(char="=", length=80):
    print(char * length)

def print_model_schema(model):
    """Print detailed schema for a model"""
    print(f"\n📋 Model: {model.__name__}")
    print(f"Table Name: {model._meta.db_table}")
    print_separator("-")
    
    print(f"{'Field Name':<30} {'Type':<20} {'Extra Info':<30}")
    print_separator("-")
    
    for field in model._meta.fields:
        field_name = field.name
        field_type = field.get_internal_type()
        
        # Build extra info
        extra = []
        if field.primary_key:
            extra.append("PRIMARY KEY")
        if field.unique:
            extra.append("UNIQUE")
        if field.null:
            extra.append("NULL")
        if hasattr(field, 'max_length') and field.max_length:
            extra.append(f"max_length={field.max_length}")
        if hasattr(field, 'default') and field.default != models.NOT_PROVIDED:
            extra.append(f"default={field.default}")
        
        extra_str = ", ".join(extra) if extra else "-"
        
        print(f"{field_name:<30} {field_type:<20} {extra_str:<30}")
    
    print_separator("-")
    print(f"Total Fields: {len(model._meta.fields)}")
    print()

def main():
    print_separator("=")
    print("🗄️  DATABASE SCHEMA VIEWER")
    print("   Scholarship Predictor Application")
    print_separator("=")
    
    # Show PredictionHistory schema
    print_model_schema(PredictionHistory)
    
    # Show User schema
    print_model_schema(User)
    
    # Show relationships
    print("\n🔗 RELATIONSHIPS")
    print_separator("-")
    print("PredictionHistory.user → User (ForeignKey)")
    print("   - One User can have many PredictionHistory records")
    print("   - on_delete=CASCADE (deleting user deletes their predictions)")
    print_separator("-")
    
    # Show indexes
    print("\n📑 INDEXES & ORDERING")
    print_separator("-")
    print(f"PredictionHistory: {PredictionHistory._meta.ordering}")
    print_separator("-")
    
    # Count records
    print("\n📊 DATABASE STATISTICS")
    print_separator("-")
    try:
        user_count = User.objects.count()
        prediction_count = PredictionHistory.objects.count()
        eligible_count = PredictionHistory.objects.filter(prediction=1).count()
        not_eligible_count = PredictionHistory.objects.filter(prediction=0).count()
        
        print(f"Total Users: {user_count}")
        print(f"Total Predictions: {prediction_count}")
        print(f"  ├─ Eligible: {eligible_count}")
        print(f"  └─ Not Eligible: {not_eligible_count}")
    except Exception as e:
        print(f"Error counting records: {e}")
        print("(Database may not be created yet - run 'python manage.py migrate')")
    
    print_separator("=")
    print("\n✅ Schema viewer complete!")
    print("\nTo modify schema:")
    print("  1. Edit predictor/models.py")
    print("  2. Run: python manage.py makemigrations")
    print("  3. Run: python manage.py migrate")
    print()

if __name__ == "__main__":
    main()
