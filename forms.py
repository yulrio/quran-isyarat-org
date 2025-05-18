# app/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField
from wtforms.validators import InputRequired, Email, EqualTo, Length

class UserAddForm(FlaskForm):
    email = StringField('Email', validators=[InputRequired(), Email(), Length(min=4)])
    first_name = StringField('First Name', validators=[InputRequired(), Length(min=2)])
    last_name = StringField('Last Name', validators=[InputRequired(), Length(min=2)])
    role = SelectField('Role', choices=[('user', 'User'), ('admin', 'Admin')])  # bisa dibatasi hanya user
    password1 = PasswordField('Password', validators=[InputRequired(), Length(min=7)])
    password2 = PasswordField('Confirm Password', validators=[EqualTo('password1')])
    submit = SubmitField('Add User')
