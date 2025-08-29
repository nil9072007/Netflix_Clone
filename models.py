from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    subscription_level = db.Column(db.Integer, default=0)  # 0: None, 1: Level 1, 2: Level 2, 3: Level 3
    subscription_date = db.Column(db.DateTime, default=None)
    last_payment_date = db.Column(db.DateTime, default=None)
    next_payment_date = db.Column(db.DateTime, default=None)
    cancellation_date = db.Column(db.DateTime, default=None)
    device_id = db.Column(db.String(100), default=None)
    device_switch_date = db.Column(db.DateTime, default=None)
    payment_method_id = db.Column(db.Integer, db.ForeignKey('payment_method.id'), default=None)
    is_admin = db.Column(db.Boolean, default=False)
    
    # Default payment method relationship
    payment_method = db.relationship('PaymentMethod', foreign_keys=[payment_method_id], backref='default_user')
    
    # All payment methods relationship
    payment_methods = db.relationship('PaymentMethod', foreign_keys='PaymentMethod.user_id', backref='user', lazy='dynamic')
    
    watch_history = db.relationship('WatchHistory', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def can_switch_device(self):
        if self.subscription_level == 3:
            return True
        if self.device_switch_date is None:
            return True
        days_since_switch = (datetime.now() - self.device_switch_date).days
        return days_since_switch >= 7
    
    def update_device(self, device_id):
        if self.can_switch_device():
            self.device_id = device_id
            self.device_switch_date = datetime.now()
            return True
        return False

class PaymentMethod(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    card_number = db.Column(db.String(20), nullable=False)
    expiry_date = db.Column(db.String(10), nullable=False)
    cvv = db.Column(db.String(5), nullable=False)
    cardholder_name = db.Column(db.String(100), nullable=False)
    payment_type = db.Column(db.String(50), nullable=False)  # credit, debit, paypal, googlepay
    is_default = db.Column(db.Boolean, default=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    payments = db.relationship('Payment', backref='payment_method', lazy=True)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    payment_method_id = db.Column(db.Integer, db.ForeignKey('payment_method.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default='GBP')
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    payment_type = db.Column(db.String(50), nullable=False)  # subscription, upgrade, downgrade
    transaction_id = db.Column(db.String(100), unique=True, nullable=False)
    receipt_sent = db.Column(db.Boolean, default=False)
    
    # Add the user relationship
    user = db.relationship('User', backref=db.backref('payments', lazy=True))

class Movie(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    release_year = db.Column(db.Integer, nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    rating = db.Column(db.String(10), nullable=False)
    poster_url = db.Column(db.String(200), nullable=False)
    video_url = db.Column(db.String(200), nullable=False)
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    
    category = db.relationship('Category', backref=db.backref('movies', lazy=True))
    watch_history = db.relationship('WatchHistory', backref='movie', lazy=True)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, default='')

class WatchHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)
    watch_date = db.Column(db.DateTime, default=datetime.utcnow)
    watch_duration = db.Column(db.Integer, default=0)  # in minutes
    completed = db.Column(db.Boolean, default=False)

class EmailNotification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    movie_id = db.Column(db.Integer, db.ForeignKey('movie.id'), nullable=False)
    sent_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref=db.backref('notifications', lazy=True))
    movie = db.relationship('Movie', backref=db.backref('notifications', lazy=True))