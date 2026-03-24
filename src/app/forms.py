from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, IntegerField, FloatField, DateTimeField, SelectField
from wtforms.validators import  Length, DataRequired, Email, EqualTo, NumberRange


class LoginForm(FlaskForm):
    email = StringField("Username", validators=[DataRequired(), Length(min=1, max=99)])
    password = StringField("Password", validators=[DataRequired(), Length(min=6, max=199)])

class SignupForm(LoginForm):
    password_confirmation = StringField("Password Confirmation",validators=[DataRequired(), Length(min=6, max=199)])

class JourneyForm(FlaskForm):
    origin = StringField('Pick-up Location', validators=[DataRequired()])
    destination = StringField('Destination', validators=[DataRequired()])
    date_time = DateTimeField('Ride Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    cost = FloatField('Charge for Ride (£)', validators=[DataRequired(), NumberRange(min=0)])
    available_seats = IntegerField('Available Seats', validators=[DataRequired(), NumberRange(min=1)])
    submit = SubmitField('Post Ride')

class PaymentForm(FlaskForm):
    card_number = StringField('Card Number', validators=[DataRequired(), Length(min=16, max=16)])
    expiry_date = StringField('Expiry Date', validators=[DataRequired(), Length(min=4, max=4)])
    cvv = StringField('CVV', validators=[DataRequired(), Length(min=3, max=3)])
    submit = SubmitField('Pay Now')

class BookingFeeForm(FlaskForm):
    booking_fee = FloatField('Booking Fee (%)', validators=[DataRequired(), NumberRange(min=0, max=100)])
    submit = SubmitField('Update Fee')

class RatingForm(FlaskForm):
    rating = SelectField(
        "Rate the ride (1-5)",
        choices=[("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5")],
        validators=[DataRequired()]
    )
    submit = SubmitField("Submit Rating")

class RideRequestForm(FlaskForm):
    origin = StringField('Origin', validators=[DataRequired()])
    destination = StringField('Destination', validators=[DataRequired()])
    date_time = DateTimeField('Date & Time', format='%Y-%m-%dT%H:%M', validators=[DataRequired()])
    seats_needed = IntegerField('Seats Needed', validators=[DataRequired(), NumberRange(min=1)])
    submit = SubmitField('Request Ride')
