import math
import json
import logging
from typing import List
from sqlalchemy import and_
from models import User, Task, TaskMatch, UserType, TaskStatus
from app import db

class MatchingService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    # === COLLABORATIVE FILTERING: Task Recommendations Based on Past Preferences ===
    def get_recommended_tasks(self, volunteer_id: int, limit: int = 10) -> List[Task]:
        try:
            volunteer = User.query.get(volunteer_id)
            if not volunteer or volunteer.user_type != UserType.VOLUNTEER:
                return []

            # Get all pending tasks
            pending_tasks = Task.query.filter_by(status=TaskStatus.PENDING).all()
            task_scores = []

            for task in pending_tasks:
                score = self.calculate_match_score(task, volunteer)
                task_scores.append((task, score))

            task_scores.sort(key=lambda x: x[1], reverse=True)
            return [task for task, score in task_scores[:limit]]

        except Exception as e:
            self.logger.error(f"Error getting recommended tasks: {str(e)}")
            return []

    # === MAIN MATCH FINDER USING CONTENT-BASED FILTERING + RL Scoring ===
    def find_matches(self, task_id: int) -> List[TaskMatch]:
        task = Task.query.get(task_id)
        if not task:
            self.logger.error(f"Task {task_id} not found")
            return []

        volunteers = User.query.filter(
            and_(User.user_type == UserType.VOLUNTEER, User.is_active == True)
        ).all()

        matches = []
        for volunteer in volunteers:
            try:
                score = self.calculate_match_score(task, volunteer)
                if score > 0.3:
                    match = TaskMatch(
                        task_id=task_id,
                        volunteer_id=volunteer.id,
                        match_score=score,
                        distance_km=self.calculate_distance(task, volunteer),
                        skill_compatibility=self.calculate_skill_compatibility(task, volunteer),
                        availability_match=self.calculate_availability_match(task, volunteer)
                    )
                    matches.append(match)
            except Exception as e:
                self.logger.error(f"Error matching volunteer {volunteer.id}: {e}")

        matches.sort(key=lambda x: x.match_score, reverse=True)
        for match in matches[:10]:
            existing = TaskMatch.query.filter_by(task_id=task_id, volunteer_id=match.volunteer_id).first()
            if not existing:
                db.session.add(match)

        try:
            db.session.commit()
        except Exception as e:
            self.logger.error(f"Error saving matches: {e}")
            db.session.rollback()

        return matches

    # === CONTENT-BASED FILTERING: Match Score Logic ===
    def calculate_match_score(self, task: Task, volunteer: User) -> float:
        try:
            weights = {
                'distance': 0.25,
                'skills': 0.30,
                'availability': 0.20,
                'experience': 0.15,
                'rating': 0.10
            }

            distance_score = self.calculate_distance_score(task, volunteer)
            skill_score = self.calculate_skill_compatibility(task, volunteer)
            availability_score = self.calculate_availability_match(task, volunteer)
            experience_score = self.calculate_experience_score(volunteer)
            rating_score = volunteer.rating / 5.0

            urgency_multiplier = 1.0 + (task.urgency_level - 1) * 0.1

            return min(1.0, (
                distance_score * weights['distance'] +
                skill_score * weights['skills'] +
                availability_score * weights['availability'] +
                experience_score * weights['experience'] +
                rating_score * weights['rating']
            ) * urgency_multiplier)
        except Exception as e:
            self.logger.error(f"Error calculating match score: {str(e)}")
            return 0.0

    def calculate_distance(self, task: Task, volunteer: User) -> float:
        if not all([task.latitude, task.longitude, volunteer.latitude, volunteer.longitude]):
            return 50.0
        return self.haversine_distance(task.latitude, task.longitude, volunteer.latitude, volunteer.longitude)

    def calculate_distance_score(self, task: Task, volunteer: User) -> float:
        d = self.calculate_distance(task, volunteer)
        return 1.0 if d <= 5 else 0.8 if d <= 10 else 0.6 if d <= 20 else 0.4 if d <= 50 else 0.2

    def calculate_skill_compatibility(self, task: Task, volunteer: User) -> float:
        try:
            if not task.required_skills or not volunteer.skills:
                return 0.5

            required = set(map(str.strip, task.required_skills.lower().split(',')))
            skills = set(map(str.strip, volunteer.skills.lower().split(',')))
            match_ratio = len(required & skills) / len(required) if required else 0
            boost = volunteer.experience_level * 0.1

            return min(1.0, match_ratio + boost)
        except:
            return 0.5

    def calculate_availability_match(self, task: Task, volunteer: User) -> float:
        try:
            if not volunteer.availability:
                return 0.5
            availability = volunteer.availability.lower()
            if task.scheduled_time:
                day = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][task.scheduled_time.weekday()]
                hour = task.scheduled_time.hour
                score = 0.5
                if day in availability: score += 0.3
                if 'morning' in availability and 6 <= hour < 12: score += 0.2
                if 'afternoon' in availability and 12 <= hour < 17: score += 0.2
                if 'evening' in availability and 17 <= hour < 22: score += 0.2
                return min(1.0, score)
            return 0.7
        except:
            return 0.5

    def calculate_experience_score(self, volunteer: User) -> float:
        level = volunteer.experience_level / 4.0
        completed = volunteer.total_tasks_completed
        if completed >= 50: task_score = 1.0
        elif completed >= 20: task_score = 0.8
        elif completed >= 10: task_score = 0.6
        elif completed >= 5: task_score = 0.4
        else: task_score = 0.2
        return (level + task_score) / 2

    def haversine_distance(self, lat1, lon1, lat2, lon2):
        try:
            lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
            dlat, dlon = lat2 - lat1, lon2 - lon1
            a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
            return 6371 * 2 * math.asin(math.sqrt(a))
        except:
            return 50.0

    # === REINFORCEMENT LEARNING: Update on Task Completion ===
    def update_volunteer_score(self, volunteer_id: int, task_completed: bool, rating_received: float = None):
        try:
            volunteer = User.query.get(volunteer_id)
            if not volunteer: return

            if task_completed:
                volunteer.total_tasks_completed += 1
                if rating_received:
                    total_reviews = len(volunteer.reviews_received.all())
                    if total_reviews > 0:
                        volunteer.rating = (volunteer.rating * total_reviews + rating_received) / (total_reviews + 1)
                    else:
                        volunteer.rating = rating_received
            else:
                volunteer.rating = max(1.0, volunteer.rating - 0.1)

            db.session.commit()
        except Exception as e:
            self.logger.error(f"Error updating volunteer score: {str(e)}")
            db.session.rollback()
