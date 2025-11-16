from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, jsonify, current_app
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)
from werkzeug.security import generate_password_hash
from datetime import datetime
import os
import json
import logging

# Internal application imports
from models import (
    User, Task, TaskMatch, Review, Notification,
    UserType, TaskStatus, TaskCategory
)
from forms import (
    LoginForm, VolunteerSignupForm, DependentSignupForm,
    TaskCreationForm, ProfileUpdateForm,
    TaskStatusUpdateForm, ReviewForm
)
from extensions import db
from matching_service import MatchingService
from aadhaar_verification import AadhaarVerificationService

# Blueprint definitions
main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)
dashboard_bp = Blueprint('dashboard', __name__)
tasks_bp = Blueprint('tasks', __name__)
profile_bp = Blueprint('profile', __name__)

# Initialize matching service
matching_service = MatchingService()

@main_bp.route('/')
def index():
    return render_template('index.html')

# Authentication routes
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        logging.debug("✅ Login form validated")
        
        user = User.query.filter(
            (User.username == form.username_or_email.data) | 
            (User.email == form.username_or_email.data)
        ).first()
        
        if user and user.check_password(form.password.data):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard.home'))

        else:
            flash('Invalid email/username or password', 'danger')
            logging.warning("❌ Login failed: Invalid credentials")
    else:
        logging.debug(f"Login form errors: {form.errors}")
    
    return render_template('auth/login.html', form=form)
@auth_bp.route('/signup/volunteer', methods=['GET', 'POST'])
def signup_volunteer():
    form = VolunteerSignupForm()
    if form.validate_on_submit():
        logging.debug("✅ Volunteer form validated")

        existing_user = User.query.filter((User.email == form.email.data) | 
                                          (User.username == form.username.data)).first()
        if existing_user:
            flash('User with this email or username already exists', 'error')
            return render_template('auth/signup_volunteer.html', form=form)

        try:
            verification_service = AadhaarVerificationService()
            aadhaar_file = form.aadhaar_pdf.data

            if not aadhaar_file:
                flash('Aadhaar card PDF is required for registration', 'error')
                return render_template('auth/signup_volunteer.html', form=form)

            file_path, filename = verification_service.save_uploaded_file(aadhaar_file)
            user_details = {
                'first_name': form.first_name.data,
                'last_name': form.last_name.data
            }
            verification_result = verification_service.verify_pdf_document(file_path, user_details)

            user = User(
                username=form.username.data,
                email=form.email.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                phone=form.phone.data,
                address=form.address.data,
                user_type=UserType.VOLUNTEER,
                skills=form.skills.data,
                availability=form.availability.data,
                experience_level=form.experience_level.data,
                aadhaar_filename=filename,
                aadhaar_uploaded_at=datetime.utcnow(),
                aadhaar_verification_status='verified' if verification_result['is_valid'] else 'pending',
                verification_notes=json.dumps(verification_result)
            )
            user.set_password(form.password.data)

            db.session.add(user)
            db.session.commit()

            if verification_result['is_valid']:
                flash('Registration successful! Your Aadhaar has been verified. Please log in.', 'success')
            else:
                flash('Registration successful! Your Aadhaar is under review.', 'warning')

            return redirect(url_for('auth.login'))

        except ValueError as e:
            logging.error(f"Aadhaar upload error: {str(e)}")
            flash(f'File upload error: {str(e)}', 'error')
        except Exception as e:
            logging.error(f"Volunteer signup error: {str(e)}")
            flash('An error occurred during registration. Please try again.', 'error')
    else:
        logging.warning("❌ Volunteer form validation failed")
        logging.debug(f"Form errors: {form.errors}")

    return render_template('auth/signup_volunteer.html', form=form)


