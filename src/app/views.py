from flask import render_template, flash, redirect, url_for, request, jsonify
from app import app, db, admin
from flask_admin import AdminIndexView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import LoginManager, login_user, logout_user
from flask_login import login_required, current_user
from .models import User, Journey, Booking, RideRequest, Message
from .Library import get_user_id, email_user
from .forms import LoginForm, SignupForm, JourneyForm, PaymentForm, BookingFeeForm, RideRequestForm
import logging
from datetime import datetime, timedelta

DEFAULT_BOOKING_FEE = 0.5

class MyHomeView(AdminIndexView):
    @expose('/', methods=['GET', 'POST'])
    @login_required
    def index(self):
        form = BookingFeeForm()
        weekly_income, daily_income = self.calculate_weekly_income()  # Now returns tuple

        if form.validate_on_submit():
            global DEFAULT_BOOKING_FEE
            booking_fee = form.booking_fee.data
            DEFAULT_BOOKING_FEE = booking_fee
            flash('Booking fee updated successfully.', 'success')
            return redirect(url_for('admin.index'))

        return self.render('admin/index.html', form=form, 
                         weekly_income=weekly_income,
                         daily_income=daily_income)

    def calculate_weekly_income(self):
        one_week_ago = datetime.utcnow() - timedelta(days=7)
        bookings = Booking.query.filter(Booking.booking_time >= one_week_ago).all()
        
        # Calculate total weekly income
        total_income = sum(booking.cost_charged for booking in bookings)
        
        # Calculate daily income
        daily_income = {}
        for i in range(7):
            date = (datetime.utcnow() - timedelta(days=6-i)).date()
            daily_bookings = [b for b in bookings if b.booking_time.date() == date]
            daily_income[date.strftime("%a, %d %b")] = sum(b.cost_charged for b in daily_bookings)
        
        return total_income, daily_income

admin.init_app(app, index_view=MyHomeView()) 

# Can remove for final submission
logging.basicConfig(filename="log.log", encoding="utf-8", level=logging.DEBUG)

# Setup the flask-login tools
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(user_id)

@app.route("/")
def landing_page():
    if current_user.is_authenticated:
        return redirect("/home")
    return render_template("landing_page.html", title="Car Sharing System")

@app.route("/home")
@login_required
def user_page():
    return render_template("user_page.html", title="Car Sharing System")

@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        logging.info("Attempted Login")
        if check_credentials(form.email.data, form.password.data):
            user_object = User.query.get(get_user_id(form.email.data))
            login_user(user_object)
            if user_object.is_admin():
                return redirect(url_for("admin.index"))
            return redirect(url_for("user_page"))
        flash("Invalid username and password combination", "danger")
    return render_template("login.html", title="Log In", welcome_message="Log In (Returning User)", form=form, submit_message="Log In")

def check_credentials(email, password):
    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password):
        return True
    return False

def user_exists(email):
    return User.query.filter_by(email=email).first() is not None

def get_user_id(email):
    user = User.query.filter_by(email=email).first()
    return user.id if user else None

@app.route("/signup", methods=["GET", "POST"])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        logging.info("Attempted Signup")
        if user_exists(form.email.data):
            flash("That email is already in use. Please choose a different one or sign in", "danger")
        elif form.password.data != form.password_confirmation.data:
            flash("Your passwords do not match.", "danger")
        else:
            user = User(email=form.email.data)
            user.set_password(form.password.data)  # Hash the password
            db.session.add(user)
            db.session.commit()
            user_id = get_user_id(form.email.data)
            logging.info(user_id)
            user_object = User.query.get(user_id)
            logging.info(user_object)
            login_user(user_object)
            logging.info("Successfully Signed in user: " + form.email.data)
            return redirect(url_for("user_page"))
    return render_template("signup.html", title="Sign Up", welcome_message="Sign Up (New User)", form=form, submit_message="Sign Up")

@app.route("/quit")
@login_required
def quit():
    logout_user()
    return redirect("/")

