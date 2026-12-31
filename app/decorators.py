from functools import wraps
from flask import current_app, flash, redirect, url_for
from flask_login import current_user

# login + role admin, checked before the view does any data lookup
def admin_required(view):
  @wraps(view)
  def wrapped(*args, **kwargs):
    if not current_user.is_authenticated:
      return current_app.login_manager.unauthorized()
    if current_user.role != 'admin':
      flash('Admin access only.', category='error')
      return redirect(url_for('contents.home'))
    return view(*args, **kwargs)
  return wrapped
