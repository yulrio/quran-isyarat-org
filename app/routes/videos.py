import os
import re
import cv2
import uuid
import shutil


from app import db
from app.models import Video, Frame, Title
from sqlalchemy import func
from app.decorators import admin_required
from datetime import datetime
from werkzeug.utils import secure_filename
from flask_login import current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for, send_from_directory, current_app

VIDEO_FOLDER = 'app/datasets/videos/'
FRAME_FOLDER = 'app/datasets/frames/'
ALLOWED_EXTENSIONS = {'mp4'}

# create Blueprint
videos = Blueprint('videos', __name__)

def allowed_file(filename):
  return '.' in filename and \
          filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_name(filename):
  return os.path.splitext(filename)[0]

# writes the frames into an existing, empty folder and returns the image names
def extract_frames(video_path, frame_path, filename):
  cap = cv2.VideoCapture(video_path)
  try:
    if not cap.isOpened():
      raise ValueError('video cannot be opened')
    names = []
    for frame in range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT))):
      ret, image = cap.read()
      if not ret:
        break
      # generate filename
      name = get_file_name(filename) + '-' + '{0:0>3}'.format(frame) + '.jpg'
      if not cv2.imwrite(os.path.join(frame_path, name), image):
        raise OSError(f'cannot write {name}')
      names.append(name)
    if not names:
      raise ValueError('no frames in video')
    return names
  finally:
    cap.release()

# Custom static data
@videos.route('/videos_datasets/<path:filename>')
def videos_datasets(filename):
  return send_from_directory('datasets/videos/', filename)

# list filters, carried through edit/delete/frame pages under their own names
# (the video edit form already posts "signer" and "title_id")
def list_filters():
  return {key: request.args[key] for key in ('f_signer', 'f_title') if key in request.args}

def list_url():
  names = {'f_signer': 'signer', 'f_title': 'title_id'}
  return url_for('videos.videos_list', **{names[key]: value for key, value in list_filters().items()})

# returns (title_id or None, is_valid)
def form_title_id():
  value = request.form.get('title_id', '')
  if value == '':
    return None, True
  if value.isdecimal() and Title.query.get(int(value)):
    return int(value), True
  return None, False

# list what already exists for this file name, so nothing gets overwritten
def find_duplicates(filename):
  found = []
  if Video.query.filter_by(video_name=filename).first():
    found.append('database record')
  if os.path.lexists(os.path.join(VIDEO_FOLDER, filename)):
    found.append('video file')
  if os.path.lexists(os.path.join(FRAME_FOLDER, get_file_name(filename))):
    found.append('frame folder')
  return found

@videos.route('/video-add', methods=['GET', 'POST'])
@admin_required
def video_add():
  if request.method == 'POST':
    if 'file' not in request.files:
      # send flash message
      flash('No file part', category='error')
      return redirect(request.url)
    
    # get file  
    file = request.files['file'] 
    if file.filename == '':
      # send flash message
      flash('No selected file', category='error')
      return redirect(request.url)

    # check the name after secure_filename: non-latin names can lose it
    filename = secure_filename(file.filename)
    if not allowed_file(filename):
      # send flash message
      flash('Not allowed file', category='error')
      return redirect(request.url)

    title_id, title_ok = form_title_id()
    if not title_ok:
      flash('Invalid title', category='error')
      return redirect(request.url)

    duplicates = find_duplicates(filename)
    if duplicates:
      flash(f'Video {filename} already exists ({", ".join(duplicates)}). Nothing was uploaded.', category='error')
      return redirect(request.url)

    signer = request.form.get('signer')
    video_path = os.path.join(VIDEO_FOLDER, filename)
    frame_path = os.path.join(FRAME_FOLDER, get_file_name(filename))
    # only what this request created may be removed again
    created_file = created_folder = saved = False
    try:
      # "x" mode never overwrites an existing file
      with open(video_path, 'xb') as target:
        created_file = True
        file.save(target)
      os.mkdir(frame_path)
      created_folder = True
      names = extract_frames(video_path, frame_path, filename)
      # video and frames are committed together
      new_video = Video(video_name=filename, signer=signer, title_id=title_id)
      db.session.add(new_video)
      db.session.flush()
      db.session.add_all([Frame(folder=get_file_name(filename), image_name=name, video_id=new_video.id)
                          for name in names])
      db.session.commit()
      saved = True
    except Exception:
      current_app.logger.exception('upload of %s failed', filename)
      flash(f'Video {filename} could not be processed. Nothing was saved.', category='error')
      return redirect(request.url)
    finally:
      # also runs when gunicorn aborts the request on timeout
      if not saved:
        if created_folder:
          shutil.rmtree(frame_path, ignore_errors=True)
        if created_file and os.path.isfile(video_path):
          os.remove(video_path)
        db.session.rollback()
    # send flash message
    flash('Video added!', category='success')
    return redirect(url_for('videos.videos_list'))
  else:
    titles = Title.query.order_by(Title.text.asc()).all()
    return render_template('videos/add.html', user=current_user, titles=titles)