@app.route("/consumer", methods=["GET", "POST"])
@login_required
def consumer_page():
    # Get search values for origin, destination, date, and time if provided
    origin_query = request.form.get('origin_search') if request.method == 'POST' else None
    destination_query = request.form.get('destination_search') if request.method == 'POST' else None
    date_query = request.form.get('date_search') if request.method == 'POST' else None
    time_query = request.form.get('time_search') if request.method == 'POST' else None
    request_form = RideRequestForm()

    if request_form.validate_on_submit():
        # Save the ride request to the database
        new_request = RideRequest(
            user_id=current_user.id,
            origin=request_form.origin.data,
            destination=request_form.destination.data,
            date_time=request_form.date_time.data,
            seats_needed=request_form.seats_needed.data,
            status='pending'
        )
        db.session.add(new_request)
        db.session.commit()
        flash("Ride request submitted!", "success")
        return redirect(url_for('consumer_page'))

    # Process date and time together
    date_time_query = None
    date_query_str = date_query
    if date_query and time_query:
        # Combine date and time into a full datetime string
        date_time_query = f"{date_query} {time_query}"
        date_time_obj = datetime.strptime(date_time_query, "%Y-%m-%d %H:%M")
        date_query = date_time_obj.strftime("%d-%m-%Y")
        time_query = date_time_obj.strftime("%H:%M")
    elif date_query and not time_query:
        # If only date is provided, use the date, and ignore time
        date_time_obj = datetime.strptime(date_query, "%Y-%m-%d")
        date_query = date_time_obj.strftime("%d-%m-%Y")
        time_query = None
    elif time_query and not date_query:
        # If only time is provided, use the current date with the provided time
        date_today = datetime.today().date()
        date_time_query = f"{date_today} {time_query}"
        date_time_obj = datetime.strptime(date_time_query, "%Y-%m-%d %H:%M")
        date_query = date_time_obj.strftime("%d-%m-%Y")
        time_query = date_time_obj.strftime("%H:%M")
    else:
        date_query, time_query = None, None

    # Get the user's booked rides
    bookings = Booking.query.filter_by(user_id=current_user.id).all()
    user_rides = []
    for booking in bookings:
        journey = Journey.query.get(booking.journey_id)
        if journey:
            user_rides.append({
                "id": journey.id,
                "booking_id": booking.id,
                "origin": journey.origin,
                "destination": journey.destination,
                "date_time": journey.date_time.strftime("%d-%m-%Y, %H:%M"),
                "cost": journey.cost,
                "available_seats": journey.available_seats,
                "status": journey.status,
                "rating": booking.user_rating,
                "driver_id": journey.creator_id
            })

    available_rides = Journey.query.filter(Journey.available_seats > 0).all()

    if origin_query:
        user_rides = [ride for ride in user_rides if origin_query.lower() in ride["origin"].lower()]
        available_rides = [ride for ride in available_rides if origin_query.lower() in ride.origin.lower()]

    if destination_query:
        user_rides = [ride for ride in user_rides if destination_query.lower() in ride["destination"].lower()]
        available_rides = [ride for ride in available_rides if destination_query.lower() in ride.destination.lower()]

    if date_query:
        user_rides = [ride for ride in user_rides if date_query in ride["date_time"]]
        available_rides = [ride for ride in available_rides if date_query in ride.date_time.strftime("%d-%m-%Y, %H:%M")]

    if time_query:
        user_rides = [ride for ride in user_rides if time_query in ride["date_time"].split(",")[1].strip()]
        available_rides = [ride for ride in available_rides if time_query in ride.date_time.strftime("%d-%m-%Y, %H:%M").split(",")[1].strip()]

    no_results_found = not user_rides and not available_rides

    return render_template('consumer_page.html', 
                           request_form=request_form,
                           user_rides=user_rides, 
                           available_rides=available_rides, 
                           origin_query=origin_query, 
                           destination_query=destination_query, 
                           date_query=date_query_str, 
                           time_query=time_query,
                           no_results_found=no_results_found)

@app.route("/book_ride/<int:ride_id>", methods=["POST"])
@login_required
def book_ride(ride_id):
    ride = Journey.query.get_or_404(ride_id)

    if ride.available_seats < 1:
        flash("No available seats for this ride.")
        return redirect(url_for("consumer_page"))
    
    new_booking = Booking(user_id=current_user.id, journey_id=ride.id, cost_charged=ride.cost)
    db.session.add(new_booking)
    ride.available_seats -= 1
    db.session.commit()

    flash ("Your ride has been booked")
    return redirect(url_for("consumer_page"))

@app.route("/cancel_ride/<int:booking_id>", methods=["POST"])
@login_required
def cancel_ride(booking_id):
    booking = Booking.query.get_or_404(booking_id)

    if booking.user_id != current_user.id:
        flash("You can only cancel your personal bookings")
        return redirect(url_for("consumer_page"))
    
    journey = Journey.query.get(booking.journey_id)
    if not journey:
        flash("This journey has not been found.", "danger")
        return redirect(url_for("consumer_page"))

    current_time = datetime.utcnow()
    time_difference = journey.date_time - current_time

    if time_difference > timedelta(minutes=15):
        refund_amount = booking.cost_charged
    else:
        charge_amount = booking.cost_charged * 0.75

    journey.available_seats += 1
    db.session.delete(booking)
    db.session.commit()

    return redirect(url_for("consumer_page"))

