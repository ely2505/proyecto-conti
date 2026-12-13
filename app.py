
import os

from flask import Flask
from werkzeug.security import generate_password_hash

from extensions import db, csrf 
from models import Usuario
from routes import registrar_rutas


# Crear la aplicación Flask
app = Flask(__name__)


# CONFIGURACIÓN DE SEGURIDAD

# En desarrollo genera una clave aleatoria.
# En producción se debe configurar SECRET_KEY como variable de entorno.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)

# Configuración de la base de datos
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///comedor.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Protección de las cookies de sesión
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Activar únicamente cuando la aplicación use HTTPS
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("FLASK_HTTPS") == "1"
)

# Conectar la base de datos
db.init_app(app)
csrf.init_app(app)

# Registrar las rutas
registrar_rutas(app)


# Crear tablas y usuarios iniciales
with app.app_context():
    db.create_all()

    if not Usuario.query.filter_by(username="admin").first():
        usuario_admin = Usuario(
            username="admin",
            password=generate_password_hash("admin123"),
            rol="admin"
        )
        db.session.add(usuario_admin)

    if not Usuario.query.filter_by(username="cocina").first():
        usuario_cocina = Usuario(
            username="cocina",
            password=generate_password_hash("cocina123"),
            rol="cocina"
        )
        db.session.add(usuario_cocina)

    db.session.commit()


# Iniciar el servidor
if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )

