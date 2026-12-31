from app import db
from app.models import Log
from datetime import datetime
from flask_login import login_required, current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for, abort

# create Blueprint
logs = Blueprint('logs', __name__)

@logs.route('/log-add', methods=['GET', 'POST'])
@login_required
def log_add():
  log_type = request.form.get('log_type')
  data = request.form.get('data', '')
  if request.method == 'POST':
    if len(data) < 1:
      # send flash message
      flash('Log is too short', category='error')
      return render_template('logs/add.html', user=current_user)
    else:
      # add a new data
      new_log = Log()
      new_log.log_type=log_type
      new_log.data=data
      new_log.user_id = current_user.id
      new_log.created_at = datetime.now().replace(microsecond=0)
      new_log.updated_at = datetime.now().replace(microsecond=0)
      db.session.add(new_log)
      db.session.commit()
      # send flash message
      flash('Log added!', category='success')
    return redirect(url_for('logs.logs_list'))
  else:
    return render_template('logs/add.html', user=current_user)
  
@logs.route('/log-list', methods=['GET'])
@login_required
def logs_list():
  user = current_user
  logs = Log.query.filter_by(user_id=user.id).order_by(Log.updated_at.desc()).all()
  return render_template('logs/list.html', logs=logs ,user=user)

# only the owner of a log (or an admin) may view, edit or delete it
def get_own_log(logId):
  log = Log.query.get_or_404(logId)
  if log.user_id != current_user.id and current_user.role != 'admin':
    abort(403)
  return log

@logs.route('/log-edit/<int:logId>', methods=['GET','POST'])
@login_required
def log_edit(logId):
  log = get_own_log(logId)
  if request.method == 'POST':
    # edit data in database
    data = request.form.get('data', '')
    if len(data) < 1:
      flash('Log is too short', category='error')
    else:
      log.log_type = request.form.get('log_type')
      log.data = data
      log.updated_at = datetime.now().replace(microsecond=0)
      db.session.commit()
      # send flash message
      flash('Log updated!.', category='success')
      return redirect(url_for('logs.logs_list'))
  return render_template('logs/edit.html', data=log, user=current_user)

@logs.route('/log-del/<int:logId>', methods=['GET','POST'])
@login_required
def log_del(logId):
  log = get_own_log(logId)
  if request.method == 'GET':
    return render_template('logs/del.html', log=log, user=current_user)
  # delete data from database
  db.session.delete(log)
  db.session.commit()
  # send flash message
  flash('Log deleted!', category='success')
  return redirect(url_for('logs.logs_list'))


# @logs.route('/delete-log', methods=['POST'])
# def delete_log():
#   log = json.loads(request.data)
#   print (log)
#   logId = log['logId']
#   log = log.query.get(logId)
#   if log:
#     if log.user_id == current_user.id:
#       db.session.delete(log)
#       db.session.commit()
#   return jsonify({})


