import os
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv('.env'))

class Config(object):
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'abcde'
    DB_SERVER = os.environ.get('DB_SERVER')
    DB_USER = os.environ.get('DB_USER')
    DB_PASSWORD = os.environ.get('DB_PASSWORD')
    DB_NAME = os.environ.get('DB_NAME')
    SESSION_PERMANENT = False
    PERMANENT_SESSION_LIFETIME = 1800
    UPLOAD_FOLDER = 'app/static/uploads/profile_images'
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
   