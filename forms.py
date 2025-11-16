from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SelectField, TextAreaField, IntegerField, FloatField, BooleanField, DateTimeField, HiddenField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional
from models import TaskCategory, UserType

class LoginForm(FlaskForm):
    username_or_email = StringField('Username or Email', validators=[DataRequired(), Length(min=4, max=64)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])

class VolunteerSignupForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2, max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(min=2, max=64)])
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    address = TextAreaField('Address', validators=[DataRequired()])
    skills = TextAreaField('Skills & Expertise', validators=[DataRequired()], 
                          description='List your skills separated by commas (e.g., driving, cooking, tech support)')
    experience_level = SelectField('Experience Level', 
                                 choices=[('1', 'Beginner'), ('2', 'Intermediate'), ('3', 'Advanced'), ('4', 'Expert')],
                                 coerce=int, validators=[DataRequired()])
    availability = TextAreaField('Availability', validators=[DataRequired()],
                                description='Describe your general availability (e.g., weekdays after 5pm, weekends)')
    aadhaar_pdf = FileField('Aadhaar Card (PDF)', validators=[
        FileRequired(message='Aadhaar card PDF is required for verification'),
        FileAllowed(['pdf'], 'Only PDF files are allowed')
    ], description='Upload your Aadhaar card in PDF format for identity verification')

class DependentSignupForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2, max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(min=2, max=64)])
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, max=128)])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    address = TextAreaField('Address', validators=[DataRequired()])
    needs_description = TextAreaField('Support Needs', validators=[DataRequired()],
                                    description='Describe the type of assistance you typically need')
    emergency_contact = StringField('Emergency Contact', validators=[DataRequired()],
                                  description='Name and phone number of emergency contact')
    special_requirements = TextAreaField('Special Requirements', validators=[Optional()],
                                       description='Any special requirements or accessibility needs')
    aadhaar_pdf = FileField('Aadhaar Card (PDF)', validators=[
        FileRequired(message='Aadhaar card PDF is required for verification'),
        FileAllowed(['pdf'], 'Only PDF files are allowed')
    ], description='Upload your Aadhaar card in PDF format for identity verification')

class TaskCreationForm(FlaskForm):
    title = StringField('Task Title', validators=[DataRequired(), Length(min=5, max=200)])
    description = TextAreaField('Task Description', validators=[DataRequired(), Length(min=10, max=1000)])
    category = SelectField('Category', 
                          choices=[(cat.value, cat.value.replace('_', ' ').title()) for cat in TaskCategory],
                          validators=[DataRequired()])
    urgency_level = SelectField('Urgency Level',
                               choices=[('1', 'Low'), ('2', 'Medium'), ('3', 'High'), ('4', 'Very High'), ('5', 'Emergency')],
                               coerce=int, validators=[DataRequired()])
    estimated_duration = IntegerField('Estimated Duration (minutes)', 
                                    validators=[DataRequired(), NumberRange(min=15, max=480)])
    location = StringField('Location', validators=[DataRequired()])
    latitude = HiddenField('Latitude')
    longitude = HiddenField('Longitude')
    required_skills = TextAreaField('Required Skills', validators=[Optional()],
                                  description='List any specific skills needed (optional)')
    scheduled_time = DateTimeField('Preferred Date & Time', validators=[Optional()],
                                 format='%Y-%m-%dT%H:%M')
    notes = TextAreaField('Additional Notes', validators=[Optional()])

class ProfileUpdateForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2, max=64)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(min=2, max=64)])
    phone = StringField('Phone Number', validators=[DataRequired(), Length(min=10, max=20)])
    address = TextAreaField('Address', validators=[DataRequired()])
    
    # Volunteer specific fields
    skills = TextAreaField('Skills & Expertise', validators=[Optional()])
    availability = TextAreaField('Availability', validators=[Optional()])
    
    # Dependent specific fields
    needs_description = TextAreaField('Support Needs', validators=[Optional()])
    emergency_contact = StringField('Emergency Contact', validators=[Optional()])
    special_requirements = TextAreaField('Special Requirements', validators=[Optional()])

class TaskStatusUpdateForm(FlaskForm):
    status = SelectField('Status', 
                        choices=[('approved', 'Approve'), ('cancelled', 'Cancel')],
                        validators=[DataRequired()])
    notes = TextAreaField('Notes', validators=[Optional()])

class ReviewForm(FlaskForm):
    rating = SelectField('Rating',
                        choices=[('5', '5 - Excellent'), ('4', '4 - Good'), ('3', '3 - Average'), 
                                ('2', '2 - Poor'), ('1', '1 - Very Poor')],
                        coerce=int, validators=[DataRequired()])
    comment = TextAreaField('Comment', validators=[Optional(), Length(max=500)])
