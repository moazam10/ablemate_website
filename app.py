import os
import logging
from flask import Flask
from flask_migrate import Migrate
from werkzeug.middleware.proxy_fix import ProxyFix

# Import extensions
from extensions import db, login_manager



# Create the Flask app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///ablemate.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)  # ✅ Flask-Migrate enabled
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

# User loader
@login_manager.user_loader
def load_user(user_id):
    from models import User  # Lazy import to avoid circular dependency
    return User.query.get(int(user_id))

# Import models to register them with SQLAlchemy
with app.app_context():
    import models  # Ensures models are registered before migration
    db.create_all()

# Import and register blueprints
from routes import main_bp, auth_bp, dashboard_bp, tasks_bp, profile_bp
app.register_blueprint(main_bp)
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
app.register_blueprint(tasks_bp, url_prefix='/tasks')
app.register_blueprint(profile_bp, url_prefix='/profile')

import seed_test_data