@app.route("/rate_ride/<int:booking_id>", methods=["POST"])
@login_required
def rate_ride(booking_id):
    booking = Booking.query.get(booking_id)

    if booking is None:
        flash("Booking not found", "danger")
        return redirect(url_for("consumer_page"))

    # Ensure the ride is completed before allowing a rating
    if booking.journey.status != "completed":
        flash("You can only rate completed rides", "danger")
        return redirect(url_for("consumer_page"))

    # Ensure the user is the passenger for this booking
    if booking.user_id != current_user.id:
        flash("You are not authorized to rate this ride", "danger")
        return redirect(url_for("consumer_page"))

    # Get the rating value from the form submission
    rating = request.form.get("rating")

    if not rating:
        flash("Please select a rating", "warning")
        return redirect(url_for("consumer_page"))

    try:
        rating = int(rating)
        if rating < 1 or rating > 5:
            flash("Rating must be between 1 and 5", "warning")
            return redirect(url_for("consumer_page"))
    except ValueError:
        flash("Invalid rating value", "warning")
        return redirect(url_for("consumer_page"))

    booking.user_rating = rating
    db.session.commit()

    flash("Thank you for your rating!", "success")
    return redirect(url_for("consumer_page"))

@app.route("/driver", methods=["GET", "POST"])
@app.route("/driver/<int:ride_id>", methods=["GET", "POST"])
@login_required
def driver_page(ride_id=None):
    ride = Journey.query.get(ride_id) if ride_id else None
    if ride and ride.creator_id != current_user.id:
        flash("You are not authorized to edit this ride.", "danger")
        return redirect(url_for("driver_page"))

    form = JourneyForm(obj=ride)

    if form.validate_on_submit():
        if ride:
            ride.origin = form.origin.data
            ride.destination = form.destination.data
            ride.date_time = form.date_time.data
            ride.cost = form.cost.data
            ride.available_seats = form.available_seats.data
            flash("Ride updated successfully", "success")
        else:
            new_ride = Journey(
                origin=form.origin.data,
                destination=form.destination.data,
                date_time=form.date_time.data,
                cost=form.cost.data,
                available_seats=form.available_seats.data,
                creator_id=current_user.id,
                status="active"
            )
            db.session.add(new_ride)
            flash("Ride posted successfully!", "success")
        db.session.commit()
        return redirect(url_for("driver_page"))

    rides = Journey.query.filter_by(creator_id=current_user.id).all()

    pending_requests = RideRequest.query.filter_by(status='pending').all()

    one_week_ago = datetime.utcnow() - timedelta(days=7)
    bookings = Booking.query.join(Journey).filter(
        Journey.creator_id == current_user.id,
        Booking.booking_time >= one_week_ago
    ).all()
    
    # Calculate both weekly total and daily breakdown
    daily_income = {}
    for i in range(7):
        date = (datetime.utcnow() - timedelta(days=6-i)).date()
        daily_bookings = [b for b in bookings if b.booking_time.date() == date]
        daily_income[date.strftime("%a, %d %b")] = sum(
            b.cost_charged * (100 - DEFAULT_BOOKING_FEE) / 100
            for b in daily_bookings
        )

    weekly_income = sum(
        b.cost_charged * (100 - DEFAULT_BOOKING_FEE) / 100
        for b in bookings
    ) if bookings else 0.0

    for ride in rides:
        ride_bookings = Booking.query.filter_by(journey_id=ride.id).all()
        total_rating = sum(booking.user_rating for booking in ride_bookings if booking.user_rating is not None)
        num_ratings = len([booking for booking in ride_bookings if booking.user_rating is not None])
        avg_rating = total_rating / num_ratings if num_ratings > 0 else None
        ride.avg_rating = avg_rating
    db.session.commit()

    return render_template("driver_page.html", form=form, rides=rides, editing=bool(ride), ride=ride, weekly_income=weekly_income, daily_income=daily_income, pending_requests=pending_requests)


@app.route('/complete_ride/<int:ride_id>', methods=['POST'])
@login_required
def complete_ride(ride_id):
    ride = Journey.query.get_or_404(ride_id)

    if ride.creator_id != current_user.id:
        flash("You can only mark your own rides as complete!", "danger")
        return redirect(url_for('driver_page'))

    ride.status = 'completed'
    db.session.commit()
    flash("Ride marked as complete!", "success")

    return redirect(url_for('driver_page'))

