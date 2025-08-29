from app import app, db
from models import User, Movie, Category, PaymentMethod
from datetime import datetime

def init_db():
    with app.app_context():
        # Create all tables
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
        
        # Add sample movies if they don't exist
        if Movie.query.count() == 0:
            action_category = Category.query.filter_by(name='Action').first()
            comedy_category = Category.query.filter_by(name='Comedy').first()
            drama_category = Category.query.filter_by(name='Drama').first()
            
            sample_movies = [
                {
                    'title': 'Explosive Justice',
                    'description': 'A former special forces operative seeks vengeance after his family is killed in a terrorist attack.',
                    'release_year': 2023,
                    'duration': 128,
                    'rating': 'R',
                    'poster_url': 'https://images.unsplash.com/photo-1489599904447-b47de73b2377?ixlib=rb-1.2.1&auto=format&fit=crop&w=500&q=80',
                    'video_url': '/static/videos/sample1.mp4',
                    'category': action_category
                },
                {
                    'title': 'Laugh Out Loud',
                    'description': 'A struggling comedian gets the chance of a lifetime to perform on the biggest stage in comedy.',
                    'release_year': 2022,
                    'duration': 105,
                    'rating': 'PG-13',
                    'poster_url': 'https://images.unsplash.com/photo-1536440136628-849c177e76a1?ixlib=rb-1.2.1&auto=format&fit=crop&w=500&q=80',
                    'video_url': '/static/videos/sample2.mp4',
                    'category': comedy_category
                },
                {
                    'title': 'Heartstrings',
                    'description': 'A touching story of love, loss, and redemption in a small town.',
                    'release_year': 2021,
                    'duration': 142,
                    'rating': 'PG',
                    'poster_url': 'https://images.unsplash.com/photo-1518676590629-3dcbd9c5a5c9?ixlib=rb-1.2.1&auto=format&fit=crop&w=500&q=80',
                    'video_url': '/static/videos/sample3.mp4',
                    'category': drama_category
                }
            ]
            
            for movie_data in sample_movies:
                movie = Movie(
                    title=movie_data['title'],
                    description=movie_data['description'],
                    release_year=movie_data['release_year'],
                    duration=movie_data['duration'],
                    rating=movie_data['rating'],
                    poster_url=movie_data['poster_url'],
                    video_url=movie_data['video_url'],
                    category_id=movie_data['category'].id
                )
                db.session.add(movie)
            
            db.session.commit()
        
        print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()