from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from moviepy import VideoFileClip
import os
import logging
from app import db
from app.models import Video, Category
from app.forms import VideoUploadForm, VideoUpdateForm
from werkzeug.exceptions import RequestEntityTooLarge

video_upload = Blueprint('video_upload', __name__)

def get_video_duration(file_path):
    try:
        with VideoFileClip(file_path) as video:
            return video.duration
    except Exception as e:
        logging.error(f"Error getting video duration: {str(e)}")
        flash('Error processing video. Please try again.', 'danger')
        return None

@video_upload.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    try:
        form = VideoUploadForm()
        # Initialize default categories if needed
        categories = Category.query.all()
        if len(categories) < 17:
            default_categories = [
                'Music', 'Gaming', 'Education', 'Comedy', 'Entertainment', 'News', 
                'Sports', 'Film & Animation', 'Technology', 'How-to & Style', 
                'Science & Technology', 'Food', 'Travel & Events', 'Health & Fitness', 
                'Autos & Vehicles', 'Pets & Animals', 'Nonprofits'
            ]
            for category_name in default_categories:
                if not Category.query.filter_by(name=category_name).first():
                    new_category = Category(name=category_name)
                    db.session.add(new_category)
            db.session.commit()
            
        if form.validate_on_submit():
            file = form.video.data
            thumbnail = form.thumbnail.data
            if file:
                try:
                    filename = secure_filename(file.filename)
                    thumbnail_name = secure_filename(thumbnail.filename) if thumbnail else None
                    
                    # Ensure upload directory exists
                    upload_dir = current_app.config['UPLOAD_FOLDER']
                    if not os.path.exists(upload_dir):
                        os.makedirs(upload_dir)
                    
                    # Save video temporarily to get duration
                    temp_path = os.path.join(upload_dir, filename)
                    file.save(temp_path)
                    
                    # Get video duration
                    duration = get_video_duration(temp_path)
                    if duration is None:
                        if os.path.exists(temp_path):
                            os.remove(temp_path)
                        return redirect(url_for('video_upload.upload'))
                    
                    is_short = 1 < duration <= 59.9

                    video = Video(
                        title=form.title.data,
                        description=form.description.data,
                        filename=filename,
                        thumbnail_name=thumbnail_name,
                        user=current_user,
                        category_id=form.category.data,
                        tags=form.tags.data,
                        privacy=form.privacy.data,
                        length=duration,
                        is_short=is_short
                    )
                    db.session.add(video)
                    db.session.commit()

                    # Save thumbnail if provided
                    if thumbnail:
                        thumbnail.save(os.path.join(current_app.config['UPLOAD_FOLDER'], thumbnail_name))
                    
                    flash(f'''Video uploaded successfully!
                        Title: {video.title}
                        Duration: {duration:.2f} seconds
                        Type: {"Short" if is_short else "Normal Video"}
                        Category: {Category.query.get(video.category_id).name}
                        Privacy: {video.privacy.title()}
                    ''', 'success')
                    return redirect(url_for('video_routes.video_detail', video_id=video.id))
                    
                except RequestEntityTooLarge:
                    flash('''Upload failed: File size too large
                        Maximum allowed size: 10GB
                        Please compress your video or split it into parts.
                    ''', 'danger')
                    return redirect(url_for('video_upload.upload'))
                except Exception as e:
                    error_message = str(e)
                    if 'codec' in error_message.lower():
                        message = "Upload failed: Unsupported video format. Please use MP4, AVI, MOV, WMV, or MKV."
                    elif 'permission' in error_message.lower():
                        message = "Upload failed: Server storage error. Please try again later."
                    else:
                        message = f"Upload failed: {error_message}"
                    
                    logging.error(f"Error during video upload: {error_message}")
                    flash(message, 'danger')
                    
                    # Clean up temp file
                    if 'temp_path' in locals() and os.path.exists(temp_path):
                        os.remove(temp_path)
                    return redirect(url_for('video_upload.upload'))
            else:
                flash('Upload failed: No video file selected', 'warning')
                return redirect(url_for('video_upload.upload'))
                
        # Show form validation errors
        if form.errors:
            for field, errors in form.errors.items():
                for error in errors:
                    flash(f'Error in {field}: {error}', 'warning')
                    
        return render_template('upload.html', title='Upload Video', form=form)
        
    except Exception as e:
        logging.error(f"Unexpected error in upload route: {str(e)}")
        flash(f'An unexpected error occurred: {str(e)}. Please try again.', 'danger')
        return redirect(url_for('main.home'))

@video_upload.route('/video/<int:video_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_video(video_id):
    video = Video.query.get_or_404(video_id)
    if video.user != current_user:
        flash('You do not have permission to edit this video.', 'danger')
        return redirect(url_for('video_routes.video_detail', video_id=video_id))

    form = VideoUpdateForm()
    
    if request.method == 'GET':
        form.title.data = video.title
        form.description.data = video.description
        form.category.data = video.category_id
        form.tags.data = video.tags

    if form.validate_on_submit():
        video.title = form.title.data
        video.description = form.description.data
        video.category_id = form.category.data
        video.tags = form.tags.data
        db.session.commit()
        flash('Your video has been updated!', 'success')
        return redirect(url_for('video_routes.video_detail', video_id=video.id))

    return render_template('edit_video.html', title='Edit Video', form=form, video=video)
