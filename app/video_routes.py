from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_from_directory, current_app
from flask_login import login_required, current_user
from app import db, models, forms
from werkzeug.utils import secure_filename
import os

video_routes = Blueprint('video_routes', __name__)

@video_routes.route('/detail/<int:video_id>', methods=['GET', 'POST'])
def video_detail(video_id):
    video = models.Video.query.get_or_404(video_id)
    if video.privacy == 'private' and video.user != current_user:
        flash('You do not have permission to view this video.', 'danger')
        return redirect(url_for('main.home'))
    form = forms.CommentForm()
    add_to_playlist_form = forms.AddToPlaylistForm()
    watch_later_form = forms.WatchLaterForm()
    save_offline_form = forms.SaveOfflineForm()
    if form.validate_on_submit():
        if current_user.is_authenticated:
            comment = models.Comment(
                text=form.comment.data,
                video_id=video.id,
                user_id=current_user.id,
                parent_id=form.parent_id.data if form.parent_id.data else None
            )
            db.session.add(comment)
            db.session.commit()
            notification = models.Notification(
                message=f"New comment on your video '{video.title}'",
                user_id=video.user_id
            )
            db.session.add(notification)
            db.session.commit()
            return redirect(url_for('video_routes.video_detail', video_id=video_id))
        else:
            flash('Please login to post comments.', 'warning')
    video.views += 1
    db.session.commit()
    recommended_videos = get_recommended_videos(video)
    return render_template('video_detail.html', video=video, form=form, add_to_playlist_form=add_to_playlist_form, watch_later_form=watch_later_form, save_offline_form=save_offline_form, recommended_videos=recommended_videos)

@video_routes.route('/like/<int:video_id>', methods=['POST'])
@login_required
def like(video_id):
    video = models.Video.query.get_or_404(video_id)
    existing_like = models.Like.query.filter_by(user_id=current_user.id, video_id=video_id).first()
    existing_dislike = models.Dislike.query.filter_by(user_id=current_user.id, video_id=video_id).first()

    if existing_like:
        db.session.delete(existing_like)
        video.likes_count -= 1
    else:
        if existing_dislike:
            db.session.delete(existing_dislike)
            video.dislikes_count -= 1
        new_like = models.Like(user_id=current_user.id, video_id=video_id)
        db.session.add(new_like)
        video.likes_count += 1

    db.session.commit()
    return jsonify({'likes': video.likes_count, 'dislikes': video.dislikes_count})

@video_routes.route('/dislike/<int:video_id>', methods=['POST'])
@login_required
def dislike(video_id):
    video = models.Video.query.get_or_404(video_id)
    existing_dislike = models.Dislike.query.filter_by(user_id=current_user.id, video_id=video_id).first()
    existing_like = models.Like.query.filter_by(user_id=current_user.id, video_id=video_id).first()

    if existing_dislike:
        db.session.delete(existing_dislike)
        video.dislikes_count -= 1
    else:
        if existing_like:
            db.session.delete(existing_like)
            video.likes_count -= 1
        new_dislike = models.Dislike(user_id=current_user.id, video_id=video_id)
        db.session.add(new_dislike)
        video.dislikes_count += 1

    db.session.commit()
    return jsonify({'likes': video.likes_count, 'dislikes': video.dislikes_count})

@video_routes.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@video_routes.route('/delete_video/<int:video_id>', methods=['POST'])
@login_required
def delete_video(video_id):
    video = models.Video.query.get_or_404(video_id)
    if video.user != current_user:
        flash('You do not have permission to delete this video.', 'danger')
        return redirect(url_for('main.profile'))
    db.session.delete(video)
    db.session.commit()
    flash('Your video has been deleted.', 'success')
    return redirect(url_for('main.profile'))

@video_routes.route('/latest_videos', methods=['GET'])
def latest_videos():
    page = request.args.get('page', 1, type=int)
    videos = models.Video.query.filter_by(privacy='public', is_short=False).order_by(models.Video.timestamp.desc()).paginate(page=page, per_page=5)
    video_list = [{
        'id': video.id,
        'title': video.title,
        'description': video.description,
        'thumbnail_name': video.thumbnail_name,
        'views': video.views,
        'length': video.length,
        'is_short': video.is_short
    } for video in videos.items]
    return jsonify(video_list)

@video_routes.route('/latest_shorts', methods=['GET'])
def latest_shorts():
    page = request.args.get('page', 1, type=int)
    shorts = models.Video.query.filter_by(privacy='public', is_short=True).order_by(models.Video.timestamp.desc()).paginate(page=page, per_page=5)
    short_list = [{
        'id': short.id,
        'title': short.title,
        'description': short.description,
        'thumbnail_name': short.thumbnail_name,
        'views': short.views,
        'length': short.length,
        'is_short': short.is_short
    } for short in shorts.items]
    return jsonify(short_list)

@video_routes.route('/increment_view/<int:video_id>', methods=['POST'])
def increment_view(video_id):
    video = models.Video.query.get_or_404(video_id)
    video.views += 1
    db.session.commit()
    return jsonify({'views': video.views})

def get_recommended_videos(video):
    # Simple recommendation logic based on category and tags
    recommended_videos = models.Video.query.filter(
        (models.Video.category_id == video.category_id) |
        (models.Video.tags.contains(video.tags))
    ).filter(models.Video.id != video.id).limit(5).all()
    return recommended_videos
