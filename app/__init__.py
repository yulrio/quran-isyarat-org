import os
import pytz

from flask import Flask, render_template
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_sqlalchemy import SQLAlchemy

load_dotenv()
db_server = os.getenv('db_server')
db_port = os.getenv('db_port')
db_user = os.getenv('db_user')
db_password = os.getenv('db_password')
db_name = os.getenv('db_name')

db = SQLAlchemy()
csrf = CSRFProtect()
timezone = pytz.timezone('Asia/Jakarta')

# the value shipped in the old example.env is public, so it is refused too
OLD_EXAMPLE_SECRET_KEY = '123456789qwertyasdf'

def create_app():
  secret_key = os.getenv('SECRET_KEY', '')
  if secret_key.strip() in ('', OLD_EXAMPLE_SECRET_KEY):
    raise RuntimeError(
      'SECRET_KEY is empty or still the old example value. Set a random SECRET_KEY in app/.env; '
      'generate one with: python -c "import secrets;print(secrets.token_hex(32))"')

  # initialitation
  app = Flask(__name__)
  app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024 
  app.config['SECRET_KEY'] = secret_key
  # env values are strings: only an explicit "false" turns CSRF off
  app.config['WTF_CSRF_ENABLED'] = os.getenv('WTF_CSRF_ENABLED', '').strip().lower() not in ('false', '0', 'no', 'off')
  # no expiry, so long labelling sessions can still be saved
  app.config['WTF_CSRF_TIME_LIMIT'] = None
  app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
  app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+mysqlconnector://{db_user}:{db_password}@{db_server}:{db_port}/{db_name}'

  csrf.init_app(app)

  from .sanitize import safe_html
  app.add_template_filter(safe_html)

  @app.errorhandler(CSRFError)
  def csrf_error(error):
    # a page instead of a redirect, so Back still has what was typed
    return render_template('csrf_error.html', user=current_user), 400

  # create db
  from .models import User, Log
  db.init_app(app)
  with app.app_context():
    db.create_all()
    print("Created Database")

  # import blueprints
  from .routes.contents import contents
  from .routes.auth import auth
  from .routes.logs import logs
  from .routes.users import users
  from .routes.videos import videos
  from .routes.frames import frames
  from .routes.crud import cruds
  from .routes.labels import labels
  from .routes.words import words
  from .routes.titles import titles
  from .routes.progress import progress

  # register blueprint
  app.register_blueprint(contents, url_prefix='/')
  app.register_blueprint(auth, url_prefix='/')
  app.register_blueprint(logs, url_prefix='/')
  app.register_blueprint(users, url_prefix='/')
  app.register_blueprint(videos, url_prefix='/')
  app.register_blueprint(frames, url_prefix='/')
  app.register_blueprint(cruds, url_prefix='/')
  app.register_blueprint(labels, url_prefix='/')
  app.register_blueprint(words, url_prefix='/')
  app.register_blueprint(titles, url_prefix='/')
  app.register_blueprint(progress, url_prefix='/')

  login_manager = LoginManager()
  login_manager.login_view = 'auth.login'
  login_manager.init_app(app)

  @login_manager.user_loader
  def load_user(id):
    return User.query.get(int(id))

  # a changed static file gets a new URL, so browsers and the CDN do not serve the old one
  @app.url_defaults
  def static_version(endpoint, values):
    if endpoint == 'static' and 'filename' in values:
      path = os.path.join(app.static_folder, values['filename'])
      if os.path.isfile(path):
        values['v'] = int(os.path.getmtime(path))

  return app