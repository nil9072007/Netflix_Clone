from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import LoginManager, login_user, logout_user, current_user, login_required
from werkzeug.urls import url_parse
from datetime import datetime, timedelta
import uuid
import requests
import os
from werkzeug.utils import secure_filename

# Fix for Flask-Login compatibility with newer Werkzeug versions
try:
    from werkzeug.security import safe_str_cmp
except ImportError:
    # For newer versions of Werkzeug where safe_str_cmp was removed
    def safe_str_cmp(a, b):
        return a == b

from models import db, User, Movie, Category, Payment, PaymentMethod, WatchHistory, EmailNotification
from forms import LoginForm, RegisterForm, SubscriptionForm, PaymentMethodForm, UpgradeSubscriptionForm, DowngradeSubscriptionForm, CancelSubscriptionForm, SearchForm
from admin_routes import admin_bp

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///netflixclone.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configure upload folders
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static/uploads')
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'gif', 'mp4', 'webm', 'ogg'}
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Initialize extensions
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# Register blueprints
app.register_blueprint(admin_bp)

# Currency conversion API key (replace with your actual API key)
CURRENCY_API_KEY = 'your-currency-api-key'

# Create upload directories if they don't exist
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'posters'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'videos'), exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def get_currency_conversion(from_currency, to_currency, amount):
    if from_currency == to_currency:
        return amount
    
    try:
        url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
        response = requests.get(url)
        data = response.json()
        rate = data['rates'].get(to_currency, 1)
        return round(amount * rate, 2)
    except:
        # Fallback to hardcoded rates if API fails
        conversion_rates = {
            'GBP': {'USD': 1.27, 'EUR': 1.17, 'JPY': 183.52},
            'USD': {'GBP': 0.79, 'EUR': 0.92, 'JPY': 144.68},
            'EUR': {'GBP': 0.86, 'USD': 1.09, 'JPY': 157.25},
            'JPY': {'GBP': 0.0054, 'USD': 0.0069, 'EUR': 0.0064}
        }
        rate = conversion_rates.get(from_currency, {}).get(to_currency, 1)
        return round(amount * rate, 2)

def send_receipt_email(user, payment):
    # In a real application, this would send an actual email
    # For this example, we'll just log it
    print(f"Receipt sent to {user.email} for payment of {payment.amount} {payment.currency}")
    payment.receipt_sent = True
    db.session.commit()

def send_new_movie_notification(user, movie):
    # In a real application, this would send an actual email
    # For this example, we'll just log it
    print(f"New movie notification sent to {user.email} for movie: {movie.title}")
    
    notification = EmailNotification(
        user_id=user.id,
        movie_id=movie.id,
        sent_date=datetime.now()
    )
    db.session.add(notification)
    db.session.commit()

