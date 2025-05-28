from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, current_user, logout_user, login_required
from app import db, models, forms
from datetime import datetime

user_routes = Blueprint('user_routes', __name__)

@user_routes.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = forms.RegistrationForm()
    if form.validate_on_submit():
        user = models.User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Your account has been created! You are now able to login.', 'success')
        return redirect(url_for('user_routes.login'))
    return render_template('register.html', title='Register', form=form)

@user_routes.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    form = forms.LoginForm()
    if form.validate_on_submit():
        user = models.User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('main.home'))
        else:
            flash('Login Unsuccessful. Please check email and password.', 'danger')
    return render_template('login.html', title='Login', form=form)

@user_routes.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.home'))

@user_routes.route('/profile')
@login_required
def profile():
    videos = models.Video.query.filter_by(user_id=current_user.id).all()
    subscriptions = models.Subscription.query.filter_by(subscriber_id=current_user.id).all()
    playlists = models.Playlist.query.filter_by(user_id=current_user.id).all()
    return render_template('profile.html', videos=videos, subscriptions=subscriptions, playlists=playlists)

@user_routes.route('/subscribe/<int:user_id>', methods=['POST'])
@login_required
def subscribe(user_id):
    user = models.User.query.get_or_404(user_id)
    if user == current_user:
        flash('You cannot subscribe to yourself.', 'danger')
        return redirect(url_for('user_routes.profile'))
    subscription = models.Subscription(subscriber_id=current_user.id, subscribed_id=user.id)
    db.session.add(subscription)
    db.session.commit()
    flash(f'You have subscribed to {user.username}.', 'success')
    return redirect(url_for('user_routes.profile'))

@user_routes.route('/unsubscribe/<int:user_id>', methods=['POST'])
@login_required
def unsubscribe(user_id):
    user = models.User.query.get_or_404(user_id)
    subscription = models.Subscription.query.filter_by(subscriber_id=current_user.id, subscribed_id=user.id).first()
    if subscription:
        db.session.delete(subscription)
        db.session.commit()
        flash(f'You have unsubscribed from {user.username}.', 'success')
    return redirect(url_for('user_routes.profile'))

@user_routes.route('/toggle_theme')
@login_required
def toggle_theme():
    current_theme = session.get('theme', 'light')
    new_theme = 'dark' if current_theme == 'light' else 'light'
    session['theme'] = new_theme
    return redirect(request.referrer)
