from app import db
from app.models import Title, Video
from app.decorators import admin_required
from datetime import datetime
from flask_login import login_required, current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for

# create Blueprint
titles = Blueprint('titles', __name__)

def title_form():
  gloss = request.form.get('gloss', '').strip()
  word = request.form.get('word', '').strip()
  text = request.form.get('text', '').strip()
  error = None
  if len(gloss) < 1:
    error = 'Gloss is too short'
  elif len(word) < 1:
    error = 'Word is too short'
  elif len(text) < 1:
    error = 'Text is too short'
  return gloss, word, text, error

@titles.route('/title-add', methods=['GET', 'POST'])
@admin_required
def title_add():
  if request.method == 'POST':
    gloss, word, text, error = title_form()
    if error:
      flash(error, category='error')
      return render_template('titles/add.html', user=current_user)
    new_title = Title()
    new_title.gloss=gloss
    new_title.word=word
    new_title.text=text
    db.session.add(new_title)
    db.session.commit()
    flash('title added!', category='success')
    return redirect(url_for('titles.titles_list'))
  return render_template('titles/add.html', user=current_user)

@titles.route('/title-list', methods=['GET'])
@login_required
def titles_list():
  user = current_user
  titles = Title.query.order_by(Title.text.asc()).all()
  return render_template('titles/list.html', titles=titles ,user=user)

@titles.route('/title-edit/<int:titleId>', methods=['GET','POST'])
@admin_required
def title_edit(titleId):
  data = Title.query.get_or_404(titleId)
  if request.method == 'POST':
    gloss, word, text, error = title_form()
    if error:
      flash(error, category='error')
    else:
      data.gloss =  gloss
      data.word =  word
      data.text =  text
      db.session.commit()
      flash('Title updated!.', category='success')
      return redirect(url_for('titles.titles_list'))
  return render_template('titles/edit.html', data=data, user=current_user)

@titles.route('/title-del/<int:titleId>', methods=['GET','POST'])
@admin_required
def title_del(titleId):
  title = Title.query.get_or_404(titleId)
  # a title used by any video must not be deleted
  used = Video.query.filter_by(title_id=title.id).count()
  if request.method == 'GET':
    return render_template('titles/del.html', data=title, used=used, user=current_user)
  if used:
    flash(f'Title cannot be deleted: it is used by {used} video(s).', category='error')
  else:
    db.session.delete(title)
    db.session.commit()
    flash('Title deleted!', category='success')
  return redirect(url_for('titles.titles_list'))