@app.route('/')
def index():
    # Get featured movies (newest additions)
    featured_movies = Movie.query.order_by(Movie.date_added.desc()).limit(6).all()
    
    # Get categories
    categories = Category.query.all()
    
    # Get movies by category
    movies_by_category = {}
    for category in categories:
        movies_by_category[category.name] = Movie.query.filter_by(category_id=category.id).limit(6).all()
    
    search_form = SearchForm()
    return render_template('index.html', 
                          featured_movies=featured_movies,
                          categories=categories,
                          movies_by_category=movies_by_category,
                          search_form=search_form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password', 'danger')
            return redirect(url_for('login'))
        
        # Check if user can log in from this device
        device_id = request.headers.get('User-Agent')
        if user.subscription_level in [1, 2] and user.device_id and user.device_id != device_id:
            if not user.can_switch_device():
                flash('You can only switch devices once every 7 days. Please try again later.', 'danger')
                return redirect(url_for('login'))
        
        login_user(user, remember=form.remember_me.data)
        
        # Update device information
        user.update_device(device_id)
        db.session.commit()
        
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)
    
    return render_template('login.html', title='Sign In', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegisterForm()
    if form.validate_on_submit():
        # Check if username or email already exists
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already exists. Please choose a different one.', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please use a different one.', 'danger')
            return redirect(url_for('register'))
        
        user = User(
            username=form.username.data,
            email=form.email.data,
            first_name=form.first_name.data,
            last_name=form.last_name.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', title='Register', form=form)

@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/subscribe', methods=['GET', 'POST'])
@login_required
def subscribe():
    if current_user.subscription_level > 0:
        flash('You already have an active subscription.', 'info')
        return redirect(url_for('index'))
    
    form = SubscriptionForm()
    if form.validate_on_submit():
        # Convert price to selected currency
        subscription_prices = {
            1: 4.99,  # Level 1
            2: 7.99,  # Level 2
            3: 9.99   # Level 3
        }
        
        price_gbp = subscription_prices[form.subscription_level.data]
        price = get_currency_conversion('GBP', form.currency.data, price_gbp)
        
        # Create payment method
        payment_method = PaymentMethod(
            card_number=form.card_number.data[-4:],  # Store only last 4 digits for security
            expiry_date=form.expiry_date.data,
            cvv='***',  # Don't store actual CVV
            cardholder_name=form.cardholder_name.data,
            payment_type=form.payment_type.data,
            user_id=current_user.id
        )
        db.session.add(payment_method)
        db.session.flush()  # Get the ID before committing
        
        # Create payment record
        transaction_id = str(uuid.uuid4())
        payment = Payment(
            user_id=current_user.id,
            payment_method_id=payment_method.id,
            amount=price,
            currency=form.currency.data,
            payment_type='subscription',
            transaction_id=transaction_id
        )
        db.session.add(payment)
        
        # Update user subscription
        current_user.subscription_level = form.subscription_level.data
        current_user.subscription_date = datetime.now()
        current_user.last_payment_date = datetime.now()
        current_user.next_payment_date = datetime.now() + timedelta(days=30)
        current_user.payment_method_id = payment_method.id
        current_user.device_id = request.headers.get('User-Agent')
        current_user.device_switch_date = datetime.now()
        
        db.session.commit()
        
        # Send receipt
        send_receipt_email(current_user, payment)
        
        flash('Subscription successful! Welcome to CheapFlix.', 'success')
        return redirect(url_for('index'))
    
    return render_template('subscribe.html', title='Subscribe', form=form)

@app.route('/add_payment_method', methods=['GET', 'POST'])
@login_required
def add_payment_method():
    form = PaymentMethodForm()
    if form.validate_on_submit():
        payment_method = PaymentMethod(
            card_number=form.card_number.data[-4:],  # Store only last 4 digits for security
            expiry_date=form.expiry_date.data,
            cvv='***',  # Don't store actual CVV
            cardholder_name=form.cardholder_name.data,
            payment_type=form.payment_type.data,
            user_id=current_user.id
        )
        db.session.add(payment_method)
        db.session.commit()
        
        flash('Payment method added successfully!', 'success')
        return redirect(url_for('payment_methods'))
    
    return render_template('payment_methods.html', title='Payment Methods', form=form)

@app.route('/set_default_payment_method/<int:method_id>', methods=['POST'])
@login_required
def set_default_payment_method(method_id):
    payment_method = PaymentMethod.query.filter_by(id=method_id, user_id=current_user.id).first_or_404()
    current_user.payment_method_id = payment_method.id
    db.session.commit()
    flash('Default payment method updated successfully!', 'success')
    return redirect(url_for('payment_methods'))

@app.route('/upgrade_subscription', methods=['GET', 'POST'])
@login_required
def upgrade_subscription():
    if current_user.subscription_level == 0:
        flash('You need to subscribe first.', 'info')
        return redirect(url_for('subscribe'))
    
    if current_user.subscription_level == 3:
        flash('You already have the highest subscription level.', 'info')
        return redirect(url_for('index'))
    
    form = UpgradeSubscriptionForm()
    if form.validate_on_submit():
        if form.subscription_level.data <= current_user.subscription_level:
            flash('Please select a higher subscription level.', 'warning')
            return redirect(url_for('upgrade_subscription'))
        
        # Calculate price difference
        subscription_prices = {
            1: 4.99,  # Level 1
            2: 7.99,  # Level 2
            3: 9.99   # Level 3
        }
        
        current_price = subscription_prices[current_user.subscription_level]
        new_price = subscription_prices[form.subscription_level.data]
        price_difference = new_price - current_price
        
        # Convert to user's currency
        payment_method = PaymentMethod.query.get(current_user.payment_method_id)
        # Assuming user's default currency is GBP for simplicity
        price = get_currency_conversion('GBP', 'GBP', price_difference)
        
        # Create payment record
        transaction_id = str(uuid.uuid4())
        payment = Payment(
            user_id=current_user.id,
            payment_method_id=current_user.payment_method_id,
            amount=price,
            currency='GBP',
            payment_type='upgrade',
            transaction_id=transaction_id
        )
        db.session.add(payment)
        
        # Update user subscription
        current_user.subscription_level = form.subscription_level.data
        current_user.last_payment_date = datetime.now()
        
        db.session.commit()
        
        # Send receipt
        send_receipt_email(current_user, payment)
        
        flash('Subscription upgraded successfully!', 'success')
        return redirect(url_for('index'))
    
    return render_template('upgrade_subscription.html', title='Upgrade Subscription', form=form)

@app.route('/downgrade_subscription', methods=['GET', 'POST'])
@login_required
def downgrade_subscription():
    if current_user.subscription_level == 0:
        flash('You need to subscribe first.', 'info')
        return redirect(url_for('subscribe'))
    
    if current_user.subscription_level == 1:
        flash('You already have the lowest subscription level.', 'info')
        return redirect(url_for('index'))
    
    form = DowngradeSubscriptionForm()
    if form.validate_on_submit():
        if form.subscription_level.data >= current_user.subscription_level:
            flash('Please select a lower subscription level.', 'warning')
            return redirect(url_for('downgrade_subscription'))
        
        # No refund for downgrade, just update the subscription level
        current_user.subscription_level = form.subscription_level.data
        
        db.session.commit()
        
        flash('Subscription downgraded successfully!', 'success')
        return redirect(url_for('index'))
    
    return render_template('downgrade_subscription.html', title='Downgrade Subscription', form=form)

@app.route('/cancel_subscription', methods=['GET', 'POST'])
@login_required
def cancel_subscription():
    if current_user.subscription_level == 0:
        flash('You do not have an active subscription.', 'info')
        return redirect(url_for('index'))
    
    form = CancelSubscriptionForm()
    if form.validate_on_submit():
        # Set cancellation date to next payment date (30 days from now)
        current_user.cancellation_date = current_user.next_payment_date
        db.session.commit()
        
        flash('Your subscription will be cancelled on {}. You can continue using the service until then.'.format(
            current_user.cancellation_date.strftime('%Y-%m-%d')), 'info')
        return redirect(url_for('index'))
    
    return render_template('cancel_subscription.html', title='Cancel Subscription', form=form)

@app.route('/movie/<int:movie_id>')
@login_required
def movie_detail(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    
    # Check if user has appropriate subscription level
    if current_user.subscription_level == 0:
        flash('You need to subscribe to watch movies.', 'warning')
        return redirect(url_for('subscribe'))
    
    # Add to watch history
    watch_record = WatchHistory.query.filter_by(
        user_id=current_user.id,
        movie_id=movie.id
    ).first()
    
    if not watch_record:
        watch_record = WatchHistory(
            user_id=current_user.id,
            movie_id=movie.id,
            watch_date=datetime.now()
        )
        db.session.add(watch_record)
        db.session.commit()
    
    # Get similar movies (same category)
    similar_movies = Movie.query.filter(
        Movie.category_id == movie.category_id,
        Movie.id != movie.id
    ).limit(6).all()
    
    search_form = SearchForm()
    return render_template('movie_detail.html', 
                          title=movie.title, 
                          movie=movie, 
                          similar_movies=similar_movies,
                          search_form=search_form)

@app.route('/watch/<int:movie_id>')
@login_required
def watch_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    
    # Check if user has appropriate subscription level
    if current_user.subscription_level == 0:
        flash('You need to subscribe to watch movies.', 'warning')
        return redirect(url_for('subscribe'))
    
    # Add to watch history
    watch_record = WatchHistory.query.filter_by(
        user_id=current_user.id,
        movie_id=movie.id
    ).first()
    
    if not watch_record:
        watch_record = WatchHistory(
            user_id=current_user.id,
            movie_id=movie.id,
            watch_date=datetime.now()
        )
        db.session.add(watch_record)
        db.session.commit()
    
    # Get similar movies (same category)
    similar_movies = Movie.query.filter(
        Movie.category_id == movie.category_id,
        Movie.id != movie.id
    ).limit(6).all()
    
    search_form = SearchForm()
    return render_template('watch_movie.html', 
                          title=movie.title, 
                          movie=movie, 
                          similar_movies=similar_movies,
                          search_form=search_form)

@app.route('/category/<int:category_id>')
def category_movies(category_id):
    category = Category.query.get_or_404(category_id)
    movies = Movie.query.filter_by(category_id=category_id).all()
    
    search_form = SearchForm()
    return render_template('category_movies.html', 
                          title=category.name,
                          category=category,
                          movies=movies,
                          search_form=search_form)

@app.route('/search')
def search():
    query = request.args.get('q', '')
    if not query:
        return redirect(url_for('index'))
    
    movies = Movie.query.filter(Movie.title.contains(query) | Movie.description.contains(query)).all()
    
    search_form = SearchForm()
    return render_template('search_results.html',
                          title='Search Results',
                          query=query,
                          movies=movies,
                          search_form=search_form)

@app.route('/profile')
@login_required
def profile():
    current_time = datetime.now()
    return render_template('profile.html', title='My Profile', current_time=current_time)

@app.route('/watch_history')
@login_required
def watch_history():
    history = WatchHistory.query.filter_by(user_id=current_user.id).order_by(WatchHistory.watch_date.desc()).all()
    categories = Category.query.all()
    search_form = SearchForm()
    return render_template('watch_history.html', title='Watch History', history=history, categories=categories, search_form=search_form)

@app.route('/payment_methods')
@login_required
def payment_methods():
    methods = current_user.payment_methods.all()
    form = PaymentMethodForm()
    return render_template('payment_methods.html', title='Payment Methods', methods=methods, form=form)

# API endpoint for currency conversion
@app.route('/api/currency_conversion')
def currency_conversion_api():
    from_currency = request.args.get('from', 'GBP')
    to_currency = request.args.get('to', 'GBP')
    amount = float(request.args.get('amount', 1))
    
    converted_amount = get_currency_conversion(from_currency, to_currency, amount)
    
    return jsonify({
        'from_currency': from_currency,
        'to_currency': to_currency,
        'original_amount': amount,
        'converted_amount': converted_amount
    })

# Create database tables and add initial data
def create_tables():
    with app.app_context():
        db.create_all()
        
        # Create default admin user if it doesn't exist
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@cheapflix.com',
                first_name='Admin',
                last_name='User',
                is_admin=True
            )
            admin.set_password('adminpassword')
            db.session.add(admin)
        
        # Create default categories if they don't exist
        default_categories = [
            {'name': 'Action', 'description': 'Action-packed movies'},
            {'name': 'Comedy', 'description': 'Funny movies'},
            {'name': 'Drama', 'description': 'Dramatic movies'},
            {'name': 'Horror', 'description': 'Scary movies'},
            {'name': 'Sci-Fi', 'description': 'Science fiction movies'},
            {'name': 'Documentary', 'description': 'Documentary films'}
        ]
        
        for cat_data in default_categories:
            if not Category.query.filter_by(name=cat_data['name']).first():
                category = Category(name=cat_data['name'], description=cat_data['description'])
                db.session.add(category)
        
        db.session.commit()

# Initialize database before first request
create_tables()

if __name__ == '__main__':
    app.run(debug=True)