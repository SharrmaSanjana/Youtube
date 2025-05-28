from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, SubmitField, FileField, SelectField, HiddenField, IntegerField, DateField, BooleanField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Optional, NumberRange, Regexp
from app.models import User, Category, Playlist  # Ensure User, Category, and Playlist models are imported
from werkzeug.security import generate_password_hash
from flask_login import current_user  # Ensure current_user is imported
from app import db  

class RegistrationForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=50)])
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    age = IntegerField('Age', validators=[DataRequired(), NumberRange(min=0)])
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is taken. Please choose another one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is already registered. Please use another one.')

    def save_user(self):
        hashed_password = generate_password_hash(self.password.data)
        user = User(
            first_name=self.first_name.data,
            last_name=self.last_name.data,
            username=self.username.data,
            email=self.email.data,
            age=self.age.data,
            password_hash=hashed_password
        )
        db.session.add(user)
        db.session.commit()

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')

class ProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[Optional(), Length(max=50)])
    last_name = StringField('Last Name', validators=[Optional(), Length(max=50)])
    age = IntegerField('Age', validators=[Optional(), NumberRange(min=0)])
    profile_image = FileField('Profile Image')
    submit = SubmitField('Update Profile')

class VideoUploadForm(FlaskForm):
    title = StringField('Title', validators=[
        DataRequired(),
        Length(max=100, message='Title must be 100 characters or less'),
        Regexp(r'^[a-zA-Z0-9\s\-_.,!?\'\"()&+#@]*$',
            message='Title can only contain letters, numbers, and these special characters: -_.,!?\'\"()&+#@')
    ])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=5000, message='Description must be 5000 characters or less')
    ])
    video = FileField('Video', validators=[DataRequired()])
    thumbnail = FileField('Thumbnail')
    category = SelectField('Category', choices=[], coerce=int, validators=[DataRequired()])
    tags = StringField('Tags', validators=[
        Optional(),
        Length(max=500, message='Total tags length must be under 500 characters'),
        Regexp(r'^[\w\s,]*$', message='Tags can only contain letters, numbers, and commas')
    ])
    privacy = SelectField('Privacy', choices=[('public', 'Public'), ('private', 'Private'), ('unlisted', 'Unlisted')])
    age_restricted = BooleanField('Age Restricted')
    submit = SubmitField('Upload Video')
    # Remove the length field as it will be auto-detected

    def validate_tags(self, field):
        if field.data:
            tags = [tag.strip() for tag in field.data.split(',') if tag.strip()]
            if any(len(tag) > 30 for tag in tags):
                raise ValidationError('Each tag must be 30 characters or less')
            if len(tags) > 20:
                raise ValidationError('Maximum 20 tags allowed')
            # Clean and format tags like YouTube
            field.data = ', '.join(tags)

    def __init__(self, *args, **kwargs):
        super(VideoUploadForm, self).__init__(*args, **kwargs)
        self.category.choices = [(0, 'Select Category')] + [
            (category.id, category.name) for category in Category.query.order_by(Category.name).all()
        ]

class VideoUpdateForm(FlaskForm):
    title = StringField('Title', validators=[
        DataRequired(),
        Length(max=100, message='Title must be 100 characters or less'),
        Regexp(r'^[a-zA-Z0-9\s\-_.,!?\'\"()&+#@]*$',
            message='Title can only contain letters, numbers, and these special characters: -_.,!?\'\"()&+#@')
    ])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=5000, message='Description must be 5000 characters or less')
    ])
    category = SelectField('Category', choices=[], coerce=int, validators=[DataRequired()])
    tags = StringField('Tags', validators=[
        Optional(),
        Length(max=500, message='Tags must be 500 characters or less'),
        Regexp(r'^[a-zA-Z0-9\s,]*$', message='Tags must be comma-separated without special characters')
    ])
    submit = SubmitField('Update Video')

    def __init__(self, *args, **kwargs):
        super(VideoUpdateForm, self).__init__(*args, **kwargs)
        self.category.choices = [(0, 'Select Category')] + [
            (category.id, category.name) for category in Category.query.order_by(Category.name).all()
        ]

    def validate_tags(self, field):
        if field.data:
            tags = [tag.strip() for tag in field.data.split(',')]
            if any(len(tag) > 30 for tag in tags):
                raise ValidationError('Each tag must be 30 characters or less')
            if len(tags) > 20:
                raise ValidationError('Maximum 20 tags allowed')

class CommentForm(FlaskForm):
    comment = TextAreaField('Comment', validators=[DataRequired()])
    parent_id = HiddenField('Parent ID')
    submit = SubmitField('Post Comment')

class PlaylistForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired()])
    description = TextAreaField('Description')
    privacy = SelectField('Privacy', choices=[('public', 'Public'), ('private', 'Private'), ('unlisted', 'Unlisted')])
    submit = SubmitField('Create Playlist')

class AddToPlaylistForm(FlaskForm):
    playlist = SelectField('Playlist', choices=[], coerce=int, validators=[DataRequired()])
    submit = SubmitField('Add to Playlist')

    def __init__(self, *args, **kwargs):
        super(AddToPlaylistForm, self).__init__(*args, **kwargs)
        self.playlist.choices = [(playlist.id, playlist.name) for playlist in Playlist.query.filter_by(user_id=current_user.id).all()]

class WatchLaterForm(FlaskForm):
    submit = SubmitField('Watch Later')

class SaveOfflineForm(FlaskForm):
    submit = SubmitField('Save for Offline')

class AdvancedSearchForm(FlaskForm):
    query = StringField('Search', validators=[DataRequired()])
    upload_date = DateField('Upload Date', format='%Y-%m-%d', validators=[Optional()])
    video_length = IntegerField('Video Length (in seconds)', validators=[Optional()])
    view_count = IntegerField('Minimum View Count', validators=[Optional()])
    submit = SubmitField('Search')

class SettingsForm(FlaskForm):
    first_name = StringField('First Name', validators=[Optional(), Length(max=50)])
    last_name = StringField('Last Name', validators=[Optional(), Length(max=50)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('New Password', validators=[Optional()])
    confirm_password = PasswordField('Confirm New Password', validators=[Optional(), EqualTo('password')])
    profile_picture = FileField('Profile Picture')
    submit = SubmitField('Save Changes')