@app.route('/driver_cancel_ride/<int:ride_id>', methods=['POST'])
@login_required
def driver_cancel_ride(ride_id):
    ride = Journey.query.get_or_404(ride_id)

    if ride.creator_id != current_user.id:
        flash("You can only cancel your own rides.", "danger")
        return redirect(url_for('driver_page'))

    if ride.bookings:
        flash("Cannot cancel ride that has bookings.", "warning")
        return redirect(url_for('driver_page'))

    db.session.delete(ride)
    db.session.commit()
    flash("Ride cancelled successfully.", "info")
    return redirect(url_for('driver_page'))


@app.route('/payment/<int:ride_id>', methods=['GET', 'POST'])
@login_required
def payment(ride_id):
    ride = Journey.query.get_or_404(ride_id)
    # Use current_user to pre-populate the form
    form = PaymentForm(obj=current_user)

    if form.validate_on_submit():
        if 'save_card' in request.form:
            # Update the user's saved card details
            current_user.card_number = form.card_number.data
            current_user.expiry_date = form.expiry_date.data
            current_user.cvv = form.cvv.data
            db.session.commit()
            flash('Card details saved for future purchases.', 'success')
        recent_bookings = 0
        for booking in Booking.query.all():
            if booking.user_id == current_user.id and ((booking.booking_time - datetime.now()).days < 7):
                recent_bookings += 1
        logging.info(recent_bookings)
        if recent_bookings >= 4:
            ride.cost = ride.cost * 0.8
        new_booking = Booking(user_id=current_user.id, journey_id=ride.id, cost_charged=ride.cost)
        db.session.add(new_booking)
        ride.available_seats -= 1
        db.session.commit()
        flash('Payment successful and booking completed!', 'success')
        email_status = email_user(current_user.email, new_booking)
        logging.info(email_status)
        if email_status:
            flash("Email Confirmation Sent")
        else:
            flash("Failed to send email confirmation - is your email address valid?")
        
        return redirect(url_for('consumer_page'))
    
    ## Replace payment with the discount
    recent_bookings = 0
    for booking in Booking.query.all():
        if booking.user_id == current_user.id and ((booking.booking_time - datetime.now()).days < 7):
            recent_bookings += 1
    logging.info(recent_bookings)
    if recent_bookings >= 4:
        ride.cost = ride.cost * 0.8
        flash("Multiple booking discount applied - thank you for using the service regulary")
    return render_template('payment_page.html', form=form, ride=ride)

@app.route('/request_ride', methods=['GET', 'POST'])
@login_required
def request_ride():
    form = RideRequestForm()
    if form.validate_on_submit():
        request_ = RideRequest(
            origin=form.origin.data,
            destination=form.destination.data,
            date_time=form.date_time.data,
            requester_id=current_user.id
        )
        db.session.add(request_)
        db.session.commit()
        flash("Ride request submitted!", "success")
        return redirect(url_for('consumer_page'))
    
    return render_template('request_ride.html', form=form)

@app.route('/ride_requests')
@login_required
def ride_requests():

    requests = RideRequest.query.filter_by(status='pending').all()
    return render_template('ride_requests.html', requests=requests)

@app.route('/accept_request/<int:request_id>', methods=['POST'])
@login_required
def accept_request(request_id):
    ride_request = RideRequest.query.get_or_404(request_id)

    try:
        cost = float(request.form.get('cost'))
    except (TypeError, ValueError):
        flash("Invalid cost provided.", "danger")
        return redirect(url_for('driver_page'))

    ride_request.status = 'accepted'

    new_journey = Journey(
        origin=ride_request.origin,
        destination=ride_request.destination,
        date_time=ride_request.date_time,
        available_seats=ride_request.seats_needed,
        cost=cost,
        creator_id=current_user.id,
        status="active"
    )

    db.session.add(new_journey)
    db.session.commit()

    flash("Ride request accepted and posted as a journey!", "success")
    return redirect(url_for('driver_page'))

@app.route('/chat/<int:ride_id>', methods=['GET', 'POST'])
@login_required
def chat(ride_id):
    ride = Journey.query.get_or_404(ride_id)
    if request.method == 'POST':
        content = request.form.get('content')
        if content:
            msg = Message(sender_id=current_user.id, receiver_id=ride.creator_id, content=content, journey_id=ride_id)
            db.session.add(msg)
            db.session.commit()
            flash("Message sent!", "success")
        return redirect(url_for('chat', ride_id=ride_id))

    # Retrieve messages specific to this journey
    messages = Message.query.filter_by(journey_id=ride_id).order_by(Message.timestamp).all()
    return render_template('chat.html', messages=messages, ride=ride)