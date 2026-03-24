from app import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class User(UserMixin, db.Model):
    
    # Represents a site user, the role determines what view a user receives. Can be admin or user.
    # When a admin logs in they will be taken to a seperate page.
    # We will have to insert sample admin log in into the db ourselves
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(300), nullable=False) # Hashed password
    role = db.Column(db.String(20), default='user')  # user or admin
    card_number = db.Column(db.String(16), nullable=True)
    expiry_date = db.Column(db.String(4), nullable=True)
    cvv = db.Column(db.String(3), nullable=True)

    # Relationship: a user can create multiple journeys
    journeys = db.relationship('Journey', backref='creator', lazy=True)
    # Relationship: a user can have multiple bookings
    bookings = db.relationship('Booking', backref='passenger', lazy=True)
    
    authenticated = False

    def __repr__(self):
        return f"<User {self.email}, role={self.role}>"

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def is_admin(self):
        return self.role == 'admin'

    def is_authenticated(self):
        return self.is_authenticated
    
    def is_active(self):
        # Used to tell if a user is still active or not
        # Not used, but essential for flask-login
        return True
    
    def is_anonymous(self):
        # Returns if a user is anonymous (can be used without being logged in)
        # Not used, but again required for flask-login
        return False

class Journey(db.Model):
    # The journey/ride created by a user (driver).

    __tablename__ = 'journeys'

    id = db.Column(db.Integer, primary_key=True)
    origin = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    date_time = db.Column(db.DateTime, default=datetime.utcnow)
    cost = db.Column(db.Float, default=0.0)
    available_seats = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), default='active')  # active, cancelled, completed
    avg_rating = db.Column(db.Float, nullable=True)

    # The user who created/offers this journey
    creator_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Relationship: a journey can have multiple bookings
    bookings = db.relationship('Booking', backref='journey', lazy=True)

    def __repr__(self):
        return f"<Journey {self.id} from {self.origin} to {self.destination}>"


class Booking(db.Model):
    # Links a user, as passenger, to a journey.
    
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    booking_time = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='booked')  # booked, cancelled, unbooked
    cost_charged = db.Column(db.Float, nullable=True)

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    journey_id = db.Column(db.Integer, db.ForeignKey('journeys.id'), nullable=False)
    user_rating = db.Column(db.Integer, nullable=True)

    def __repr__(self):
        return f"<Booking {self.id}: Journey {self.journey_id} for User {self.user_id}>"

class RideRequest(db.Model):
    __tablename__ = 'ride_requests'
    id = db.Column(db.Integer, primary_key=True)
    origin = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    date_time = db.Column(db.DateTime, nullable=False)
    seats_needed = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='pending')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    user = db.relationship('User', backref='ride_requests')

    def __repr__(self):
        return f"<RideRequest {self.id}: {self.origin} to {self.destination}>"

class Message(db.Model):
    __tablename__ = 'messages'
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    journey_id = db.Column(db.Integer, db.ForeignKey('journeys.id'), nullable=True)  # Link to specific journey
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    receiver = db.relationship('User', foreign_keys=[receiver_id], backref='received_messages')
    journey = db.relationship('Journey', backref='messages', lazy=True)