@auth_bp.route('/signup/dependent', methods=['GET', 'POST'])
def signup_dependent():
    form = DependentSignupForm()

    # Log form and file data for debugging
    if request.method == 'POST':
        logging.debug("🔍 POST received: request.form = %s", request.form)
        logging.debug("📎 request.files = %s", request.files)
        logging.debug("📋 Form data = %s", form.data)

    if form.validate_on_submit():
        logging.debug("✅ Dependent form validated")

        # Check if user already exists
        existing_user = User.query.filter(
            (User.email == form.email.data) | 
            (User.username == form.username.data)
        ).first()
        if existing_user:
            flash('User with this email or username already exists', 'error')
            return render_template('auth/signup_dependent.html', form=form)

        try:
            # Aadhaar file handling
            verification_service = AadhaarVerificationService()
            aadhaar_file = form.aadhaar_pdf.data

            if not aadhaar_file:
                flash('Aadhaar card PDF is required for registration', 'error')
                logging.warning("🚫 Aadhaar file is missing in form data")
                return render_template('auth/signup_dependent.html', form=form)

            # Save uploaded file and verify
            file_path, filename = verification_service.save_uploaded_file(aadhaar_file)
            user_details = {
                'first_name': form.first_name.data,
                'last_name': form.last_name.data
            }
            verification_result = verification_service.verify_pdf_document(file_path, user_details)

            # Create and save the new user
            user = User(
                username=form.username.data,
                email=form.email.data,
                first_name=form.first_name.data,
                last_name=form.last_name.data,
                phone=form.phone.data,
                address=form.address.data,
                user_type=UserType.DEPENDENT,
                needs_description=form.needs_description.data,
                emergency_contact=form.emergency_contact.data,
                special_requirements=form.special_requirements.data,
                aadhaar_filename=filename,
                aadhaar_uploaded_at=datetime.utcnow(),
                aadhaar_verification_status='verified' if verification_result['is_valid'] else 'pending',
                verification_notes=json.dumps(verification_result)
            )
            user.set_password(form.password.data)

            db.session.add(user)
            db.session.commit()

            if verification_result['is_valid']:
                flash('Registration successful! Your Aadhaar has been verified. Please log in.', 'success')
            else:
                flash('Registration successful! Your Aadhaar is under review.', 'warning')

            return redirect(url_for('auth.login'))

        except ValueError as e:
            logging.error(f"Aadhaar upload error: {str(e)}")
            flash(f'File upload error: {str(e)}', 'error')

        except Exception as e:
            logging.exception("❌ Unexpected error during dependent signup")
            flash('An error occurred during registration. Please try again.', 'error')
    else:
        if request.method == 'POST':
            logging.warning("❌ Dependent form validation failed")
            logging.debug(f"Form errors: {form.errors}")
            if 'aadhaar_pdf' not in request.files:
                logging.warning("📛 request.files is missing 'aadhaar_pdf' completely")

    return render_template('auth/signup_dependent.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))

# Dashboard routes
@dashboard_bp.route('/')
@login_required
def home():
    if current_user.user_type == UserType.VOLUNTEER:
        return redirect(url_for('dashboard.volunteer'))
    else:
        return redirect(url_for('dashboard.dependent'))

@dashboard_bp.route('/volunteer')
@login_required
def volunteer():
    if current_user.user_type != UserType.VOLUNTEER:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.home'))
    
    # Get available tasks for matching
    available_tasks = Task.query.filter_by(status=TaskStatus.PENDING).order_by(Task.created_at.desc()).limit(10).all()
    
    # Get volunteer's assigned tasks
    assigned_tasks = Task.query.filter_by(assigned_to_id=current_user.id).order_by(Task.created_at.desc()).limit(5).all()
    
    # Get recent notifications
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(Notification.created_at.desc()).limit(5).all()
    
    return render_template('dashboard/volunteer_dashboard.html', 
                         available_tasks=available_tasks,
                         assigned_tasks=assigned_tasks,
                         notifications=notifications)

@dashboard_bp.route('/dependent')
@login_required
def dependent():
    if current_user.user_type != UserType.DEPENDENT:
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.home'))
    
    # Get user's created tasks
    # This is the corrected line
    my_tasks = Task.query.filter_by(dependent_id=current_user.id).order_by(Task.created_at.desc()).limit(10).all()
    
    # Get recent notifications
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(Notification.created_at.desc()).limit(5).all()
    
    return render_template('dashboard/dependent_dashboard.html', 
                         my_tasks=my_tasks,
                         notifications=notifications)

# Task routes
@tasks_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_task():
    if current_user.user_type != UserType.DEPENDENT:
        flash('Only dependents can create tasks', 'error')
        return redirect(url_for('dashboard.home'))

    form = TaskCreationForm()
    google_maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY")

    if form.validate_on_submit():
        task = Task(
            title=form.title.data,
            description=form.description.data,
            category=TaskCategory(form.category.data),
            urgency_level=form.urgency_level.data,
            estimated_duration=form.estimated_duration.data,
            location=form.location.data,
            latitude=float(form.latitude.data) if form.latitude.data else None,
            longitude=float(form.longitude.data) if form.longitude.data else None,
            required_skills=form.required_skills.data,
            scheduled_time=form.scheduled_time.data,
            notes=form.notes.data,
            created_by_id=current_user.id,
            dependent_id=current_user.id,
            status="PENDING"
        )

        db.session.add(task)
        db.session.commit()

        # Find potential matches
        try:
            matching_service.find_matches(task.id)
        except Exception as e:
            current_app.logger.error(f"Error finding matches for task {task.id}: {str(e)}")

        flash('Task created successfully!', 'success')
        return redirect(url_for('dashboard.dependent'))

    return render_template('tasks/create_task.html', form=form, google_maps_api_key=google_maps_api_key)


@tasks_bp.route('/<int:task_id>')
@login_required
def task_details(task_id):
    task = Task.query.get_or_404(task_id)
    
    # Check if user has permission to view this task
    if (current_user.id != task.created_by_id and 
        current_user.id != task.assigned_to_id and
        current_user.user_type != UserType.VOLUNTEER):
        flash('Access denied', 'error')
        return redirect(url_for('dashboard.home'))
    
    # Get task matches if user is the creator
    matches = []
    if current_user.id == task.created_by_id:
        matches = TaskMatch.query.filter_by(task_id=task_id).order_by(TaskMatch.match_score.desc()).all()
    
    return render_template('tasks/task_details.html', task=task, matches=matches)

@tasks_bp.route('/<int:task_id>/volunteer', methods=['POST'])
@login_required
def volunteer_for_task(task_id):
    if current_user.user_type != UserType.VOLUNTEER:
        flash('Only volunteers can volunteer for tasks', 'error')
        return redirect(url_for('dashboard.home'))
    
    task = Task.query.get_or_404(task_id)
    
    if task.status != TaskStatus.PENDING:
        flash('This task is no longer available', 'error')
        return redirect(url_for('tasks.task_details', task_id=task_id))
    
    # Check if already volunteered
    existing_match = TaskMatch.query.filter_by(task_id=task_id, volunteer_id=current_user.id).first()
    if existing_match:
        flash('You have already volunteered for this task', 'info')
        return redirect(url_for('tasks.task_details', task_id=task_id))
    
    # Create match record
    match_score = matching_service.calculate_match_score(task, current_user)
    task_match = TaskMatch(
        task_id=task_id,
        volunteer_id=current_user.id,
        match_score=match_score
    )
    
    db.session.add(task_match)
    
    # Create notification for task creator
    notification = Notification(
        user_id=task.dependent_id,
        title='Volunteer Interest',    
        message=(
        f"{current_user.first_name} {current_user.last_name} has volunteered "
        f"for your task '{task.title}'. Please review and approve."
    ),
        is_read=False,
        type='info'

    )
    db.session.add(notification)
    db.session.commit()
    
    flash('Successfully volunteered for this task!', 'success')
    return redirect(url_for('tasks.task_details', task_id=task_id))

@tasks_bp.route('/<int:task_id>/approve/<int:volunteer_id>', methods=['POST'])
@login_required
def approve_volunteer(task_id, volunteer_id):
    task = Task.query.get_or_404(task_id)
    
    if current_user.id != task.created_by_id:
        flash('Only task creators can approve volunteers', 'error')
        return redirect(url_for('dashboard.home'))
    
    if task.status != TaskStatus.PENDING:
        flash('This task has already been assigned', 'error')
        return redirect(url_for('tasks.task_details', task_id=task_id))
    
    # Update task status and assign volunteer
    task.status = TaskStatus.APPROVED
    task.assigned_to_id = volunteer_id
    
    # Create notifications
    volunteer_notification = Notification(
        user_id=volunteer_id,
        title='Task Approved',
        message=f'Your volunteer request for "{task.title}" has been approved!',
        type='success'
    )
    db.session.add(volunteer_notification)
    
    db.session.commit()
    
    flash('Volunteer approved successfully!', 'success')
    return redirect(url_for('tasks.task_details', task_id=task_id))

@tasks_bp.route('/my-tasks')
@login_required
def my_tasks():
    if current_user.user_type == UserType.VOLUNTEER:
        tasks = Task.query.filter_by(assigned_to_id=current_user.id).order_by(Task.created_at.desc()).all()
    else:
        tasks = Task.query.filter_by(created_by_id=current_user.id).order_by(Task.created_at.desc()).all()
    
    return render_template('tasks/my_tasks.html', tasks=tasks)

@tasks_bp.route('/<int:task_id>/complete', methods=['POST'])
@login_required
def complete_task(task_id):
    task = Task.query.get_or_404(task_id)
    
    if current_user.id != task.assigned_to_id:
        flash('Only assigned volunteers can mark tasks as complete', 'error')
        return redirect(url_for('dashboard.home'))
    
    task.status = TaskStatus.COMPLETED
    task.completed_at = db.func.current_timestamp()
    
    # Update volunteer stats
    current_user.total_tasks_completed += 1
    
    # Create notification for task creator
    notification = Notification(
        user_id=task.created_by_id,
        title='Task Completed',
        message=f'Your task "{task.title}" has been marked as completed!',
        type='success'
    )
    db.session.add(notification)
    
    db.session.commit()
    
    flash('Task marked as completed!', 'success')
    return redirect(url_for('tasks.my_tasks'))

# Profile routes
@profile_bp.route('/')
@login_required
def profile():
    form = ProfileUpdateForm(obj=current_user)
    return render_template('profile/profile.html', form=form)

@profile_bp.route('/update', methods=['POST'])
@login_required
def update_profile():
    form = ProfileUpdateForm()
    if form.validate_on_submit():
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.phone = form.phone.data
        current_user.address = form.address.data
        
        if current_user.user_type == UserType.VOLUNTEER:
            current_user.skills = form.skills.data
            current_user.availability = form.availability.data
        else:
            current_user.needs_description = form.needs_description.data
            current_user.emergency_contact = form.emergency_contact.data
            current_user.special_requirements = form.special_requirements.data
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
    
    return redirect(url_for('profile.profile'))

# API endpoint for getting location coordinates
@main_bp.route('/api/geocode')
@login_required
def geocode():
    address = request.args.get('address')
    if not address:
        return jsonify({'error': 'Address parameter required'}), 400
    
    # This would integrate with Google Maps Geocoding API
    # For now, return mock coordinates
    return jsonify({
        'lat': 40.7128,
        'lng': -74.0060,
        'formatted_address': address
    })
