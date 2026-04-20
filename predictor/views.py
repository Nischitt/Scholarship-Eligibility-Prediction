from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
import pandas as pd
import pickle
import os
import sys
import django
from .models import PredictionHistory
from django.contrib import messages
from .forms import ContactForm
from django.db import models

def load_model_files():
    """Load the trained model and preprocessors"""
    try:
        with open('best_model.pkl', 'rb') as f:
            model = pickle.load(f)
        with open('scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
        with open('label_encoders.pkl', 'rb') as f:
            encoders = pickle.load(f)
        return model, scaler, encoders
    except FileNotFoundError:
        return None, None, None

def home(request):
    """Home page view"""
    return render(request, 'predictor/home.html')

def about(request):
    """About page view"""
    return render(request, 'predictor/about.html')

def signup_view(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserCreationForm()

    return render(request, 'predictor/signup.html', {'form': form})

def login_view(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('predict')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()

    return render(request, 'predictor/login.html', {'form': form})

def logout_view(request):
    """User logout view"""
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')

@login_required
def history(request):
    """Show logged-in user's prediction history"""
    predictions = PredictionHistory.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'predictor/history.html', {'predictions': predictions})


@login_required
def dashboard(request):
    """Dashboard with analytics and statistics"""
    from django.db.models import Avg, Count, Q
    import json

    if request.user.is_staff:
        all_predictions = PredictionHistory.objects.all()
    else:
        all_predictions = PredictionHistory.objects.filter(user=request.user)

    stats = {
        'total': all_predictions.count(),
        'eligible': all_predictions.filter(prediction=1).count(),
        'not_eligible': all_predictions.filter(prediction=0).count(),
    }

    stats['success_rate'] = (stats['eligible'] / stats['total'] * 100) if stats['total'] > 0 else 0

    gpa_stats = all_predictions.aggregate(
        avg_gpa=Avg('gpa'),
        avg_gpa_eligible=Avg('gpa', filter=Q(prediction=1)),
        avg_gpa_not_eligible=Avg('gpa', filter=Q(prediction=0))
    )
    stats.update(gpa_stats)

    field_distribution = all_predictions.values('field_of_study').annotate(
        count=Count('id')
    ).order_by('-count')

    field_labels = [item['field_of_study'] for item in field_distribution]
    field_data = [item['count'] for item in field_distribution]

    recent_predictions = all_predictions.select_related('user').order_by('-created_at')[:10]

    context = {
        'stats': stats,
        'field_labels': json.dumps(field_labels),
        'field_data': json.dumps(field_data),
        'recent_predictions': recent_predictions,
    }

    return render(request, 'predictor/dashboard.html', context)
def predict(request):
    """Scholarship prediction view"""
    model, scaler, encoders = load_model_files()
    if model is None:
        return render(request, 'predictor/predict.html', {
            'error': 'Model files not found. Copy best_model.pkl, scaler.pkl, label_encoders.pkl to project root.',
            'field_choices': ["Engineering", "Medicine", "Business", "Arts", "Science", "Law"],
            'gender_choices': ["Male", "Female", "Other"]
        })

    context = {
        'field_choices': ["Engineering", "Medicine", "Business", "Arts", "Science", "Law"],
        'gender_choices': ["Male", "Female", "Other"]
    }

    #limit 
    if not request.user.is_authenticated:
        # Track prediction attempts in session
        if 'prediction_count' not in request.session:
            request.session['prediction_count'] = 0

        if request.session['prediction_count'] >= 5:
            context['error'] = "You have reached the maximum of 5 predictions. Please log in to continue predicting."
            return render(request, 'predictor/predict.html', context)

    if request.method == 'POST':
        try:
            # === Extract form data ===
            age = int(request.POST.get('age'))
            gender = request.POST.get('gender')
            field_of_study = request.POST.get('field_of_study')
            gpa = float(request.POST.get('gpa'))
            test_score = int(request.POST.get('test_score'))
            attendance_percentage = float(request.POST.get('attendance_percentage'))
            essay_score = int(request.POST.get('essay_score'))
            recommendation_letters = int(request.POST.get('recommendation_letters'))
            family_income = int(request.POST.get('family_income'))
            extracurricular_activities = int(request.POST.get('extracurricular_activities'))
            volunteer_hours = int(request.POST.get('volunteer_hours'))

            # Boolean fields
            is_minority = request.POST.get('is_minority') == 'on'
            first_generation = request.POST.get('first_generation') == 'on'
            disability_status = request.POST.get('disability_status') == 'on'
            previous_scholarship = request.POST.get('previous_scholarship') == 'on'

            # === Prepare input data ===
            input_data = pd.DataFrame([{
                'age': age,
                'gender': gender,
                'gpa': gpa,
                'family_income': family_income,
                'test_score': test_score,
                'extracurricular_activities': extracurricular_activities,
                'volunteer_hours': volunteer_hours,
                'essay_score': essay_score,
                'recommendation_letters': recommendation_letters,
                'attendance_percentage': attendance_percentage,
                'field_of_study': field_of_study,
                'is_minority': int(is_minority),
                'first_generation': int(first_generation),
                'disability_status': int(disability_status),
                'previous_scholarship': int(previous_scholarship)
            }])

            # Encode categorical variables
            input_data['gender'] = encoders['gender'].transform([gender])[0]
            input_data['field_of_study'] = encoders['field_of_study'].transform([field_of_study])[0]

            # Reorder columns
            columns = ['age', 'gender', 'gpa', 'family_income', 'test_score',
                       'extracurricular_activities', 'volunteer_hours', 'essay_score',
                       'recommendation_letters', 'attendance_percentage', 'field_of_study',
                       'is_minority', 'first_generation', 'disability_status', 'previous_scholarship']
            input_data = input_data[columns]

            # Scale
            input_scaled = scaler.transform(input_data)

            # Predict
            prediction = model.predict(input_scaled)[0]
            probability_raw = model.predict_proba(input_scaled)[0]

            probability_not_eligible = probability_raw[0] * 100
            probability_eligible = probability_raw[1] * 100
            confidence = max(probability_not_eligible, probability_eligible)

            # Save to DB if user is logged in
            if request.user.is_authenticated:
                PredictionHistory.objects.create(
                    user=request.user,
                    age=age,
                    gender=gender,
                    field_of_study=field_of_study,
                    gpa=gpa,
                    test_score=test_score,
                    attendance_percentage=attendance_percentage,
                    essay_score=essay_score,
                    recommendation_letters=recommendation_letters,
                    family_income=family_income,
                    extracurricular_activities=extracurricular_activities,
                    volunteer_hours=volunteer_hours,
                    is_minority=is_minority,
                    first_generation=first_generation,
                    disability_status=disability_status,
                    previous_scholarship=previous_scholarship,
                    prediction=prediction,
                    probability_eligible=probability_eligible,
                    probability_not_eligible=probability_not_eligible
                )
            else:
                # Increment session count for anonymous users
                request.session['prediction_count'] += 1

            # === Generate suggestions ===
            suggestions = []

            if prediction == 0:
                if gpa < 3.2:
                    suggestions.append(f"Improve GPA (current: {gpa:.2f}). Aim for 3.2+.")
                if test_score < 80:
                    suggestions.append("Try improving your standardized test score above 80.")
                if attendance_percentage < 90:
                    suggestions.append("Maintain attendance above 90%.")
                if extracurricular_activities < 3:
                    suggestions.append("Participate in more extracurricular activities.")
                if volunteer_hours < 60:
                    suggestions.append("Increase volunteer hours to 60+.")
                if essay_score < 80:
                    suggestions.append("Enhance the quality of your scholarship essay.")
                if recommendation_letters < 2:
                    suggestions.append("Consider getting at least 2 strong recommendation letters.")
            elif prediction == 1 and confidence < 70:
                suggestions.append("You are eligible, but strengthening academics can improve confidence.")

            if not suggestions:
                suggestions.append("Excellent profile! Keep maintaining your performance.")

            # === Update context ===
            context.update({
                'prediction': prediction,
                'probability_not_eligible': probability_not_eligible,
                'probability_eligible': probability_eligible,
                'confidence': confidence,
                'student_data': {
                    'age': age,
                    'gender': gender,
                    'field_of_study': field_of_study,
                    'gpa': gpa,
                    'test_score': test_score,
                    'attendance_percentage': attendance_percentage,
                    'essay_score': essay_score,
                    'recommendation_letters': recommendation_letters,
                    'family_income': family_income,
                    'extracurricular_activities': extracurricular_activities,
                    'volunteer_hours': volunteer_hours,
                    'first_generation': first_generation,
                },
                'suggestions': suggestions
            })

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"Prediction error: {error_details}")
            context['error'] = f"Prediction error: {str(e)}"
            context['error_details'] = error_details if context.get('DEBUG', False) else None

    return render(request, 'predictor/predict.html', context)
def contact_us(request):
    """Contact Us page view"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact_message = form.save(commit=False)
            if request.user.is_authenticated:
                contact_message.user = request.user
            contact_message.save()
            messages.success(request, "Your message has been sent successfully!")
            return redirect('contact_us')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ContactForm()

    return render(request, 'predictor/contact_us.html', {'form': form})