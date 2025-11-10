# app/extensions.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager # <-- ¡NUEVO!
from flask_bcrypt import Bcrypt       # <-- ¡NUEVO!

db = SQLAlchemy()
login_manager = LoginManager() # <-- ¡NUEVO!
bcrypt = Bcrypt()              # <-- ¡NUEVO!