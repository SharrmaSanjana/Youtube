from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from flask_wtf.csrf import CSRFProtect
from app import db, models

csrf = CSRFProtect()

history = Blueprint('history', __name__)

@history.route('/history')
@login_required
def history_page():
    history = models.History.query.filter_by(user_id=current_user.id).order_by(models.History.timestamp.desc()).all()
    return render_template('history.html', history=history)

@history.route('/clear_history', methods=['POST'])
@login_required
@csrf.exempt
def clear_history():
    models.History.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash('Your history has been cleared.', 'success')
    return redirect(url_for('history.history_page'))
