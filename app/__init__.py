from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from os import path
from flask_migrate import Migrate
from dotenv import load_dotenv
import os
from flask_mail import Mail
from flask_caching import Cache
import logging

load_dotenv()  # Load environment variables from .env file

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()
mail = Mail()
cache = Cache()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-here')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///database.db')
    app.config['UPLOAD_FOLDER'] = path.join(app.root_path, 'static', 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024 * 1024  # 10GB limit
    app.config['MAX_CONTENT_PATH'] = None  # No path length limit
    app.config['ALLOWED_EXTENSIONS'] = set(['mp4', 'avi', 'mov', 'wmv', 'mkv'])
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.example.com')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'true').lower() in ['true', '1', 't']
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
    app.config['CACHE_TYPE'] = os.getenv('CACHE_TYPE', 'simple')  # Cache type from environment variable

    # Add chunked upload support
    app.config['MAX_CONTENT_LENGTH'] = None  # Disable Flask's content length checking
    app.config['UPLOAD_CHUNK_SIZE'] = 8 * 1024 * 1024  # 8MB chunks for better performance

    # Create upload directory if it doesn't exist
    upload_dir = os.path.join(app.root_path, 'static', 'uploads')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    )

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    cache.init_app(app)

    from app import models  # Import models

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(models.User, int(user_id))

    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

    # Register blueprints with correct order and prefixes
    from app.routes import main
    app.register_blueprint(main)

    from app.video_routes import video_routes
    app.register_blueprint(video_routes, url_prefix='/video')

    from app.video_upload import video_upload
    app.register_blueprint(video_upload, url_prefix='/video')

    from app.user_routes import user_routes  # Import the new blueprint
    app.register_blueprint(user_routes)  # Register the new blueprint

    from app.subscriptions import subscriptions  # Import the new blueprint
    app.register_blueprint(subscriptions)  # Register the new blueprint

    from app.history import history  # Import the new blueprint
    app.register_blueprint(history)  # Register the new blueprint

    from app.trending import trending  # Import the new blueprint
    app.register_blueprint(trending)  # Register the new blueprint

    from app.settings import settings  # Import the new blueprint
    app.register_blueprint(settings)  # Register the new blueprint

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors.html', error_message="Page not found"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors.html', error_message="Internal server error"), 500

    @app.errorhandler(Exception)
    def handle_exception(e):
        db.session.rollback()
        return render_template('errors.html', error_message=str(e)), 500

    with app.app_context():
        db.create_all()
        admin_email = 'qbatau@gmail.com'
        admin_password = '1qazxdr4'
        if not models.User.query.filter_by(email=admin_email).first():
            admin_user = models.User(
                username='admin',
                email=admin_email,
                is_admin=True
            )
            admin_user.set_password(admin_password)
            db.session.add(admin_user)
            db.session.commit()

    return app

if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'false').lower() in ['true', '1', 't']
    create_app().run(debug=debug_mode)
