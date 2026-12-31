import os

from app import db
from app.models import Frame, Title, Video
from flask_login import current_user
from flask import Blueprint, render_template
from sqlalchemy import func

# create Blueprint
contents = Blueprint('contents', __name__)

STRIP_LENGTH = 8
EXAMPLE_VIDEOS = ['1_alfatihah_1_1_1.mp4', '1_alfatihah_2_2_1.mp4', '1_alfatihah_3_3_1.mp4']

# evenly spaced frames of the first video whose images are on this machine
def frame_strip():
  for video in Video.query.order_by(Video.id):
    folder = os.path.splitext(video.video_name)[0]
    path = os.path.join('app/datasets/frames', folder)
    if not os.path.isdir(path):
      continue
    images = sorted(name for name in os.listdir(path) if name.endswith('.jpg'))
    if len(images) < STRIP_LENGTH:
      continue
    step = (len(images) - 1) / (STRIP_LENGTH - 1)
    picks = [round(i * step) for i in range(STRIP_LENGTH)]
    return {'video': video, 'folder': folder, 'total': len(images),
            'frames': [(index + 1, images[index]) for index in picks]}
  return None

# only videos that exist on disk, so the page never shows an empty player
def example_videos():
  result = []
  for name in EXAMPLE_VIDEOS:
    video = Video.query.filter_by(video_name=name).first()
    if video and os.path.isfile(os.path.join('app/datasets/videos', name)):
      result.append(video)
  return result

def landing():
  videos, signers = db.session.query(func.count(Video.id), func.count(func.distinct(Video.signer))).one()
  frames = db.session.query(func.count(Frame.id)).scalar()
  first_title = Title.query.order_by(Title.id).first()
  return render_template('home.html', user=current_user,
                         stats={'videos': videos, 'frames': frames, 'signers': signers},
                         first_title=first_title, strip=frame_strip(), examples=example_videos())

@contents.route('/', methods=['GET'])
def index():
  return landing()

@contents.route('/home', methods=['GET'])
def home():
  return landing()
