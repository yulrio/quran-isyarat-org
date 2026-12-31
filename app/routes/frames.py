import os

from app import db
from app.models import Frame, Label, Word, Video
from app.decorators import admin_required
from app.routes.videos import list_filters, list_url
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
from flask_login import current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for,send_from_directory

# create Blueprint
frames = Blueprint('frames', __name__)

FRAME_FOLDER = 'app/datasets/frames/'

# Custom static data
@frames.route('/frames_datasets/<foldername>/<path:filename>')
def frames_datasets(foldername, filename):
  # the folder is part of the checked path, so ".." cannot leave datasets/frames
  return send_from_directory('datasets/frames', foldername+'/'+filename, max_age=3600)

# empty select value means NULL, anything else must be an existing ID
def to_id(value, valid_ids):
  if value == '':
    return None
  number = int(value)
  if number not in valid_ids:
    raise ValueError(value)
  return number

@frames.route('/frame-edit/<int:video_id>', methods=['GET','POST'])
@admin_required
def frame_edit(video_id):
  video = Video.query.get_or_404(video_id)
  if request.method == 'GET':
    # get label data
    labels = Label.query.order_by(Label.label.asc()).all()
    words = Word.query.order_by(Word.word.asc()).all()      
    #get frame data
    frames = Frame.query.filter(Frame.video_id==video.id).order_by(Frame.id).all()
    return render_template('frames/edit.html', video=video, frames=frames ,labels=labels, words=words, user=current_user,
                           label_names={label.id: label.label for label in labels},
                           word_names={word.id: word.word for word in words},
                           filters=list_filters(), back_url=list_url())

  labels_id = request.form.getlist('label_id')
  words_id = request.form.getlist('word_id')
  ids = request.form.getlist('id')
  try:
    if not (len(ids) == len(labels_id) == len(words_id)):
      raise ValueError('incomplete form')
    video_frames = {frame.id: frame for frame in Frame.query.filter(Frame.video_id==video.id)}
    valid_labels = {label.id for label in Label.query.all()}
    valid_words = {word.id for word in Word.query.all()}
    # validate everything before changing anything
    changes = [(video_frames[int(frame_id)], to_id(label_id, valid_labels), to_id(word_id, valid_words))
               for frame_id, label_id, word_id in zip(ids, labels_id, words_id)]
    now = datetime.now().replace(microsecond=0)
    for frame, label_id, word_id in changes:
      if (frame.label_id, frame.word_id) != (label_id, word_id):
        frame.label_id = label_id
        frame.word_id = word_id
        frame.updated_at = now
    db.session.commit()
  except (ValueError, KeyError):
    db.session.rollback()
    flash('Frames not saved: invalid data. Reload the page and try again.', category='error')
    return redirect(url_for('frames.frame_edit', video_id=video.id, **list_filters()))
  except SQLAlchemyError:
    db.session.rollback()
    flash('Frames not saved: database error.', category='error')
    return redirect(url_for('frames.frame_edit', video_id=video.id, **list_filters()))
  flash('Frames saved!', category='success')
  return redirect(list_url())
