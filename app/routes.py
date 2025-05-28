from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, send_from_directory, current_app
from flask_login import current_user, login_required
from app import db, models, forms
from datetime import datetime
from app.utils import get_recommended_videos

main = Blueprint('main', __name__)

@main.route('/video/<int:video_id>', methods=['GET', 'POST'])
def video_detail(video_id):
    video = models.Video.query.get_or_404(video_id)
    if video.privacy == 'private' and video.user != current_user:
        flash('You do not have permission to view this video.', 'danger')
        return redirect(url_for('main.home'))
    form = forms.CommentForm()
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
            return redirect(url_for('main.video_detail', video_id=video_id))
        else:
            flash('Please login to post comments.', 'warning')
    video.views += 1
    db.session.commit()
    if current_user.is_authenticated:
        history_entry = models.History(user_id=current_user.id, video_id=video.id)
        db.session.add(history_entry)
        db.session.commit()
    comments = models.Comment.query.filter_by(video_id=video.id, parent_id=None).order_by(models.Comment.timestamp.desc()).all()
    recommended_videos = get_recommended_videos(video)
    return render_template('video_detail.html', video=video, form=form, comments=comments, recommended_videos=recommended_videos)

@main.route('/like/<int:video_id>', methods=['POST'])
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

@main.route('/dislike/<int:video_id>', methods=['POST'])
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

@main.route('/subscribe/<int:user_id>', methods=['POST'])
@login_required
def subscribe(user_id):
    user = models.User.query.get_or_404(user_id)
    if user == current_user:
        flash('You cannot subscribe to yourself.', 'danger')
        return redirect(url_for('main.home'))
    
    subscription = models.Subscription.query.filter_by(subscriber_id=current_user.id, subscribed_id=user_id).first()
    if subscription:
        flash('You are already subscribed to this user.', 'info')
    else:
        new_subscription = models.Subscription(subscriber_id=current_user.id, subscribed_id=user_id)
        user.subscription_count += 1  # Increment subscription count
        db.session.add(new_subscription)
        db.session.commit()
        flash(f'You have subscribed to {user.username}.', 'success')
    
    return redirect(url_for('main.home'))

@main.route('/unsubscribe/<int:user_id>', methods=['POST'])
@login_required
def unsubscribe(user_id):
    user = models.User.query.get_or_404(user_id)
    subscription = models.Subscription.query.filter_by(subscriber_id=current_user.id, subscribed_id=user_id).first()
    if subscription:
        db.session.delete(subscription)
        user.subscription_count -= 1  # Decrement subscription count
        db.session.commit()
        flash(f'You have unsubscribed from {user.username}.', 'success')
    else:
        flash('You are not subscribed to this user.', 'info')
    
    return redirect(url_for('main.home'))

@main.route('/')
def home():
    page = request.args.get('page', 1, type=int)
    videos = models.Video.query.filter_by(privacy='public', is_short=False).order_by(models.Video.timestamp.desc()).paginate(page=page, per_page=5)
    return render_template('home.html', videos=videos)

@main.route('/shorts')
def shorts():
    page = request.args.get('page', 1, type=int)
    shorts = models.Video.query.filter_by(privacy='public', is_short=True).order_by(models.Video.timestamp.desc()).paginate(page=page, per_page=5)
    return render_template('shorts.html', shorts=shorts)

@main.route('/search')
def search():
    query = request.args.get('query')
    upload_date = request.args.get('upload_date')
    video_length = request.args.get('video_length')
    view_count = request.args.get('view_count')
    
    filters = (models.Video.title.contains(query) | models.Video.description.contains(query) | models.Video.tags.contains(query)) & (models.Video.privacy == 'public')
    
    if upload_date:
        filters = filters & (models.Video.timestamp >= datetime.strptime(upload_date, '%Y-%m-%d'))
    if video_length:
        filters = filters & (models.Video.length <= int(video_length))
    if view_count:
        filters = filters & (models.Video.views >= int(view_count))
    
    videos = models.Video.query.filter(filters).all()
    return render_template('search_results.html', videos=videos, query=query)

@main.route('/admin')
@login_required
def admin():
    if not current_user.is_admin:
        flash('You do not have permission to access this page.', 'danger')
        return redirect(url_for('main.home'))
    videos = models.Video.query.all()
    return render_template('admin.html', videos=videos)

@main.route('/notifications')
@login_required
def notifications():
    notifications = models.Notification.query.filter_by(user_id=current_user.id).order_by(models.Notification.timestamp.desc()).all()
    return render_template('notifications.html', notifications=notifications)

@main.route('/categories')
def categories():
    categories = models.Category.query.all()
    return render_template('categories.html', categories=categories)

@main.route('/category/<int:category_id>')
def category_videos(category_id):
    category = models.Category.query.get_or_404(category_id)
    videos = models.Video.query.filter_by(category_id=category.id).all()
    return render_template('category_videos.html', category=category, videos=videos)

@main.route('/playlists', methods=['GET', 'POST'])
@login_required
def playlists():
    form = forms.PlaylistForm()
    if form.validate_on_submit():
        playlist = models.Playlist(
            name=form.name.data,
            description=form.description.data,
            user=current_user,
            privacy=form.privacy.data
        )
        db.session.add(playlist)
        db.session.commit()
        flash('Playlist created successfully!', 'success')
        return redirect(url_for('main.playlists'))
    playlists = models.Playlist.query.filter_by(user_id=current_user.id).all()
    return render_template('playlists.html', form=form, playlists=playlists)

@main.route('/playlist/<int:playlist_id>')
def playlist_detail(playlist_id):
    playlist = models.Playlist.query.get_or_404(playlist_id)
    videos = [pv.video for pv in playlist.videos]
    return render_template('playlist_detail.html', playlist=playlist, videos=videos)

@main.route('/add_to_playlist/<int:video_id>', methods=['POST'])
@login_required
def add_to_playlist(video_id):
    form = forms.AddToPlaylistForm()
    if form.validate_on_submit():
        playlist_video = models.PlaylistVideo(
            playlist_id=form.playlist.data,
            video_id=video_id
        )
        db.session.add(playlist_video)
        db.session.commit()
        flash('Video added to playlist!', 'success')
    return redirect(url_for('main.video_detail', video_id=video_id))

@main.route('/watch_later/<int:video_id>', methods=['POST'])
@login_required
def watch_later(video_id):
    video = models.Video.query.get_or_404(video_id)
    playlist = models.Playlist.query.filter_by(user_id=current_user.id, name='Watch Later').first()
    if not playlist:
        playlist = models.Playlist(name='Watch Later', user=current_user, privacy='private')
        db.session.add(playlist)
        db.session.commit()
    playlist_video = models.PlaylistVideo(playlist_id=playlist.id, video_id=video.id)
    db.session.add(playlist_video)
    db.session.commit()
    flash('Video added to Watch Later!', 'success')
    return redirect(url_for('main.video_detail', video_id=video_id))

@main.route('/save_offline/<int:video_id>', methods=['POST'])
@login_required
def save_offline(video_id):
    video = models.Video.query.get_or_404(video_id)
    # Implement logic to save video for offline viewing
    flash('Video saved for offline viewing!', 'success')
    return redirect(url_for('main.video_detail', video_id=video_id))

@main.route('/trending')
def trending():
    trending_videos = models.Video.query.filter(
        models.Video.privacy == 'public'
    ).order_by(
        (models.Video.views + models.Video.likes_count * 2 - models.Video.dislikes_count).desc()
    ).limit(10).all()
    return render_template('trending.html', trending_videos=trending_videos)
