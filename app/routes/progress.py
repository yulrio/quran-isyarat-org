import csv
import io
import unicodedata

from app import db
from app.models import Frame, Label, Title, Video, Word
from app.decorators import admin_required
from datetime import datetime
from flask_login import login_required, current_user
from flask import Blueprint, render_template, request, Response, stream_with_context
from sqlalchemy import func

# create Blueprint
progress = Blueprint('progress', __name__)

EXPORT_BATCH = 2000
EXPORT_HEADER = ['video', 'signer', 'title', 'image_file', 'label', 'word']

def stats(total, labelled):
  # rounded down, so anything unfinished never shows 100%
  percent = labelled * 1000 // total / 10 if total else 0.0
  return {'total': total, 'labelled': labelled, 'percent': percent}

# label.label has an accent-insensitive collation, so names are compared here
# instead of with GROUP BY: "ma" and "mā" are different labels
def label_name_groups():
  exact, similar = {}, {}
  for label_id, name in db.session.query(Label.id, Label.label).order_by(Label.id):
    name = unicodedata.normalize('NFC', (name or '').strip())
    plain = ''.join(char for char in unicodedata.normalize('NFKD', name)
                    if not unicodedata.combining(char)).casefold()
    exact.setdefault(name, []).append((label_id, name))
    similar.setdefault(plain, []).append((label_id, name))
  duplicates = [group for group in exact.values() if len(group) > 1]
  lookalikes = [group for group in similar.values()
                if len({name for _, name in group}) > 1]
  return duplicates, lookalikes

@progress.route('/progress', methods=['GET'])
@login_required
def dashboard():
  # one aggregate query; signer and overall totals are summed from it
  rows = (db.session.query(Video.id, Video.video_name, Video.signer,
                           func.count(Frame.id), func.count(Frame.label_id))
          .outerjoin(Frame, Frame.video_id == Video.id)
          .group_by(Video.id, Video.video_name, Video.signer)
          .order_by(Video.video_name)
          .all())
  videos = [dict(stats(total, labelled), id=video_id, name=name, signer=signer or '')
            for video_id, name, signer, total, labelled in rows]
  signers = {}
  for video in videos:
    totals = signers.setdefault(video['signer'], [0, 0])
    totals[0] += video['total']
    totals[1] += video['labelled']
  overall = stats(sum(video['total'] for video in videos), sum(video['labelled'] for video in videos))
  # a video without frames has nothing to label, so it is not "unfinished"
  unfinished = [video for video in videos if video['labelled'] < video['total']]
  show_unfinished = request.args.get('show') == 'unfinished'
  duplicates, lookalikes = label_name_groups()
  return render_template('progress/dashboard.html', user=current_user, overall=overall,
                         signers=[(signer, stats(*totals)) for signer, totals in sorted(signers.items())],
                         videos=unfinished if show_unfinished else videos,
                         video_count=len(videos), unfinished_count=len(unfinished),
                         next_video=unfinished[0] if unfinished else None,
                         show_unfinished=show_unfinished,
                         duplicates=duplicates, lookalikes=lookalikes)

# spreadsheets run a cell that starts with these as a formula
def csv_cell(value):
  value = '' if value is None else str(value)
  return "'" + value if value.startswith(('=', '+', '-', '@', '\t', '\r')) else value

def export_lines():
  buffer = io.StringIO()
  writer = csv.writer(buffer)

  def flush():
    text = buffer.getvalue()
    buffer.seek(0)
    buffer.truncate()
    return text

  # BOM, so Excel reads the file as UTF-8
  buffer.write('\ufeff')
  writer.writerow(EXPORT_HEADER)
  yield flush()
  query = (db.session.query(Frame.id, Video.video_name, Video.signer, Title.text,
                            Frame.image_name, Label.label, Word.word)
           .outerjoin(Video, Video.id == Frame.video_id)
           .outerjoin(Title, Title.id == Video.title_id)
           .outerjoin(Label, Label.id == Frame.label_id)
           .outerjoin(Word, Word.id == Frame.word_id)
           .order_by(Frame.id))
  # read in batches by ID, so the whole table is never held in memory
  last_id = 0
  while True:
    batch = query.filter(Frame.id > last_id).limit(EXPORT_BATCH).all()
    if not batch:
      break
    for row in batch:
      writer.writerow([csv_cell(value) for value in row[1:]])
    last_id = batch[-1][0]
    yield flush()

@progress.route('/progress/export.csv', methods=['GET'])
@admin_required
def export_csv():
  filename = f'frames-{datetime.now():%Y%m%d-%H%M}.csv'
  return Response(stream_with_context(export_lines()), mimetype='text/csv',
                  headers={'Content-Disposition': f'attachment; filename="{filename}"'})
