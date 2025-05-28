from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.forms import SettingsForm
import os

settings = Blueprint('settings', __name__)

@settings.route('/settings', methods=['GET', 'POST'])
@login_required
def settings_page():
    form = SettingsForm(obj=current_user)
    if form.validate_on_submit():
        current_user.first_name = form.first_name.data
        current_user.last_name = form.last_name.data
        current_user.email = form.email.data
        if form.password.data:
            current_user.set_password(form.password.data)
        if form.profile_picture.data:
            picture_file = secure_filename(form.profile_picture.data.filename)
            form.profile_picture.data.save(os.path.join(current_app.config['UPLOAD_FOLDER'], picture_file))
            current_user.profile_picture = picture_file
        db.session.commit()
        flash('Your settings have been updated.', 'success')
        return redirect(url_for('settings.settings_page'))
    return render_template('settings.html', form=form)
