# seed_test_data.py

import random
from datetime import datetime, timedelta, timezone
from app import app, db
from models import User, Task, UserType, TaskStatus, TaskCategory # Make sure to import all needed models

# The @app.cli.command() decorator registers a new command with the `flask` executable
@app.cli.command("seed-db")
def seed_data():
    """Seeds the database with initial test data."""
    
    # Use the application context
    with app.app_context():
        # Drop and recreate the database for a clean slate
        db.drop_all()
        db.create_all()
        print("Database cleared and recreated.")

        # --- Constants for seed data ---
        DEPENDENT_NAMES = ["Alice", "Bob", "Cathy", "David", "Eva"]
        VOLUNTEER_NAMES = ["Vijay", "Riya", "Samar", "Kiran", "Neha"]
        SKILL_SETS = [
            "grocery,walking", "cooking,driving", "reading,cleaning",
            "first aid,medication", "gardening,pet care"
        ]
        AVAILABILITIES = ["morning", "afternoon", "evening", "weekends"]
        ADDRESSES = [
            "123 MG Road, Bengaluru", "456 Indiranagar, Bengaluru", "789 Koramangala, Bengaluru"
        ]

        # --- Create Dependent Users ---
        dependents = []
        for i, name in enumerate(DEPENDENT_NAMES):
            dep = User(
                username=f"dep{i}", email=f"dep{i}@ablemate.org",
                first_name=name, last_name="Dependent", user_type=UserType.DEPENDENT,
                phone=f"999000000{i}", address=random.choice(ADDRESSES),
                needs_description="Need help with daily tasks", emergency_contact="9999999999",
                latitude=12.9716 + i * 0.001, longitude=77.5946 + i * 0.001, is_active=True
            )
            dep.set_password("testpass")
            db.session.add(dep)
            dependents.append(dep)

        # --- Create Volunteer Users ---
        volunteers = []
        for i, name in enumerate(VOLUNTEER_NAMES):
            vol = User(
                username=f"vol{i}", email=f"vol{i}@ablemate.org",
                first_name=name, last_name="Volunteer", user_type=UserType.VOLUNTEER,
                phone=f"888000000{i}", address=random.choice(ADDRESSES),
                skills=SKILL_SETS[i % len(SKILL_SETS)], availability=random.choice(AVAILABILITIES),
                experience_level=random.randint(1, 4), rating=round(random.uniform(3.5, 5.0), 1),
                total_tasks_completed=random.randint(0, 20), latitude=12.9716 + i * 0.001,
                longitude=77.5946 + i * 0.001, is_active=True
            )
            vol.set_password("testpass")
            db.session.add(vol)
            volunteers.append(vol)

        db.session.flush() # Flush to assign IDs before creating tasks

        # --- Create Tasks ---
        for j in range(10):
            assigned_dep = dependents[j % len(dependents)]
            task = Task(
                title=f"Help Task {j}", description="Need help with basic chores",
                address=assigned_dep.address, latitude=assigned_dep.latitude,
                longitude=assigned_dep.longitude, urgency_level=random.randint(1, 5),
                required_skills=SKILL_SETS[j % len(SKILL_SETS)],
                scheduled_time=datetime.now(timezone.utc) + timedelta(days=j),
                dependent_id=assigned_dep.id, # Set the foreign key
                status=TaskStatus.PENDING
            )
            db.session.add(task)

        db.session.commit()
        print("✅ Seeded test data successfully.")