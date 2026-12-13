from extensions import db

# Tabla de usuarios del sistema
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    rol = db.Column(db.String(20), default='cocina', nullable=False)


# Tabla de raciones del comedor
class Racion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.String(50), nullable=False)
    plato = db.Column(db.String(100), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    beneficiarios = db.Column(db.Integer, nullable=False)