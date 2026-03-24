## Some Library functions which may be used throughout multiple files

## Feel free to move over to views.py if the multiple-file system is too frustrating to navigate.
from .models import User, Booking
import hashlib
import smtplib, ssl, logging

logging.basicConfig(filename="log.log", encoding="utf-8", level=logging.DEBUG)

def get_user_id(email):
    for user in User.query.all():
        if user.email.upper() == email.upper():
            return user.id

def hash_data(data):
    hasher = hashlib.new("sha256")
    hasher.update(data.encode())
    return hasher.hexdigest()

def email_user(to_email, booking: Booking):
    try:
        logging.info("Attempting Email to: "+to_email)
        name = to_email.split("@")[0]
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login("leedsteam44@gmail.com","tzlqnjkyhykrzcwo")
        logging.info("Logged in to email account")
        msg = """\
Subject: Booking Confirmation

Dear """+name+""",

Thank you for making a car sharing booking. Here are the details:

Date: """+str(booking.booking_time.strftime("%d/%m/%y"))+"""
Time: """+str(booking.booking_time.strftime("%h:%m"))+"""
Fee Paid: """+str(booking.cost_charged)+ """ GBP
Status: """+str(booking.status)+"""

Thank you for using our service,

Team 44"""
        server.sendmail("leedsteam44@gmail.com",to_email, msg)
        logging.info("Mail Sent to "+to_email)
        return True
    except Exception as e:
        logging.error(e)
        return False