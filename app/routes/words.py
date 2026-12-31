from app import db,timezone
from app.models import Word, Frame
from app.decorators import admin_required
from datetime import datetime, timedelta
from flask_login import login_required, current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for

# create Blueprint
words = Blueprint('words', __name__)

@words.route('/word-add', methods=['GET', 'POST'])
@admin_required
def word_add():
  if request.method == 'POST':
    word = request.form.get('word', '').strip()
    if len(word) < 1:
      flash('word is too short', category='error')
      return render_template('words/add.html', user=current_user)
    new_word = Word()
    new_word.word=word
    new_word.created_at=datetime.now().replace(microsecond=0)
    new_word.updated_at=datetime.now().replace(microsecond=0)
    db.session.add(new_word)
    db.session.commit()
    flash('word added!', category='success')
    return redirect(url_for('words.words_list'))
  return render_template('words/add.html', user=current_user)

@words.route('/word-list', methods=['GET'])
@login_required
def words_list():
  user = current_user
  words = Word.query.order_by(Word.word.asc()).all()
  return render_template('words/list.html', words=words ,user=user)

@words.route('/word-edit/<int:wordId>', methods=['GET','POST'])
@admin_required
def word_edit(wordId):
  data = Word.query.get_or_404(wordId)
  if request.method == 'POST':
    word = request.form.get('word', '').strip()
    if len(word) < 1:
      flash('word is too short', category='error')
    else:
      data.word =  word
      data.updated_at =  datetime.now().replace(microsecond=0)
      db.session.commit()
      flash('Word updated!.', category='success')
      return redirect(url_for('words.words_list'))
  return render_template('words/edit.html', data=data, user=current_user)

@words.route('/word-del/<int:wordId>', methods=['GET','POST'])
@admin_required
def word_del(wordId):
  word = Word.query.get_or_404(wordId)
  # the foreign key is ON DELETE CASCADE, so a word in use must not be deleted
  used = Frame.query.filter_by(word_id=word.id).count()
  if request.method == 'GET':
    return render_template('words/del.html', data=word, used=used, user=current_user)
  if used:
    flash(f'Word cannot be deleted: it is used by {used} frame(s).', category='error')
  else:
    db.session.delete(word)
    db.session.commit()
    flash('Word deleted!', category='success')
  return redirect(url_for('words.words_list'))
