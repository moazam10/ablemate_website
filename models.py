from extensions import db
from flask_login import UserMixin
from datetime import datetime
from enum import Enum as PyEnum # Renamed to avoid conflict
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import relationship

# --- Enums for Choices ---

class UserType(PyEnum):
    """Defines the roles a user can have."""
    VOLUNTEER = "volunteer"
    DEPENDENT = "dependent"

class TaskStatus(PyEnum):
    """Defines the lifecycle status of a task."""
    PENDING = 'pending'
    APPROVED = 'approved'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled' # Added for completeness

class TaskCategory(PyEnum):
    """Categorizes tasks by their nature."""
    MEDICAL = "medical"
    GROCERY = "grocery"
    HOUSEHOLD = "household"
    OTHER = "other"

# --- Main Models ---

class User(db.Model, UserMixin):
    """
    Represents a user of the application.
    A user can be either a VOLUNTEER or a DEPENDENT, determined by 'user_type'.
    Fields for both roles are present; unused fields will be NULL.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(128), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    user_type = db.Column(db.Enum(UserType), nullable=False)

    # Personal Information
    first_name = db.Column(db.String(64))
    last_name = db.Column(db.String(64))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    # Verification Details
    aadhaar_filename = db.Column(db.String(255))
    aadhaar_uploaded_at = db.Column(db.DateTime)
    aadhaar_verification_status = db.Column(db.String(32), default='not_uploaded')
    verification_notes = db.Column(db.Text)

    # State and Timestamps
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # --- Volunteer-specific fields ---
    skills = db.Column(db.String(255))
    availability = db.Column(db.String(128))
    experience_level = db.Column(db.Integer, default=1)
    total_tasks_completed = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=5.0)

    # --- Dependent-specific fields ---
    needs_description = db.Column(db.Text)
    emergency_contact = db.Column(db.String(128))
    special_requirements = db.Column(db.Text)

    # --- Relationships ---
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    matches = relationship('TaskMatch', back_populates='volunteer', foreign_keys='TaskMatch.volunteer_id')

    def set_password(self, password):
        """Hashes and sets the user's password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Checks if the provided password matches the stored hash."""
        return check_password_hash(self.password_hash, password)

    def get_full_name(self):
        """Returns the user's full name, or username if names are not set."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username

class Task(db.Model):
    """Represents a task created by a dependent that needs to be fulfilled by a volunteer."""
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.Enum(TaskCategory), default=TaskCategory.OTHER)
    status = db.Column(db.Enum(TaskStatus), default=TaskStatus.PENDING)

    # Location & Scheduling
    address = db.Column(db.String(255))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    scheduled_time = db.Column(db.DateTime)
    estimated_duration = db.Column(db.String(50))

    # Details
    urgency_level = db.Column(db.Integer, default=1)
    required_skills = db.Column(db.String(255))
    notes = db.Column(db.Text)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # --- Foreign Keys & Relationships ---
    # The user who needs the help (the dependent)
    dependent_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    dependent = relationship("User", backref="created_tasks", foreign_keys=[dependent_id])

    # The volunteer assigned to the task
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    assignee = relationship("User", foreign_keys=[assigned_to_id])

class TaskMatch(db.Model):
    """Represents a potential match between a task and a volunteer."""
    __tablename__ = 'task_matches'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Match quality metrics
    match_score = db.Column(db.Float)
    distance_km = db.Column(db.Float)
    skill_compatibility = db.Column(db.Float)
    availability_match = db.Column(db.Float)

    # Relationship to access volunteer details (e.g., match.volunteer.get_full_name())
    volunteer = db.relationship('User', back_populates='matches', foreign_keys=[volunteer_id])
    task = db.relationship('Task', backref='matches')

class Review(db.Model):
    """Represents a review left by one user for another after a task is completed."""
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('tasks.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reviewee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.Float, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    task = db.relationship('Task', backref='reviews')
    reviewer = db.relationship('User', foreign_keys=[reviewer_id])
    reviewee = db.relationship('User', foreign_keys=[reviewee_id])

class Notification(db.Model):
    """Represents a notification sent to a user."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(50))  # e.g., 'new_task', 'match_found', 'task_completed'
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to access the user from a notification object
    user = db.relationship("User", back_populates="notifications")