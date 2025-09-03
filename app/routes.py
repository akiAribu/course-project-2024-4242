#routes.py
from app import app
from flask import request, render_template, redirect, url_for, flash, request, g, session, jsonify
from app.forms import RegistrationForm, LoginForm, EditProfileForm, CreateProjectForm, CreateProjectPostForm, EditClubForm, EditProjectForm
import psycopg
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_login import login_user, current_user, logout_user, login_required
from app.user import User
from datetime import datetime

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

#форматирование времени при выводе created_date
def format_datetime(value, format="%d.%m.%Y"):
    if isinstance(value, datetime):
        return value.strftime(format)
    return value
app.jinja_env.filters['format_datetime'] = format_datetime

#создание соединения с базой данных
def get_db_connection():
    con = psycopg.connect(host=app.config['DB_SERVER'],
                                 user=app.config['DB_USER'],
                                 password=app.config['DB_PASSWORD'],
                                 dbname=app.config['DB_NAME'])
    return con 

#регистрация пользователей
# Регистрация пользователей
@app.route('/register', methods=['GET', 'POST'])
def user_register():
    form = RegistrationForm()
    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        password = generate_password_hash(form.password.data)  # Хешируем пароль

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            # Проверка на существование пользователя с таким username или email
            select_query = '''
                SELECT username, email FROM "User" WHERE username = %s OR email = %s
            '''
            cur.execute(select_query, (username, email))
            existing_user = cur.fetchone()

            if existing_user:
                existing_username, existing_email = existing_user

                if existing_username == username:
                    flash('Имя пользователя уже занято. Пожалуйста, выберите другой.', 'danger')
                elif existing_email == email:
                    flash('Электронная почта уже зарегистрирована. Используйте другую.', 'danger')

                return redirect(url_for('user_register'))

            # Добавляем нового пользователя в базу данных
            insert_query = '''
                INSERT INTO "User" ("username", "email", "password")
                VALUES (%s, %s, %s)
            '''
            cur.execute(insert_query, (username, email, password))
            conn.commit()

            flash(f'Аккаунт создан для {username}!', 'success')
            return redirect(url_for('user_login'))

        except Exception as e:
            print(e)
            flash(f'Ошибка при регистрации: {e}', 'danger')
        finally:
            cur.close()
            conn.close()

    return render_template('registration.html', title='Регистрация', form=form)



#главная страница
@app.route('/')
@app.route('/main')
def main_page():
    if current_user.is_authenticated:
        return render_template('index.html', title = 'Основа', answer = f'Пользователь {current_user.username} авторизован')
    return  render_template('index.html', title = 'Основа', answer = "Войдите в профиль")

#авторизация пользователей
@app.route('/login', methods=['GET', 'POST'])
def user_login():
    if current_user.is_authenticated:
        return redirect(request.args.get('next') or url_for('profile'))
    
    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data  # Может быть username или email
        password = form.password.data
        rm = form.remember.data

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            # Проверяем, является ли введённый идентификатор email или username
            select_query = '''
                SELECT user_id, username, email, password FROM "User" 
                WHERE email = %s OR username = %s
            '''
            cur.execute(select_query, (identifier, identifier))
            user_data = cur.fetchone()

            if user_data:
                user_id, username, email, hashed_password = user_data
                if check_password_hash(hashed_password, password):
                    user = User(user_id, username, email, hashed_password)
                    login_user(user, remember=rm)
                    session.permanent = rm
                    flash('Вы успешно вошли', 'success')
                    return redirect(url_for('profile'))
                else:
                    flash('Неправильный пароль', 'danger')
            else:
                flash('Пользователь не найден.', 'danger')

        except Exception as e:
            flash(f'Ошибка при выполнении запроса: {e}', 'danger')
        finally:
            cur.close()
            conn.close()

    return render_template('login.html', title='Вход', form=form)




#выход из учетной записи
@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash('Вы вышли из аккаунта.', 'info')

    return redirect(url_for('main_page'))

#профиль пользователя
@app.route('/profile', methods=['GET'])
@login_required
def profile():
    conn = get_db_connection()
    cur = conn.cursor()

    select_query = '''
        SELECT bio, contact_info, created_date FROM "User" WHERE user_id = %s
    '''
    cur.execute(select_query, (current_user.user_id,))
    user_data = cur.fetchone()
    bio, contact_info, created_date = user_data

    select_query = '''
        SELECT up.image_url, up.caption, up.created_date
        FROM "UserPost" up
        JOIN "Image" i ON up.image_url = i.image_url
        WHERE up.user_id = %s
        ORDER BY up.created_date DESC
    '''
    cur.execute(select_query, (current_user.user_id,))
    posts = cur.fetchall()

    form_profile = EditProfileForm()

    cur.close()
    conn.close()


    return render_template('profile.html', 
                           user=current_user, 
                           bio = bio, 
                           contact_info = contact_info, 
                           created_date = created_date, 
                           posts = posts,
                           form_profile = form_profile)

