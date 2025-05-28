from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db, models

subscriptions = Blueprint('subscriptions', __name__)

@subscriptions.route('/subscriptions')
@login_required
def subscriptions_page():
    subscriptions = models.Subscription.query.filter_by(subscriber_id=current_user.id).all()
    return render_template('subscriptions.html', subscriptions=subscriptions)

@subscriptions.route('/unsubscribe/<int:user_id>', methods=['POST'])
@login_required
def unsubscribe(user_id):
    user = models.User.query.get_or_404(user_id)
    subscription = models.Subscription.query.filter_by(subscriber_id=current_user.id, subscribed_id=user.id).first()
    if subscription:
        db.session.delete(subscription)
        db.session.commit()
        flash(f'You have unsubscribed from {user.username}.', 'success')
    return redirect(url_for('subscriptions.subscriptions_page'))
