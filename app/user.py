import psycopg
from flask_login import UserMixin
from flask_bcrypt import Bcrypt
from app import app, login_manager

bcrypt = Bcrypt(app)

class User(UserMixin):
    def __init__(self, user_id, username, email, password, bio = None, contact_info = None, user_image_url = None):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.password = password
        self.bio = bio
        self.contact_info = contact_info
        self.user_image_url = user_image_url
    def get_id(self):
        return str(self.user_id)
    
@login_manager.user_loader
def load_user(user_id):
    try:
        with psycopg.connect(host=app.config['DB_SERVER'],
                                    user=app.config['DB_USER'],
                                    password=app.config['DB_PASSWORD'],
                                    dbname=app.config['DB_NAME']) as con:
            cur = con.cursor()
            cur.execute('SELECT user_id, username, email, password, bio, contact_info, user_image_url FROM "User" WHERE user_id = %s', (user_id,))
            results = cur.fetchone()

            if results:
                user_id, username, email, password, bio, contact_info, user_image_url = results
                return User(user_id, username, email, password, bio, contact_info, user_image_url)
    except Exception as e:
        app.logger.error(f'Ошибка загрузки пользователя из базы данных: {e}')
    return None