@videos.route('/video-del/<int:videoId>', methods=['GET','POST'])
@admin_required
def video_del(videoId):
  video = Video.query.get_or_404(videoId)
  if request.method == 'GET':
    return render_template('videos/del.html', video=video, user=current_user,
                           filters=list_filters(), back_url=list_url())
  # delete files
  file_path = os.path.join(VIDEO_FOLDER, video.video_name)
  if os.path.isfile(file_path):
    # delete video
    os.remove(file_path)
    # delete frame folder
    frame_folder = os.path.join(FRAME_FOLDER, get_file_name(video.video_name))
    if os.path.exists(frame_folder):
      # delete folder frame
      shutil.rmtree(frame_folder)
  # delete data from database
  frames = Frame.__table__.delete().where(Frame.video_id==video.id)
  db.session.execute(frames)
  db.session.delete(video)
  db.session.commit()
  # send flash message
  flash('Video deleted!', category='success')
  return redirect(list_url())

@videos.route('/video-edit/<int:videoId>', methods=['GET','POST'])
@admin_required
def video_edit(videoId):
  video = Video.query.get_or_404(videoId)
  if request.method == 'GET':
    titles = Title.query.order_by(Title.text.asc()).all()
    return render_template('videos/edit.html', video=video, user=current_user, titles=titles,
                           filters=list_filters(), back_url=list_url())
  # edit data in database
  signer = request.form.get('signer')
  title_id, title_ok = form_title_id()
  if not title_ok:
    flash('Invalid title', category='error')
    return redirect(request.url)
  video.signer = signer
  video.title_id = title_id
  # commit db
  db.session.commit()
  # send flash message
  flash('Video edited!', category='success')
  return redirect(list_url())

# "take 2" sorts before "take 10"
def natural_key(name):
  return [int(part) if part.isdigit() else part for part in re.split(r'(\d+)', name)]

# one section per verse, each with its recordings, without a query per video
def group_by_verse(videos):
  counts = {}
  if videos:
    rows = (db.session.query(Frame.video_id, func.count(Frame.id), func.count(Frame.label_id))
            .filter(Frame.video_id.in_([video.id for video in videos]))
            .group_by(Frame.video_id))
    counts = {video_id: (total, labelled) for video_id, total, labelled in rows}
  groups = {}
  for video in sorted(videos, key=lambda video: natural_key(video.video_name)):
    stem = get_file_name(video.video_name)
    image = stem + '-000.jpg'
    total, labelled = counts.get(video.id, (0, 0))
    groups.setdefault(video.title_id, {'title': video.title, 'takes': []})['takes'].append({
      'video': video,
      'image': image if os.path.isfile(os.path.join(FRAME_FOLDER, stem, image)) else None,
      'playable': os.path.isfile(os.path.join(VIDEO_FOLDER, video.video_name)),
      'total': total,
      'labelled': labelled,
      'percent': labelled * 100 // total if total else 0,
    })
  return list(groups.values())

@videos.route('/video-list', methods=['GET'])
def videos_list():
  # no "signer" parameter means signer-1, an empty one means all
  signer = request.args.get('signer', 'signer-1')
  title_id = request.args.get('title_id', type=int)
  titles = Title.query.order_by(Title.text.asc()).all()
  videos = Video.query.order_by(Video.video_name.asc())
  if signer:
    videos = videos.filter(Video.signer==signer)
  if title_id:
    videos = videos.filter(Video.title_id==title_id)
  filters = {'f_signer': signer, 'f_title': title_id or ''}
  found = videos.all()
  signers = [row[0] for row in db.session.query(Video.signer).distinct().order_by(Video.signer) if row[0]]
  return render_template('videos/list.html', groups=group_by_verse(found), total=len(found), signers=signers,
                         user=current_user, titles=titles,
                         title_id=title_id, signer=signer, filters=filters)
