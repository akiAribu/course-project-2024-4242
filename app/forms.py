from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, FileField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional

#Форма регистрации
class RegistrationForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=4, max=25)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Подтвердите пароль', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Регистрация')

#Форма авторизации
class LoginForm(FlaskForm):
    identifier = StringField('Имя пользователя или Email', validators=[DataRequired(), Length(min=4, max=25)])
    password = PasswordField('Пароль', validators=[DataRequired()])
    remember = BooleanField('Запомнить меня')
    submit = SubmitField('Войти')

#Форма редактирования профиля
class EditProfileForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=4, max=25)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Новый пароль (оставьте пустым, если не хотите менять)', validators=[Optional(), Length(min=6)])
    confirm_password = PasswordField('Подтвердите новый пароль', validators=[EqualTo('password', message='Пароли должны совпадать')])
    bio = TextAreaField('О себе', validators=[Optional(), Length(max=1024)])
    contact_info = TextAreaField('Контакты', validators=[Optional(), Length(max=512)])
    submit = SubmitField('Сохранить изменения')

#Форма редактирования клуба
class EditClubForm(FlaskForm):
    name = StringField('Название клуба', validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField('Описание клуба', validators=[Optional(), Length(max=512)])
    submit = SubmitField('Сохранить изменения')

#Форма редактирования проекта
class EditProjectForm(FlaskForm):
    name = StringField('Название проекта', validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField('Описание проекта', validators=[DataRequired(), Length(max=512)])
    start_date = StringField('Дата начала (YYYY-MM-DD)', validators=[DataRequired()])
    end_date = StringField('Дата завершения (YYYY-MM-DD)', validators=[Optional()])
    submit = SubmitField('Сохранить изменения')

#Форма создания проекта
class CreateProjectForm(FlaskForm):
    name = StringField('Название проекта', validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField('Описание проекта', validators=[DataRequired(), Length(max=512)])
    start_date = StringField('Дата начала (YYYY-MM-DD)', validators=[DataRequired()])
    end_date = StringField('Дата завершения (YYYY-MM-DD)', validators=[Optional()])
    submit = SubmitField('Создать проект')

#Форма создания поста проекта
class CreateProjectPostForm(FlaskForm):
    image = FileField('Выберите изображение', validators=[DataRequired()])
    caption = TextAreaField('Подпись к посту', validators=[Length(max=100)])
    submit = SubmitField('Создать публикацию')