#удаление профиля
@app.route('/delete_profile', methods=['POST'])
@login_required
def delete_profile():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # --- Получение пути к аватару пользователя ---
        select_query = '''
            SELECT "user_image_url" 
            FROM "User" 
            WHERE user_id = %s
        '''
        cur.execute(select_query, (current_user.user_id,))
        avatar_to_delete = cur.fetchone()[0]

        # Проверка, есть ли аватар
        if avatar_to_delete:
            print("Аватар для удаления:", avatar_to_delete)
            # Удаляем физический файл аватара
            avatar_path = os.path.join(app.root_path, avatar_to_delete)
            if os.path.exists(avatar_path):
                os.remove(avatar_path)
                print(f"Файл аватара {avatar_path} удален.")
            else:
                print(f"Файл аватара {avatar_path} не найден.")
        else:
            print("Аватар отсутствует.")

        # --- Удаление постов пользователя ---
        select_query = '''
            SELECT "image_url"
            FROM "UserPost"
            WHERE user_id = %s
        '''
        cur.execute(select_query, (current_user.user_id,))
        images_to_delete = [row[0] for row in cur.fetchall() if row[0] is not None]  # Исключаем None
        print("Изображения для удаления:", images_to_delete)

        # Удаляем записи о постах
        delete_query = '''
            DELETE FROM "UserPost" WHERE user_id = %s
        '''
        cur.execute(delete_query, (current_user.user_id,))

        # --- Удаление записи об участии в клубах ---
        delete_query = '''
            DELETE FROM "ClubMember" WHERE user_id = %s
        '''
        cur.execute(delete_query, (current_user.user_id,))

        # --- Удаление записи об участии в проектах ---
        delete_query = '''
            DELETE FROM "ProjectMember" WHERE user_id = %s
        '''
        cur.execute(delete_query, (current_user.user_id,))

        # --- Удаление учетной записи пользователя ---
        delete_query = '''
            DELETE FROM "User" WHERE user_id = %s
        '''
        cur.execute(delete_query, (current_user.user_id,))

        # Удаляем изображения из базы данных
        if images_to_delete:
            cur.execute('DELETE FROM "Image" WHERE image_url = ANY(%s)', (images_to_delete,))

            # Удаляем файлы изображений из файловой системы
            for image_url in images_to_delete:
                image_path = os.path.join(app.root_path, image_url.lstrip('/'))
                print("Попытка удаления файла:", image_path)
                if os.path.exists(image_path):
                    os.remove(image_path)
                    print(f"Файл {image_path} удален.")
                else:
                    print(f"Файл {image_path} не найден.")

        conn.commit()

        logout_user()
        flash('Ваш профиль успешно удален.', 'info')
        return redirect(url_for('main_page'))

    except Exception as e:
        print("Ошибка:", e)
        conn.rollback()  # Откатываем транзакцию при ошибке
        flash(f'Ошибка при удалении профиля: {e}', 'danger')
        return redirect(url_for('profile'))
    finally:
        cur.close()
        conn.close()
        

#перенаправление на просмотр профиля пользователя
@app.route('/view_profile/<int:user_id>', methods = ['GET'])
@login_required
def view_profile(user_id):
    if user_id == current_user.user_id:
        return redirect(url_for('profile'))
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        select_query = '''
            SELECT username, email, bio, user_image_url, contact_info, created_date FROM "User"
            WHERE user_id = %s
        '''
        cur.execute(select_query, (user_id,))
        user_data = cur.fetchone()
        if not user_data:
            flash('Пользователь не найден.', 'danger')
            return redirect(url_for('main_page'))
        username, email, bio, user_image, contact_info, created_date = user_data

        print(user_image)
        select_query = '''
            SELECT up.image_url, up.caption, up.created_date
            FROM "UserPost" up
            JOIN "Image" i ON up.image_url = i.image_url
            WHERE up.user_id = %s
            ORDER BY up.created_date DESC
        '''
        cur.execute(select_query, (user_id,))
        posts = cur.fetchall()

        return render_template('view_profile.html', 
                                username = username, 
                                email = email, 
                                bio = bio,
                                user_image = user_image, 
                                contact_info = contact_info, 
                                created_date = created_date,
                                posts = posts)
    except Exception as e:
        flash(f'Ошибка при выполнении запроса {e}', 'danger')
        return redirect(url_for('main_page'))
    finally:
        cur.close()
        conn.close()

@app.route('/search', methods=['GET'])
@login_required
def search_users():
    query = request.args.get('query')
    if not query:
        return render_template('search_results.html', users = None)
    
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        #добавь селекцию клубов и проектов для вывода в модальном окне поиска
        #нахождение пользователей
        select_query = '''
            SELECT user_id, username 
            FROM "User"
            WHERE (username ILIKE %s) AND user_id != %s
        '''
        cur.execute(select_query, (f'%{query}', current_user.user_id))
        users_list = cur.fetchall()
        users = [{'user_id' : user[0], 
                  'username' : user[1], 
                  'profile_url' : url_for('view_profile', user_id = user[0])} 
                  for user in users_list]
        
        #нахождение клубов
        select_clubs_query = '''
            SELECT c.club_id, c.name, u.username 
            FROM "Club" c
            JOIN "User" u ON c.created_by = u.user_id
            WHERE name ILIKE %s
        '''
        cur.execute(select_clubs_query, (f'%{query}%',))
        clubs_list = cur.fetchall()
        clubs = [{'club_id': club[0], 
                  'name': club[1], 
                  'creator_name' : club[2],
                  'view_url': url_for('view_club', club_id=club[0], _external=True)} 
                 for club in clubs_list]
        
        # Поиск проектов с информацией о клубе
        select_projects_query = '''
            SELECT p.project_id, p.name, c.club_id, c.name 
            FROM "Project" p
            JOIN "Club" c ON p.club_id = c.club_id
            WHERE p.name ILIKE %s
        '''
        cur.execute(select_projects_query, (f'%{query}%',))
        projects_list = cur.fetchall()
        projects = [{'project_id': project[0], 
                     'name': project[1], 
                     'club_id': project[2], 
                     'club_name': project[3], 
                     'club_url': url_for('view_club', club_id=project[2], _external=True)} 
                    for project in projects_list]

        return jsonify({'users' : users, 'clubs' : clubs, 'projects' : projects})
    except Exception as e:
        flash(f'Ошибка при выполнении запроса: {e}', 'danger')
        return jsonify({'users' : []})
    finally:
        cur.close()
        conn.close()

