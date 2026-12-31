from app import db,timezone
from app.models import Label, Frame
from app.decorators import admin_required
from datetime import datetime, timedelta
from flask_login import login_required, current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for

# create Blueprint
labels = Blueprint('labels', __name__)

@labels.route('/label-add', methods=['GET', 'POST'])
@admin_required
def label_add():
  if request.method == 'POST':
    label = request.form.get('label', '').strip()
    if len(label) < 1:
      flash('label is too short', category='error')
      return render_template('labels/add.html', user=current_user)
    new_label = Label()
    new_label.label=label
    new_label.created_at=datetime.now().replace(microsecond=0)
    new_label.updated_at=datetime.now().replace(microsecond=0)
    db.session.add(new_label)
    db.session.commit()
    flash('label added!', category='success')
    return redirect(url_for('labels.labels_list'))
  return render_template('labels/add.html', user=current_user)

@labels.route('/label-list', methods=['GET'])
@login_required
def labels_list():
  user = current_user
  labels = Label.query.order_by(Label.label.asc()).all()
  return render_template('labels/list.html', labels=labels ,user=user)

@labels.route('/label-edit/<int:labelId>', methods=['GET','POST'])
@admin_required
def label_edit(labelId):
  data = Label.query.get_or_404(labelId)
  if request.method == 'POST':
    label = request.form.get('label', '').strip()
    if len(label) < 1:
      flash('label is too short', category='error')
    else:
      data.label =  label
      data.updated_at =  datetime.now().replace(microsecond=0)
      db.session.commit()
      flash('Label updated!.', category='success')
      return redirect(url_for('labels.labels_list'))
  return render_template('labels/edit.html', data=data, user=current_user)

@labels.route('/label-del/<int:labelId>', methods=['GET','POST'])
@admin_required
def label_del(labelId):
  label = Label.query.get_or_404(labelId)
  # the foreign key is ON DELETE CASCADE, so a label in use must not be deleted
  used = Frame.query.filter_by(label_id=label.id).count()
  if request.method == 'GET':
    return render_template('labels/del.html', data=label, used=used, user=current_user)
  if used:
    flash(f'Label cannot be deleted: it is used by {used} frame(s).', category='error')
  else:
    db.session.delete(label)
    db.session.commit()
    flash('Label deleted!', category='success')
  return redirect(url_for('labels.labels_list'))
