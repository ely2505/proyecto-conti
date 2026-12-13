
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# Conexión con la base de datos
db = SQLAlchemy()

# Protección contra ataques CSRF
csrf = CSRFProtect()