#редактирование профиля
@app.route('/edit_profile', methods = ['POST'])
@login_required
def edit_profile():
    form = EditProfileForm()

    if form.validate_on_submit():
        username = form.username.data
        email = form.email.data
        password = form.password.data
        bio = form.bio.data if form.bio.data else None
        contact_info = form.contact_info.data if form.contact_info.data else None

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            check_query = '''
                SELECT COUNT(*) FROM "User" WHERE email = %s AND user_id != %s
            '''
            cur.execute(check_query, (email, current_user.user_id))
            count = int(cur.fetchone()[0])

            if count > 0:
                return {'success': False, 'message': 'Пользователь с таким email уже существует.'}
            
            update_query = '''
                UPDATE "User"
                SET username = %s, email = %s, bio = %s, contact_info = %s
                WHERE user_id = %s
            '''

            cur.execute(update_query, (username, email, bio, contact_info, current_user.user_id))

            if password:
                hashed_password = generate_password_hash(password)
                update_password_query = '''
                    UPDATE "User" 
                    SET password = %s
                    WHERE user_id = %s
                '''
                cur.execute(update_password_query, (hashed_password, current_user.user_id))

            conn.commit()
            
             # Обновляем данные текущего пользователя в сессии
            current_user.username = username
            current_user.email = email
            current_user.bio = bio
            current_user.contact_info = contact_info

            if password:
                current_user.password = hashed_password

            return {'success': True, 'message': 'Изменения успешно сохранены.'}
        except Exception as e:
            conn.rollback()
            return {'success': False, 'message': f'Ошибка при обновлении данных: {str(e)}'}
        finally:
            cur.close()
            conn.close()
    else:
        errors = []
        for field, error in form.errors.items():
            errors.append(f'{field}: {", ".join(error)}')
        return {'success': False, 'message': ' '.join(errors)}
    

