from app.models import User
from werkzeug.security import check_password_hash
from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_user, login_required, logout_user, current_user

# create Blueprint
auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    email = request.form.get('email')
    password = request.form.get('password')
    user = User.query.filter_by(email=email).first()
    
    if user:
      if check_password_hash(user.password, password):
        flash('Login in successfully!', category='success')
        login_user(user, remember=True)
        return redirect(url_for('contents.home'))
      else:
        flash('Incorrect password!', category='error')
    else:
        flash('Email does not exist', category='error')
  return render_template("login.html", user=current_user)

@auth.route('/logout')
@login_required
def logout():
  logout_user()
  return redirect(url_for('auth.login'))

# public signup is closed: accounts are created by an admin via /user-add
@auth.route('/signup', methods=['GET', 'POST'])
def signup():
  flash('Sign up is closed. Please ask an admin for an account.', category='error')
  return redirect(url_for('auth.login'))
