from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SelectField, TextAreaField, IntegerField, FloatField, DateField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp
from models import Category, Movie

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Regexp(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', message='Invalid email address')])
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=50)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    password2 = PasswordField('Repeat Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class SubscriptionForm(FlaskForm):
    subscription_level = SelectField('Subscription Level', choices=[
        (1, 'Level 1 - £4.99/month (Single Device, No Downloads)'),
        (2, 'Level 2 - £7.99/month (Single Device, Downloads)'),
        (3, 'Level 3 - £9.99/month (3 Devices, Downloads)')
    ], coerce=int, validators=[DataRequired()])
    
    payment_type = SelectField('Payment Method', choices=[
        ('credit', 'Credit Card'),
        ('debit', 'Debit Card'),
        ('paypal', 'PayPal'),
        ('googlepay', 'Google Pay')
    ], validators=[DataRequired()])
    
    card_number = StringField('Card Number', validators=[DataRequired(), Length(min=16, max=19)])
    expiry_date = StringField('Expiry Date (MM/YY)', validators=[DataRequired(), Length(min=5, max=5)])
    cvv = StringField('CVV', validators=[DataRequired(), Length(min=3, max=4)])
    cardholder_name = StringField('Cardholder Name', validators=[DataRequired()])
    currency = SelectField('Currency', choices=[
        ('GBP', 'British Pound Sterling (£)'),
        ('USD', 'US Dollar ($)'),
        ('EUR', 'Euro (€)'),
        ('JPY', 'Japanese Yen (¥)')
    ], default='GBP')
    submit = SubmitField('Subscribe')

class PaymentMethodForm(FlaskForm):
    payment_type = SelectField('Payment Method', choices=[
        ('credit', 'Credit Card'),
        ('debit', 'Debit Card'),
        ('paypal', 'PayPal'),
        ('googlepay', 'Google Pay')
    ], validators=[DataRequired()])
    
    card_number = StringField('Card Number', validators=[DataRequired(), Length(min=16, max=19)])
    expiry_date = StringField('Expiry Date (MM/YY)', validators=[DataRequired(), Length(min=5, max=5)])
    cvv = StringField('CVV', validators=[DataRequired(), Length(min=3, max=4)])
    cardholder_name = StringField('Cardholder Name', validators=[DataRequired()])
    submit = SubmitField('Save Payment Method')

class UpgradeSubscriptionForm(FlaskForm):
    subscription_level = SelectField('Subscription Level', choices=[
        (1, 'Level 1 - £4.99/month (Single Device, No Downloads)'),
        (2, 'Level 2 - £7.99/month (Single Device, Downloads)'),
        (3, 'Level 3 - £9.99/month (3 Devices, Downloads)')
    ], coerce=int, validators=[DataRequired()])
    submit = SubmitField('Upgrade Subscription')

class DowngradeSubscriptionForm(FlaskForm):
    subscription_level = SelectField('Subscription Level', choices=[
        (1, 'Level 1 - £4.99/month (Single Device, No Downloads)'),
        (2, 'Level 2 - £7.99/month (Single Device, Downloads)'),
        (3, 'Level 3 - £9.99/month (3 Devices, Downloads)')
    ], coerce=int, validators=[DataRequired()])
    submit = SubmitField('Downgrade Subscription')

class CancelSubscriptionForm(FlaskForm):
    confirm_cancellation = BooleanField('I confirm that I want to cancel my subscription', validators=[DataRequired()])
    submit = SubmitField('Cancel Subscription')

class MovieForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[DataRequired()])
    release_year = IntegerField('Release Year', validators=[DataRequired(), NumberRange(min=1900, max=2030)])
    duration = IntegerField('Duration (minutes)', validators=[DataRequired(), NumberRange(min=1)])
    rating = SelectField('Rating', choices=[
        ('G', 'G'),
        ('PG', 'PG'),
        ('PG-13', 'PG-13'),
        ('R', 'R'),
        ('NC-17', 'NC-17')
    ], validators=[DataRequired()])
    poster_url = StringField('Poster URL', validators=[Optional(), Length(max=200)])
    poster_file = FileField('Upload Poster', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    video_url = StringField('Video URL', validators=[Optional(), Length(max=200)])
    video_file = FileField('Upload Video', validators=[
        FileAllowed(['mp4', 'webm', 'ogg'], 'Video files only!')
    ])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Save Movie')
    
    def __init__(self, *args, **kwargs):
        super(MovieForm, self).__init__(*args, **kwargs)
        self.category_id.choices = [(c.id, c.name) for c in Category.query.order_by('name').all()]

class CategoryForm(FlaskForm):
    name = StringField('Category Name', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description')
    submit = SubmitField('Save Category')

class SearchForm(FlaskForm):
    query = StringField('Search', validators=[DataRequired()])
    submit = SubmitField('Search')