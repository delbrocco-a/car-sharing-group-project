from flask import Flask, request, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_admin import Admin
from flask_babel import Babel

def get_locale():
    if request.args.get('lang'):
        session['lang'] = request.args.get('lang')
    return session.get('lang', 'en')

app = Flask(__name__)
app.config.from_object('config')
app.app_context().push()
db = SQLAlchemy(app)

migrate = Migrate(app, db)

babel = Babel(app, locale_selector=get_locale)
admin = Admin(name='Admin', template_mode='bootstrap4')

from app import views, models