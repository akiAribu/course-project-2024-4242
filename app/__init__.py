from flask import Flask
from flask_login import LoginManager
from datetime import timedelta
from app.config import Config
from flask_bootstrap import Bootstrap5

app = Flask(__name__)
app.config.from_object(Config)
app.config['SESSION_PERMANENT'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)
app.secret_key = app.config['SECRET_KEY']

bootstrap = Bootstrap5(app)

login_manager = LoginManager(app)
login_manager.login_view = 'user_login'
login_manager.login_message = "Авторизируйтесь для доступа к закрытым страницам"
login_manager.login_message_category = 'success'

from app import routes, user