@app.route('/upload_profile_image', methods = ['POST'])
@login_required
def upload_profile_image():
    if 'profile_image' not in request.files:
        return {'success' : False, 'message' : 'Файл не выбран.'}
    
    file = request.files['profile_image']
    if file.filename == '':
        return {'success' : False, 'message' : 'Файл не выбран.'}
    
    if file and allowed_file(file.filename):
        upload_dir = os.path.join(app.root_path, 'static', 'uploads', 'profile_images')
        print(upload_dir)

        filename = secure_filename(file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
        filepath = os.path.join(upload_dir, unique_filename)

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            select_query = '''
                SELECT user_image_url FROM "User"
                WHERE user_id = %s
            '''
            cur.execute(select_query, (current_user.user_id,))
            old_image_url = cur.fetchone()[0]

            if old_image_url:
                old_filepath = os.path.join(app.root_path, old_image_url)
                if os.path.exists(old_filepath):
                    os.remove(old_filepath)
            
            file.save(filepath)

            relative_path = os.path.join('static', 'uploads', 'profile_images', unique_filename)

            update_query = '''
                UPDATE "User"
                SET user_image_url = %s
                WHERE user_id = %s
            '''
            cur.execute(update_query, (relative_path, current_user.user_id))
            conn.commit()

            current_user.user_image_url = relative_path

            return {'success' : True, 'message' : 'Изображение успешно загружено.'}
        except Exception as e:
            conn.rollback()
            return {'success' : False, 'message' : f'Ошибка при обновлении данных: {str(e)}'}
        finally:
            cur.close()
            conn.close()
    else:
        return {'success' : False, 'message' : 'Недопустимый формат файла.'}

#загрузка данных из формы поста пользователя
@app.route('/create_user_post', methods=['POST'])
@login_required
def create_user_post():
    if 'image' not in request.files:
        return {'success' : False, 'message' : 'Файл изображения не выбран.'}
    file = request.files['image']
    caption = request.form.get('caption', '')

    if file.filename == '':
        return {'success' : False, 'message' : 'Файл изображения не выбран.'}
    
    if file and allowed_file(file.filename):
        upload_dir = os.path.join(app.root_path, 'static', 'uploads', 'user_post_images')
        # os.makedirs(upload_dir, exist_ok = True)
        filename = secure_filename(file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
        filepath = os.path.join(upload_dir, unique_filename)

        file.save(filepath)

        relative_path = os.path.join('static', 'uploads', 'user_post_images', unique_filename)

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            insert_query = '''
                INSERT INTO "Image" ("image_url", "format", "size")
                VALUES (%s, %s, %s)
                RETURNING "image_url"
            '''
            image_format = filename.rsplit('.', 1)[1].lower()
            image_size = os.path.getsize(filepath)
            cur.execute(insert_query, (relative_path, image_format, image_size))
            image_url = cur.fetchone()[0]

            insert_query = '''
                INSERT INTO "UserPost" ("user_id", "image_url", "caption")
                VALUES (%s, %s, %s)
            '''
            cur.execute(insert_query, (current_user.user_id, image_url, caption))
            conn.commit()

            return {'success' : True, 'message' : 'Пост успешно создан.'}
        except Exception as e:
            conn.rollback()
            return {'success' : False, 'message' : f'Ошибка при создании поста: {str(e)}'}
        finally:
            cur.close()
            conn.close()
    else:
        return {'success' : False, 'message' : 'Недопустимый формат файла.'}

@app.route('/delete_post', methods=['POST'])
@login_required
def delete_post():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем image_url из запроса
        data = request.get_json()
        print(data)

        if not data or 'image_path' not in data:
            return jsonify({'success': False, 'message': 'URL изображения не указан.'})

        image_url = data['image_path']

        image_url = image_url.lstrip('/')  # Убираем начальный /
        image_url = image_url.replace('//', '/')
        # image_url = image_url.replace('/', '\\')

        print(f"Преобразованный URL изображения: {image_url}")

        # Удаляем запись о посте из таблицы UserPost
        delete_post_query = '''
            DELETE FROM "UserPost" 
            WHERE image_url = %s AND user_id = %s
        '''
        cur.execute(delete_post_query, (image_url, current_user.user_id))

        # Удаляем физический файл изображения
        image_path = os.path.join(app.root_path, image_url.lstrip('/'))
        if os.path.exists(image_path):
            os.remove(image_path)

        # Удаляем запись об изображении из таблицы Image
        delete_image_query = '''
            DELETE FROM "Image" 
            WHERE "image_url" = %s
        '''
        cur.execute(delete_image_query, (image_url,))

        # Подтверждаем изменения
        conn.commit()

        return jsonify({'success': True, 'message': 'Пост успешно удален.'})

    except Exception as e:
        print(e)
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при удалении поста: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/my_clubs')
@login_required
def my_clubs():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        select_query = '''
            SELECT c.club_id, c.name, c.created_by
            FROM "Club" c
            JOIN "ClubMember" cm ON c.club_id = cm.club_id
            WHERE cm.user_id = %s
        '''

        cur.execute(select_query, (current_user.user_id,))
        clubs = cur.fetchall()

        return render_template('my_clubs.html', clubs = clubs)

    except Exception as e:
        print(e)
        return redirect(url_for('profile'))
    finally:
        cur.close()
        conn.close()

@app.route('/my_projects')
@login_required
def my_projects():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        select_query = '''
            SELECT p.project_id, p.name, p.created_by
            FROM "Project" p
            JOIN "ProjectMember" pm ON p.project_id = pm.project_id
            WHERE pm.user_id = %s
        '''

        cur.execute(select_query, (current_user.user_id,))
        projects = cur.fetchall()

        return render_template('my_projects.html', projects = projects)

    except Exception as e:
        print(e)
        return redirect(url_for('profile'))
    finally:
        cur.close()
        conn.close()

@app.route('/create_club', methods=['POST'])
@login_required
def create_club():
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем данные из запроса
        data = request.get_json()
        if not data or 'name' not in data:
            return jsonify({'success': False, 'message': 'Не указано название клуба.'})

        name = data['name']
        print(name)

        # Вставляем новый клуб в таблицу Club
        insert_club_query = '''
            INSERT INTO "Club" ("name", "created_by")
            VALUES (%s, %s)
            RETURNING club_id
        '''
        cur.execute(insert_club_query, (name, current_user.user_id))
        new_club_id = cur.fetchone()[0]

        # Добавляем пользователя как участника клуба
        insert_member_query = '''
            INSERT INTO "ClubMember" ("user_id", "club_id", "role")
            VALUES (%s, %s, %s)
        '''
        cur.execute(insert_member_query, (current_user.user_id, new_club_id, 'Creator'))

        conn.commit()
        return jsonify({'success': True, 'message': 'Клуб успешно создан.'})

    except Exception as e:
        print(e)
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при создании клуба: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/get_club_members/<int:club_id>', methods=['GET'])
@login_required
def get_club_members(club_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем список участников клуба
        cur.execute('''
            SELECT u.user_id, u.username 
            FROM "ClubMember" cm
            JOIN "User" u ON cm.user_id = u.user_id
            WHERE cm.club_id = %s
        ''', (club_id,))
        members = cur.fetchall()

        members_list = [{
            "user_id": member[0],
            "username": member[1],
            "profile_url": url_for('view_profile', user_id=member[0])
        } for member in members]

        return jsonify({"success": True, "members": members_list})

    except Exception as e:
        print("Ошибка при загрузке участников клуба:", e)
        return jsonify({"success": False, "message": "Ошибка загрузки участников клуба."})

    finally:
        cur.close()
        conn.close()

@app.route('/remove_club_member/<int:club_id>', methods=['POST'])
@login_required
def remove_club_member(club_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        data = request.get_json()
        print(data)
        if not data or 'user_id' not in data:
            return jsonify({'success': False, 'message': 'ID пользователя не найден.'})
        
        user_id_data = data['user_id']

        # Проверяем, является ли текущий пользователь создателем клуба
        cur.execute('SELECT created_by FROM "Club" WHERE club_id = %s', (club_id,))
        club_creator = cur.fetchone()

        if not club_creator or club_creator[0] != current_user.user_id:
            return jsonify({'success': False, 'message': 'Вы не являетесь создателем клуба.'})

        # Удаляем участника из клуба
        cur.execute('DELETE FROM "ClubMember" WHERE club_id = %s AND user_id = %s', (club_id, user_id_data))
        conn.commit()

        return jsonify({'success': True, 'message': 'Участник успешно удален из клуба.'})

    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при удалении участника: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/upload_club_image/<int:club_id>', methods=['POST'])
@login_required
def upload_club_image(club_id):
    if 'club_image' not in request.files:
        return jsonify({'success': False, 'message': 'Файл не выбран.'})

    file = request.files['club_image']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'Файл не выбран.'})

    if file and allowed_file(file.filename):
        upload_dir = os.path.join(app.root_path, 'static', 'uploads', 'club_images')
        os.makedirs(upload_dir, exist_ok=True)

        filename = secure_filename(file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
        filepath = os.path.join(upload_dir, unique_filename)

        file.save(filepath)

        relative_path = os.path.join('static', 'uploads', 'club_images', unique_filename)
        print('PYTE' + relative_path)

        conn = get_db_connection()
        cur = conn.cursor()
        try:
            # Проверяем, является ли текущий пользователь создателем клуба
            cur.execute('SELECT created_by FROM "Club" WHERE club_id = %s', (club_id,))
            club = cur.fetchone()

            if not club:
                return jsonify({'success': False, 'message': 'Клуб не найден.'})

            if club[0] != current_user.user_id:
                return jsonify({'success': False, 'message': 'Вы не являетесь создателем клуба.'})

            # Удаляем старое изображение, если оно есть
            cur.execute('SELECT club_image_id FROM "Club" WHERE club_id = %s', (club_id,))
            old_image_url = cur.fetchone()[0]
            if old_image_url:
                old_filepath = os.path.join(app.root_path, old_image_url)
                if os.path.exists(old_filepath):
                    os.remove(old_filepath)

            # Обновляем изображение клуба в БД
            cur.execute('UPDATE "Club" SET club_image_id = %s WHERE club_id = %s', (relative_path, club_id))
            conn.commit()

            return jsonify({'success': True, 'message': 'Изображение успешно загружено.'})
        except Exception as e:
            conn.rollback()
            return jsonify({'success': False, 'message': f'Ошибка при обновлении данных: {str(e)}'})
        finally:
            cur.close()
            conn.close()
    else:
        return jsonify({'success': False, 'message': 'Недопустимый формат файла.'})
        
@app.route('/edit_club/<int:club_id>', methods = ['POST'])
@login_required
def edit_club(club_id):
    form = EditClubForm()

    if form.validate_on_submit():
        club_name = form.name.data
        club_description = form.description.data if form.description.data else None

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            # Получаем текущее название клуба
            cur.execute('SELECT name FROM "Club" WHERE club_id = %s AND created_by = %s', (club_id, current_user.user_id))
            existing_club = cur.fetchone()

            if not existing_club:
                return jsonify({'success': False, 'message': 'Клуб не найден'})
            
            current_name = existing_club[0]
           
            # Проверяем, есть ли у пользователя другой клуб с таким же названием
            check_query = '''
                SELECT COUNT (*) FROM "Club" 
                WHERE name = %s AND created_by = %s AND club_id != %s
            '''
            cur.execute(check_query, (club_name, current_user.user_id, club_id))

            count = int(cur.fetchone()[0])

            if count > 0:
                return {'success' : False, 'message' : 'Вы не можете создать два клуба с одинаковым именем.'}

            #Обновляем данные клуба
            update_query = '''
                UPDATE "Club"
                SET name = %s, description = %s
                WHERE club_id = %s AND created_by = %s
            '''

            cur.execute(update_query, (club_name, club_description, club_id,current_user.user_id))

            conn.commit()
 
            return jsonify({'success' : True, 'message' : 'Изменения успешно сохранены'})
        except Exception as e:
            conn.rollback()
            return jsonify({'success' : False, 'message' : f'Ошибка при обновлении базы данных: {str(e)}'})
        finally:
            cur.close()
            conn.close()
    else:
        errors = ' '.join(f'{field}: {", ".join(errors)}' for field, errors in form.errors.items())
        return jsonify({'success': False, 'message': errors})

@app.route('/delete_club', methods = ['POST'])
@login_required
def delete_club():
    data = request.get_json()
    print(data)
    club_id = data.get('club_id')

    if not club_id:
        return jsonify({'success' : False, 'message' : 'Не указан ID клуба'})
    
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        cur.execute('SELECT created_by FROM "Club" WHERE club_id = %s', (club_id,))
        club = cur.fetchone()

        if not club:
            return jsonify({"success": False, "message": "Клуб не найден."})

        if club[0] != current_user.user_id:
            return jsonify({"success": False, "message": "Вы не являетесь создателем клуба."})
        
         # Получаем все проекты клуба
        cur.execute('SELECT project_id FROM "Project" WHERE club_id = %s', (club_id,))
        projects_to_delete = [row[0] for row in cur.fetchall()]
        
        # Удаляем все проекты клуба (включая посты и изображения)
        for project_id in projects_to_delete:
            cur.execute('SELECT image_url FROM "ProjectPost" WHERE project_id = %s', (project_id,))
            images_to_delete = [row[0] for row in cur.fetchall() if row[0]]

            cur.execute('DELETE FROM "ProjectPost" WHERE project_id = %s', (project_id,))
            if images_to_delete:
                cur.execute('DELETE FROM "Image" WHERE image_url = ANY(%s)', (images_to_delete,))
                for image_url in images_to_delete:
                    image_path = os.path.join(app.root_path, image_url.lstrip('/'))
                    if os.path.exists(image_path):
                        os.remove(image_path)

            cur.execute('DELETE FROM "ProjectMember" WHERE project_id = %s', (project_id,))
            cur.execute('DELETE FROM "Project" WHERE project_id = %s', (project_id,))
        
                # Удаляем участников клуба
        cur.execute('DELETE FROM "ClubMember" WHERE club_id = %s', (club_id,))

        # Удаляем сам клуб
        cur.execute('DELETE FROM "Club" WHERE club_id = %s', (club_id,))

        conn.commit()

        return jsonify({"success": True})

    except Exception as e:
        print(e)
        conn.rollback()
        return jsonify({"success": False, "message": str(e)})
    finally:
        cur.close()
        conn.close()

@app.route('/view_club/<int:club_id>', methods=['GET'])
@login_required
def view_club(club_id):
    print(club_id)
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        # Получаем информацию о клубе
        select_query = '''
            SELECT c.club_id, c.name, c.club_image_id, c.description, c.created_by, c.created_date
            FROM "Club" c
            WHERE c.club_id = %s
        '''
        cur.execute(select_query, (club_id,))
        club_data = cur.fetchone()

        if not club_data:
            flash('Клуб не найден.', 'danger')
            return redirect(url_for('my_clubs'))

        club_id, name, club_image_id, description, created_by_id, created_date = club_data

        # Получаем username создателя клуба
        select_creator_query = 'SELECT username FROM "User" WHERE user_id = %s'
        cur.execute(select_creator_query, (created_by_id,))
        creator_data = cur.fetchone()
        creator_username = creator_data[0] if creator_data else "Пользователь удален"

        # Проверяем, является ли текущий пользователь участником клуба
        select_member_query = '''
            SELECT COUNT(*) FROM "ClubMember"
            WHERE user_id = %s AND club_id = %s
        '''
        cur.execute(select_member_query, (current_user.user_id, club_id))
        is_member = cur.fetchone()[0] > 0

        # Получаем проекты клуба
        select_projects_query = '''
            SELECT project_id, name, description, start_date, created_by 
            FROM "Project"
            WHERE club_id = %s
        '''
        cur.execute(select_projects_query, (club_id,))
        projects = cur.fetchall()

        project_list = [
            {
                "id": p[0],
                "name": p[1],
                "description": p[2],
                "start_date": p[3],
                "created_by": p[4]
            }
            for p in projects
        ]

        form_club = EditClubForm()
        form_project = CreateProjectForm()

        return render_template(
            'view_club.html',
            club_id = club_id,
            club_image_id = club_image_id,
            name = name,
            description = description,
            created_by_username = creator_username,
            created_by_id = created_by_id,
            created_date = created_date,
            form_project = form_project,
            form_club = form_club,
            projects = project_list,
            user_id = current_user.user_id,  # Добавляем информацию о текущем пользователе
            is_member = is_member
        )

    except Exception as e:
        print(e)
        flash(f'Ошибка при загрузке клуба: {e}', 'danger')
        return redirect(url_for('my_clubs'))
    finally:
        cur.close()
        conn.close()

# Маршрут для вступления в клуб
@app.route('/join_club/<int:club_id>', methods=['POST'])
@login_required
def join_club(club_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Проверяем, является ли пользователь уже участником клуба
        select_query = '''
            SELECT COUNT(*) FROM "ClubMember"
            WHERE user_id = %s AND club_id = %s
        '''
        cur.execute(select_query, (current_user.user_id, club_id))
        count = cur.fetchone()[0]

        if count > 0:
            return jsonify({'success': False, 'message': 'Вы уже являетесь участником этого клуба.'})

        # Добавляем пользователя в клуб
        insert_query = '''
            INSERT INTO "ClubMember" (user_id, club_id, role)
            VALUES (%s, %s, 'Member')
        '''
        cur.execute(insert_query, (current_user.user_id, club_id))
        conn.commit()

        return jsonify({'success': True, 'message': 'Вы успешно вступили в клуб.'})

    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при вступлении в клуб: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/leave_club/<int:club_id>', methods=['POST'])
@login_required
def leave_club(club_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Проверяем, является ли пользователь участником клуба
        cur.execute(
            'SELECT COUNT(*) FROM "ClubMember" WHERE user_id = %s AND club_id = %s',
            (current_user.user_id, club_id),
        )
        if cur.fetchone()[0] == 0:
            return jsonify({'success': False, 'message': 'Вы не состоите в этом клубе.'})

        # Удаляем пользователя из клуба
        cur.execute(
            'DELETE FROM "ClubMember" WHERE user_id = %s AND club_id = %s',
            (current_user.user_id, club_id),
        )
        conn.commit()
        return jsonify({'success': True, 'message': 'Вы успешно покинули клуб.'})

    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка: {str(e)}'})

    finally:
        cur.close()
        conn.close()


@app.route('/create_project/<int:club_id>', methods=['POST'])
@login_required
def create_project(club_id):
    form = CreateProjectForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        cur = conn.cursor()
        try:
            insert_query = '''
                INSERT INTO "Project" ("name", "description", "start_date", "end_date", "club_id", "created_by")
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING project_id, name, description, start_date
            '''
            cur.execute(insert_query, (
                form.name.data,
                form.description.data,
                form.start_date.data,
                form.end_date.data,
                club_id,
                current_user.user_id
            ))
            project = cur.fetchone()

            # Добавляем создателя проекта в таблицу ProjectMember
            insert_query = '''
                INSERT INTO "ProjectMember" ("user_id", "project_id", "role")
                VALUES (%s, %s, %s)
            '''
            print(project[0])
            cur.execute(insert_query, (current_user.user_id, project[0], 'Creator'))

            conn.commit()

            return jsonify({
                "success": True,
                "project": {
                    "id": project[0],
                    "name": project[1],
                    "description": project[2],
                    "start_date": project[3]
                }
            })
        except Exception as e:
            print(e)
            conn.rollback()
            return jsonify({"success": False, "message": str(e)})
        finally:
            cur.close()
            conn.close()
    else:
        return jsonify({"success": False, "message": "Ошибка в данных формы!"})
    
@app.route('/get_project_members/<int:project_id>', methods=['GET'])
@login_required
def get_project_members(project_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем список участников проекта
        cur.execute('''
            SELECT u.user_id, u.username 
            FROM "ProjectMember" pm
            JOIN "User" u ON pm.user_id = u.user_id
            WHERE pm.project_id = %s
        ''', (project_id,))
        members = cur.fetchall()

        members_list = [{
            "user_id": member[0],
            "username": member[1],
            "profile_url": url_for('view_profile', user_id=member[0])
        } for member in members]

        return jsonify({"success": True, "members": members_list})

    except Exception as e:
        print("Ошибка при загрузке участников клуба:", e)
        return jsonify({"success": False, "message": "Ошибка загрузки участников клуба."})

    finally:
        cur.close()
        conn.close()

@app.route('/edit_project/<int:project_id>', methods = ['POST'])
@login_required
def edit_project(project_id):
    form = EditProjectForm()

    if form.validate_on_submit():
        project_name = form.name.data
        project_description = form.description.data if form.description.data else None
        start_date = form.start_date.data
        end_date = form.end_date.data  if form.end_date.data else None

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            # Получаем текущее название проекта
            select_query = '''
                SELECT name FROM "Project" 
                WHERE project_id = %s AND created_by = %s
            '''
            cur.execute(select_query, (project_id, current_user.user_id))
            existing_project = cur.fetchone()

            if not existing_project:
                return jsonify({'success' : False, 'message' : 'Проект не найден'})
            
            current_name = existing_project[0]

            # Проверяем, есть ли у пользователя другой проект с таким же названием
            check_query = '''
                SELECT COUNT (*) FROM "Project"
                WHERE name = %s AND created_by = %s AND project_id != %s
            '''
            cur.execute(check_query, (project_name, current_user.user_id, project_id))

            count = int(cur.fetchone()[0])

            if count > 0:
                return {'success' : False, 'message' : 'Вы не можете создать два проекта с одинаковым названием'}

            #Обновляем данные проекта
            update_query = '''
                UPDATE "Project"
                SET name = %s, description = %s, start_date = %s, end_date = %s
            '''

            cur.execute(update_query, (project_name, project_description, start_date, end_date))
            conn.commit()

            return jsonify({'success' : True, 'message' : 'Изменения успешно сохранены'})
        
        except Exception as e:
            conn.rollback()
            return jsonify({'success' : False, 'message' : f'Ошибка при обновлении базы данных: {str(e)}'})
        finally:
            cur.close()
            conn.close()
    else:
        errors = ' '.join(f'{field}: {", ".join(errors)}' for field, errors in form.errors.items())
        return jsonify({'success': False, 'message': errors})

@app.route('/remove_project_member/<int:project_id>', methods=['POST'])
@login_required
def remove_project_member(project_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        data = request.get_json()
        print(data)
        if not data or 'user_id' not in data:
            return jsonify({'success': False, 'message': 'ID пользователя не найден.'})
        
        user_id_data = data['user_id']

        # Проверяем, является ли текущий пользователь создателем клуба
        cur.execute('SELECT created_by FROM "Project" WHERE project_id = %s', (project_id,))
        project_creator = cur.fetchone()

        if not project_creator or project_creator[0] != current_user.user_id:
            return jsonify({'success': False, 'message': 'Вы не являетесь создателем клуба.'})

        # Удаляем участника из клуба
        cur.execute('DELETE FROM "ProjectMember" WHERE project_id = %s AND user_id = %s', (project_id, user_id_data))
        conn.commit()

        return jsonify({'success': True, 'message': 'Участник успешно удален из клуба.'})

    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при удалении участника: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/join_project/<int:project_id>', methods = ['POST'])
@login_required
def join_project(project_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        select_query = '''
            SELECT COUNT(*) FROM "ProjectMember"
            WHERE user_id = %s AND project_id = %s
        '''
        cur.execute(select_query, (current_user.user_id, project_id))
        count = int(cur.fetchone()[0])

        if count > 0:
            return jsonify({'success': False, 'message': 'Вы уже являетесь участником этого проекта.'})

        insert_query = '''
            INSERT INTO "ProjectMember" (user_id, project_id, role)
            VALUES (%s, %s, 'Member')
        '''
        cur.execute(insert_query, (current_user.user_id, project_id))
        conn.commit()

        return jsonify({'success': True, 'message': 'Вы успешно вступили в проект.'})
    
    except Exception as e:
        print(e)
        return jsonify({'success': False, 'message': f'Ошибка при вступлении в проект: {str(e)}'})
    finally:
        cur.close()
        conn.close()

@app.route('/leave_project/<int:project_id>', methods=['POST'])
@login_required
def leave_project(project_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Проверяем, является ли пользователь участником клуба
        cur.execute(
            'SELECT COUNT(*) FROM "ProjectMember" WHERE user_id = %s AND project_id = %s',
            (current_user.user_id, project_id),
        )
        if cur.fetchone()[0] == 0:
            return jsonify({'success': False, 'message': 'Вы не состоите в этом проекте.'})

        # Удаляем пользователя из клуба
        cur.execute(
            'DELETE FROM "ProjectMember" WHERE user_id = %s AND project_id = %s',
            (current_user.user_id, project_id),
        )
        conn.commit()
        return jsonify({'success': True, 'message': 'Вы успешно покинули проект.'})

    except Exception as e:
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка: {str(e)}'})

    finally:
        cur.close()
        conn.close()

@app.route('/delete_project', methods=['POST'])
@login_required
def delete_project():
    data = request.get_json()
    project_id = data.get('project_id')

    if not project_id:
        return jsonify({"success": False, "message": "Не указан ID проекта."})

    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем информацию о проекте
        cur.execute('SELECT created_by, club_id FROM "Project" WHERE project_id = %s', (project_id,))
        project = cur.fetchone()

        if not project:
            return jsonify({"success": False, "message": "Проект не найден."})

        project_creator = project[0]
        club_id = project[1]

        # Проверяем, является ли пользователь создателем клуба
        cur.execute('SELECT created_by FROM "Club" WHERE club_id = %s', (club_id,))
        club_creator = cur.fetchone()

        if not club_creator:
            return jsonify({"success": False, "message": "Клуб, связанный с проектом, не найден."})

        club_creator = club_creator[0]

        # Проверяем, имеет ли текущий пользователь право на удаление
        if current_user.user_id not in (project_creator, club_creator):
            return jsonify({"success": False, "message": "У вас нет прав для удаления этого проекта."})

        # Получаем все изображения, связанные с постами проекта
        cur.execute('SELECT image_url FROM "ProjectPost" WHERE project_id = %s', (project_id,))
        images_to_delete = [row[0] for row in cur.fetchall() if row[0]]

        # Удаляем посты проекта
        cur.execute('DELETE FROM "ProjectPost" WHERE project_id = %s', (project_id,))

        # Удаляем изображения из базы данных и файловой системы
        if images_to_delete:
            cur.execute('DELETE FROM "Image" WHERE image_url = ANY(%s)', (images_to_delete,))
            for image_url in images_to_delete:
                image_path = os.path.join(app.root_path, image_url.lstrip('/'))
                if os.path.exists(image_path):
                    os.remove(image_path)

        # Удаляем участников проекта
        cur.execute('DELETE FROM "ProjectMember" WHERE project_id = %s', (project_id,))

        # Удаляем проект
        cur.execute('DELETE FROM "Project" WHERE project_id = %s', (project_id,))

        conn.commit()
        return jsonify({"success": True})

    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)})

    finally:
        cur.close()
        conn.close()



@app.route('/view_project/<int:project_id>', methods=['GET'])
@login_required
def view_project(project_id):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        select_query = '''
            SELECT p.name, p.description, p.start_date, p.end_date, p.created_by, c.club_id, c.name 
            FROM "Project" p
            JOIN "Club" c ON p.club_id = c.club_id
            WHERE p.project_id = %s
        '''
        # Получаем информацию о проекте
        cur.execute(select_query, (project_id,))
        project = cur.fetchone()

        if not project:
            flash('Проект не найден.', 'danger')
            return redirect(url_for('my_clubs'))

        project_name, project_description, start_date, end_date, created_by, club_id, club_name = project

         # Проверяем, является ли текущий пользователь участником проекта
        select_member_query = '''
            SELECT COUNT(*) FROM "ProjectMember"
            WHERE user_id = %s AND project_id = %s
        '''
        cur.execute(select_member_query, (current_user.user_id, project_id))
        is_member = cur.fetchone()[0] > 0
        print(is_member)

        # Получаем username создателя клуба
        select_creator_query = 'SELECT username FROM "User" WHERE user_id = %s'
        cur.execute(select_creator_query, (created_by,))
        creator_data = cur.fetchone()
        creator_username = creator_data[0] if creator_data else "Пользователь удален"

        # Получаем посты, связанные с проектом
        select_query = '''
            SELECT pp.image_url, pp.caption, pp.created_date 
            FROM "ProjectPost" pp
            WHERE pp.project_id = %s
            ORDER BY pp.created_date DESC
        '''
        cur.execute(select_query, (project_id,))
        posts = cur.fetchall()

        formatted_posts = [
            {
                "image": url_for('static', filename=post[0].replace('\\', '/').replace('static', '')),
                "caption": post[1],
                "date": post[2]
            }
            for post in posts
        ]

        cur.execute('SELECT created_by FROM "Club" WHERE club_id = %s', (club_id,))
        club_owner = cur.fetchone()[0]

        print(club_owner)
        cps_form = CreateProjectPostForm()
        ep_form = EditProjectForm()

        print(is_member)
        return render_template(
            'view_project.html',
            project_id=project_id,
            project_name=project_name,
            project_description=project_description,
            start_date=start_date,
            end_date=end_date,
            created_by_username=creator_username,
            created_by_id = created_by,
            club_id=club_id,
            club_name=club_name,
            club_owner=club_owner,
            posts=formatted_posts,
            is_member = is_member,
            cps_form = cps_form,
            ep_form = ep_form
        )

    except Exception as e:
        print(e)
        flash(f'Ошибка при загрузке проекта: {e}', 'danger')
        return redirect(url_for('view_club', club_id = club_id))
    
    finally:
        cur.close()
        conn.close()

@app.route('/create_project_post/<int:project_id>', methods=['POST'])
@login_required
def create_project_post(project_id):
    form = CreateProjectPostForm()
    print(form.image.data)
    print(request.files)
    
    if not form.image.data or not form.image.data.filename:
        return {'success': False, 'message': 'Файл изображения не выбран.'}
    
    file = form.image.data
    caption = form.caption.data or ''
    
    if file and allowed_file(file.filename):
        upload_dir = os.path.join(app.root_path, 'static', 'uploads', 'project_post_images')

        filename = secure_filename(file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
        filepath = os.path.join(upload_dir, unique_filename)

        print(unique_filename)
        print(filepath)
        file.save(filepath)

        relative_path = os.path.join('static', 'uploads', 'project_post_images', unique_filename)

        conn = get_db_connection()
        cur = conn.cursor()
        try:
            # Вставка изображения в базу данных
            insert_query = '''
                INSERT INTO "Image" ("image_url", "format", "size")
                VALUES (%s, %s, %s)
                RETURNING "image_url"
            '''
            image_format = filename.rsplit('.', 1)[1].lower()
            image_size = os.path.getsize(filepath)
            cur.execute(insert_query, (relative_path, image_format, image_size))
            image_url = cur.fetchone()[0]

            # Вставка поста в базу данных
            insert_query = '''
                INSERT INTO "ProjectPost" ("project_id", "image_url", "caption")
                VALUES (%s, %s, %s)
            '''
            cur.execute(insert_query, (project_id, image_url, caption))
            conn.commit()

            return {'success': True, 'message': 'Пост успешно создан.'}
        except Exception as e:
            print(e)
            conn.rollback()
            return {'success': False, 'message': f'Ошибка при создании поста: {str(e)}'}
        finally:
            cur.close()
            conn.close()
    else:
        return {'success': False, 'message': 'Недопустимый формат файла.'}

@app.route('/delete_project_post/<int:project_id>', methods=['POST'])
@login_required
def delete_project_post(project_id):
    conn = get_db_connection()
    cur = conn.cursor()

    try:
        # Получаем image_url из запроса
        data = request.get_json()
        print(data)

        if not data or 'image_path' not in data:
            return jsonify({'success': False, 'message': 'URL изображения не указан.'})

        image_url = data['image_path']

        image_url = image_url.lstrip('/')  # Убираем начальный /
        image_url = image_url.replace('//', '/')
        # image_url = image_url.replace('/', '\\')

        print(f"Преобразованный URL изображения: {image_url}")

        # Удаляем запись о посте из таблицы UserPost
        delete_post_query = '''
            DELETE FROM "ProjectPost" 
            WHERE image_url = %s AND project_id = %s
        '''
        cur.execute(delete_post_query, (image_url, project_id))

        # Удаляем физический файл изображения
        image_path = os.path.join(app.root_path, image_url.lstrip('/'))
        if os.path.exists(image_path):
            os.remove(image_path)

        # Удаляем запись об изображении из таблицы Image
        delete_image_query = '''
            DELETE FROM "Image" 
            WHERE "image_url" = %s
        '''
        cur.execute(delete_image_query, (image_url,))

        # Подтверждаем изменения
        conn.commit()

        return jsonify({'success': True, 'message': 'Пост успешно удален.'})

    except Exception as e:
        print(e)
        conn.rollback()
        return jsonify({'success': False, 'message': f'Ошибка при удалении поста: {str(e)}'})

    finally:
        cur.close()
        conn.close()


#вывод окна с данными базы данных
@app.route('/testdb')
def test_connection():
    con = None
    message = ""
    try:
        with psycopg.connect(host=app.config['DB_SERVER'],
                         user=app.config['DB_USER'],
                         password=app.config['DB_PASSWORD'],
                         dbname=app.config['DB_NAME']) as con:
            cur = con.cursor()
            cur.execute("""
                        SELECT table_name 
                        FROM information_schema.tables
                        WHERE table_schema = 'public'""")
            tables = cur.fetchall()

            if not tables:
                message = "База данных не содержит таблиц"
            else:
                message = "Данные из базы данных:\n"
                for table in tables:
                    table_name = table[0]
                    message += f"\nТаблица: {table_name}\n"

                    cur.execute(f'SELECT * FROM "{table_name}"')
                    rows = cur.fetchall()
                    columns = [desc[0] for desc in cur.description]

                    message += ", ".join(columns) + '\n'
                    for row in rows:
                        message += str(row) + '\n'
                    message += '-' * 50 + '\n'
    
    except Exception as e:
        message = f"Ошибка подключения или выполнения запроса: {e}"
    finally:
        if con:
            con.close()
        return f"<pre>{message}</pre>"
    
if __name__ == '__main__':
    app.run(debug=True)