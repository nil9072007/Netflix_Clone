from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import os
from werkzeug.utils import secure_filename
from models import db, User, Movie, Category, Payment, PaymentMethod, WatchHistory
from forms import MovieForm, CategoryForm
import calendar

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('You need to be an admin to access this page.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@admin_bp.route('/')
@login_required
@admin_required
def dashboard():
    # Get user counts
    total_users = User.query.count()
    active_users = User.query.filter(User.subscription_level > 0).count()
    
    # Get subscription counts
    level1_count = User.query.filter_by(subscription_level=1).count()
    level2_count = User.query.filter_by(subscription_level=2).count()
    level3_count = User.query.filter_by(subscription_level=3).count()
    
    # Get revenue data for the current month
    now = datetime.now()
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    monthly_payments = Payment.query.filter(
        Payment.payment_date >= current_month_start
    ).all()
    
    monthly_revenue = sum(payment.amount for payment in monthly_payments)
    
    # Get revenue data for the past 12 months
    revenue_data = []
    for i in range(12):
        month_start = (now.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        month_payments = Payment.query.filter(
            Payment.payment_date >= month_start,
            Payment.payment_date <= month_end
        ).all()
        
        month_revenue = sum(payment.amount for payment in month_payments)
        month_name = calendar.month_name[month_start.month]
        
        revenue_data.append({
            'month': f"{month_name} {month_start.year}",
            'revenue': month_revenue
        })
    
    revenue_data.reverse()  # Show oldest to newest
    
    # Get recent payments
    recent_payments = Payment.query.order_by(Payment.payment_date.desc()).limit(10).all()
    
    # Get new registrations in the last 30 days
    thirty_days_ago = now - timedelta(days=30)
    new_registrations = User.query.filter(User.subscription_date >= thirty_days_ago).count()
    
    # Get cancellation requests
    cancellation_requests = User.query.filter(
        User.cancellation_date.isnot(None),
        User.cancellation_date >= now
    ).count()
    
    return render_template('admin/dashboard.html',
                          title='Admin Dashboard',
                          total_users=total_users,
                          active_users=active_users,
                          level1_count=level1_count,
                          level2_count=level2_count,
                          level3_count=level3_count,
                          monthly_revenue=monthly_revenue,
                          revenue_data=revenue_data,
                          recent_payments=recent_payments,
                          new_registrations=new_registrations,
                          cancellation_requests=cancellation_requests)



@admin_bp.route('/movies')
@login_required
@admin_required
def movies():
    page = request.args.get('page', 1, type=int)
    movies = Movie.query.paginate(page=page, per_page=10, error_out=False)
    return render_template('admin/movies.html', title='Manage Movies', movies=movies)

@admin_bp.route('/movies/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_movie():
    form = MovieForm()
    if form.validate_on_submit():
        # Handle file uploads
        poster_filename = None
        video_filename = None
        
        if form.poster_file.data:
            poster_file = form.poster_file.data
            poster_filename = secure_filename(poster_file.filename)
            poster_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], 'posters', poster_filename))
        
        if form.video_file.data:
            video_file = form.video_file.data
            video_filename = secure_filename(video_file.filename)
            video_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], 'videos', video_filename))
        
        # Use uploaded file paths if available, otherwise use URLs
        poster_url = form.poster_url.data if form.poster_url.data else (f"/static/uploads/posters/{poster_filename}" if poster_filename else "")
        video_url = form.video_url.data if form.video_url.data else (f"/static/uploads/videos/{video_filename}" if video_filename else "")
        
        movie = Movie(
            title=form.title.data,
            description=form.description.data,
            release_year=form.release_year.data,
            duration=form.duration.data,
            rating=form.rating.data,
            poster_url=poster_url,
            video_url=video_url,
            category_id=form.category_id.data
        )
        db.session.add(movie)
        db.session.commit()
        
        # Send notifications to all users about the new movie
        users = User.query.filter(User.subscription_level > 0).all()
        for user in users:
            send_new_movie_notification(user, movie)
        
        flash('Movie added successfully!', 'success')
        return redirect(url_for('admin.movies'))
    
    return render_template('admin/add_movie.html', title='Add Movie', form=form)


@admin_bp.route('/movies/edit/<int:movie_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    form = MovieForm(obj=movie)
    
    if form.validate_on_submit():
        # Handle file uploads
        poster_filename = None
        video_filename = None
        
        if form.poster_file.data:
            poster_file = form.poster_file.data
            poster_filename = secure_filename(poster_file.filename)
            poster_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], 'posters', poster_filename))
        
        if form.video_file.data:
            video_file = form.video_file.data
            video_filename = secure_filename(video_file.filename)
            video_file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], 'videos', video_filename))
        
        # Update fields
        movie.title = form.title.data
        movie.description = form.description.data
        movie.release_year = form.release_year.data
        movie.duration = form.duration.data
        movie.rating = form.rating.data
        
        # Update poster URL if new file uploaded or URL provided
        if poster_filename:
            movie.poster_url = f"/static/uploads/posters/{poster_filename}"
        elif form.poster_url.data:
            movie.poster_url = form.poster_url.data
        
        # Update video URL if new file uploaded or URL provided
        if video_filename:
            movie.video_url = f"/static/uploads/videos/{video_filename}"
        elif form.video_url.data:
            movie.video_url = form.video_url.data
        
        movie.category_id = form.category_id.data
        
        db.session.commit()
        flash('Movie updated successfully!', 'success')
        return redirect(url_for('admin.movies'))
    
    return render_template('admin/edit_movie.html', title='Edit Movie', form=form, movie=movie)


