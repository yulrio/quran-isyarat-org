import os
import cv2
import uuid
import shutil


from app import db
from app.models import Video, Frame, Title
from app.decorators import admin_required
from datetime import datetime
from werkzeug.utils import secure_filename
from flask_login import current_user
from flask import Blueprint,render_template, request, flash, jsonify, redirect, url_for, send_from_directory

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

def save_to_frame(filename, video_id):
  cap = cv2.VideoCapture(os.path.join(VIDEO_FOLDER, filename))
  n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
  path = os.path.join(FRAME_FOLDER, get_file_name(filename))
  # create frame folder
  os.mkdir(path)  
  for frame in range(n_frames):
    ret, image = cap.read()
    if ret == False:
        break
    # generate filename
    name = os.path.splitext(filename)[0] + '-' + '{0:0>3}'.format(frame) + '.jpg'
    image_name = os.path.join(path,name)
    cv2.imwrite(image_name,image)
    # add data to database
    new_frame = Frame(folder=get_file_name(filename), image_name=name, video_id=video_id)
    db.session.add(new_frame)
    db.session.commit()
  cap.release()

# Custom static data
@videos.route('/videos_datasets/<path:filename>')
def videos_datasets(filename):
  return send_from_directory('datasets/videos/', filename)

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

    # save file, "x" mode never overwrites an existing one
    try:
      with open(os.path.join(VIDEO_FOLDER, filename), 'xb') as target:
        file.save(target)
    except FileExistsError:
      flash(f'Video {filename} already exists (video file). Nothing was uploaded.', category='error')
      return redirect(request.url)
    # input data to database
    signer = request.form.get('signer')
    new_video = Video(video_name=filename, signer=signer, title_id=title_id)
    db.session.add(new_video)
    db.session.commit()
    # save frame to folder 
    save_to_frame(filename,new_video.id)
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
    return render_template('videos/del.html', video=video, user=current_user)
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
  return redirect(url_for('videos.videos_list'))

@videos.route('/video-edit/<int:videoId>', methods=['GET','POST'])
@admin_required
def video_edit(videoId):
  video = Video.query.get_or_404(videoId)
  if request.method == 'GET':
    titles = Title.query.order_by(Title.text.asc()).all()
    return render_template('videos/edit.html', video=video, user=current_user, titles=titles)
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
  return redirect(url_for('videos.videos_list'))

@videos.route('/video-list', methods=['GET','POST'])
def videos_list():
  signer = request.form.get('signer')
  title_id = request.form.get('title_id', type=int)
  titles = Title.query.order_by(Title.text.asc()).all()
  videos = Video.query.order_by(Video.video_name.asc())
  
  if request.method == 'GET':
    signer = 'signer-1'
  if(signer):
    videos = videos.filter(Video.signer==signer)
  if(title_id):
    videos = videos.filter(Video.title_id==title_id)
  
  videos.all()  
  return render_template('videos/list.html', videos=videos ,user=current_user, titles=titles, title_id=title_id, signer=signer)