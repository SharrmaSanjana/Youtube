from flask import Blueprint, render_template
from flask_login import login_required
from app import db, models
from datetime import datetime, timedelta

trending = Blueprint('trending', __name__)

@trending.route('/trending')
@login_required
def trending_page():
    one_day_ago = datetime.utcnow() - timedelta(days=1)
    trending_videos = models.Video.query.filter(
        models.Video.timestamp >= one_day_ago,
        models.Video.privacy == 'public'
    ).order_by(models.Video.views.desc(), models.Video.likes.desc()).limit(10).all()
    
    trending_shorts = models.Video.query.filter(
        models.Video.timestamp >= one_day_ago,
        models.Video.length <= 59.9,
        models.Video.privacy == 'public'
    ).order_by(models.Video.views.desc(), models.Video.likes.desc()).limit(10).all()
    
    return render_template('trending.html', trending_videos=trending_videos, trending_shorts=trending_shorts)