@admin_bp.route('/movies/delete/<int:movie_id>', methods=['POST'])
@login_required
@admin_required
def delete_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    db.session.delete(movie)
    db.session.commit()
    flash('Movie deleted successfully!', 'success')
    return redirect(url_for('admin.movies'))

@admin_bp.route('/categories')
@login_required
@admin_required
def categories():
    categories = Category.query.all()
    return render_template('admin/categories.html', title='Manage Categories', categories=categories)

@admin_bp.route('/categories/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_category():
    form = CategoryForm()
    if form.validate_on_submit():
        category = Category(
            name=form.name.data,
            description=form.description.data
        )
        db.session.add(category)
        db.session.commit()
        flash('Category added successfully!', 'success')
        return redirect(url_for('admin.categories'))
    
    return render_template('admin/add_category.html', title='Add Category', form=form)

@admin_bp.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_category(category_id):
    category = Category.query.get_or_404(category_id)
    form = CategoryForm(obj=category)
    
    if form.validate_on_submit():
        category.name = form.name.data
        category.description = form.description.data
        
        db.session.commit()
        flash('Category updated successfully!', 'success')
        return redirect(url_for('admin.categories'))
    
    return render_template('admin/edit_category.html', title='Edit Category', form=form, category=category)

@admin_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@login_required
@admin_required
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)
    
    # Check if there are movies in this category
    if category.movies:
        flash('Cannot delete category with associated movies. Please move or delete the movies first.', 'danger')
        return redirect(url_for('admin.categories'))
    
    db.session.delete(category)
    db.session.commit()
    flash('Category deleted successfully!', 'success')
    return redirect(url_for('admin.categories'))

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    users = User.query.paginate(page=page, per_page=10, error_out=False)
    return render_template('admin/users.html', title='Manage Users', users=users)

@admin_bp.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.first_name = request.form.get('first_name')
        user.last_name = request.form.get('last_name')
        user.email = request.form.get('email')
        user.subscription_level = int(request.form.get('subscription_level', 0))
        
        db.session.commit()
        flash('User updated successfully!', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('admin/edit_user.html', title='Edit User', user=user)

@admin_bp.route('/payments')
@login_required
@admin_required
def payments():
    page = request.args.get('page', 1, type=int)
    payments = Payment.query.order_by(Payment.payment_date.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template('admin/payments.html', title='Payment History', payments=payments)

@admin_bp.route('/reports')
@login_required
@admin_required
def reports():
    # Get subscription distribution
    subscription_counts = {
        'Level 1': User.query.filter_by(subscription_level=1).count(),
        'Level 2': User.query.filter_by(subscription_level=2).count(),
        'Level 3': User.query.filter_by(subscription_level=3).count(),
        'Inactive': User.query.filter_by(subscription_level=0).count()
    }
    
    # Get monthly revenue for the current year
    now = datetime.now()
    monthly_revenue = []
    
    for month in range(1, 13):
        month_start = now.replace(month=month, day=1, hour=0, minute=0, second=0, microsecond=0)
        if month == 12:
            month_end = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = now.replace(month=month + 1, day=1) - timedelta(days=1)
        
        month_payments = Payment.query.filter(
            Payment.payment_date >= month_start,
            Payment.payment_date <= month_end
        ).all()
        
        month_revenue = sum(payment.amount for payment in month_payments)
        month_name = calendar.month_name[month]
        
        monthly_revenue.append({
            'month': month_name,
            'revenue': month_revenue
        })
    
    # Get user growth
    user_growth = []
    for i in range(12):
        month_start = (now.replace(day=1) - timedelta(days=i*30)).replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        new_users = User.query.filter(
            User.subscription_date >= month_start,
            User.subscription_date <= month_end
        ).count()
        
        month_name = calendar.month_name[month_start.month]
        
        user_growth.append({
            'month': f"{month_name} {month_start.year}",
            'new_users': new_users
        })
    
    user_growth.reverse()  # Show oldest to newest
    
    return render_template('admin/reports.html',
                          title='Reports',
                          subscription_counts=subscription_counts,
                          monthly_revenue=monthly_revenue,
                          user_growth=user_growth)

# Helper function to send new movie notifications
def send_new_movie_notification(user, movie):
    # In a real application, this would send an actual email
    # For this example, we'll just log it
    print(f"New movie notification sent to {user.email} for movie: {movie.title}")
    
    from models import EmailNotification
    notification = EmailNotification(
        user_id=user.id,
        movie_id=movie.id,
        sent_date=datetime.now()
    )
    db.session.add(notification)
    db.session.commit()