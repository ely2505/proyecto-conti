
from datetime import date
from functools import wraps

from flask import (
    render_template, request, redirect,
    url_for, session, flash, abort
)
from sqlalchemy import or_, func
from werkzeug.security import check_password_hash

from extensions import db
from models import Usuario, Racion


# Verificar que el usuario haya iniciado sesión
def login_required(funcion):
    @wraps(funcion)
    def wrapper(*args, **kwargs):
        usuario_id = session.get("usuario_id")

        if not usuario_id:
            session.clear()
            return redirect(url_for("login"))

        # Comprobar que el usuario todavía existe
        usuario = db.session.get(Usuario, usuario_id)

        if usuario is None:
            session.clear()
            return redirect(url_for("login"))

        # Actualizar los datos del usuario en la sesión
        session["username"] = usuario.username
        session["rol"] = usuario.rol

        return funcion(*args, **kwargs)

    return wrapper


# Verificar que el usuario sea administrador
def admin_required(funcion):
    @wraps(funcion)
    def wrapper(*args, **kwargs):
        if session.get("rol") != "admin":
            abort(403)

        return funcion(*args, **kwargs)

    return wrapper


# Validar los datos de una ración
def validar_racion(datos):
    fecha = datos.get("fecha", "").strip()
    plato = datos.get("plato", "").strip()

    try:
        date.fromisoformat(fecha)
    except (ValueError, TypeError):
        return None, "Selecciona una fecha válida."

    if not plato or len(plato) > 100:
        return None, "Ingresa un nombre de plato válido."

    try:
        cantidad = int(datos.get("cantidad", ""))
        beneficiarios = int(datos.get("beneficiarios", ""))
    except (ValueError, TypeError):
        return None, "La cantidad y los beneficiarios deben ser números enteros."

    if cantidad <= 0 or beneficiarios <= 0:
        return None, "Las cantidades deben ser mayores que cero."

    return {
        "fecha": fecha,
        "plato": plato,
        "cantidad": cantidad,
        "beneficiarios": beneficiarios
    }, None


# Registrar las rutas de la aplicación
def registrar_rutas(app):

    # Página principal
    @app.route("/")
    @login_required
    def index():

        busqueda = request.args.get("buscar", "").strip()

        consulta = Racion.query

        # Búsqueda por nombre del plato o fecha
        if busqueda:
            fecha_guiones = busqueda.replace("/", "-")
            fecha_barras = busqueda.replace("-", "/")

            consulta = consulta.filter(
                or_(
                    Racion.plato.ilike(f"%{busqueda}%"),
                    Racion.fecha.ilike(f"%{busqueda}%"),
                    Racion.fecha.ilike(f"%{fecha_guiones}%"),
                    Racion.fecha.ilike(f"%{fecha_barras}%")
                )
            )

        # Obtener los registros encontrados
        raciones = consulta.order_by(
            Racion.id.desc()
        ).all()

        # Estadísticas de los registros mostrados
        total_raciones = sum(r.cantidad for r in raciones)
        total_beneficiarios = sum(
            r.beneficiarios for r in raciones
        )
        total_platos = len(set(r.plato for r in raciones))

        # Agrupar raciones por fecha mediante SQL
        resultados_fecha = (
            db.session.query(
                Racion.fecha,
                func.sum(Racion.cantidad)
            )
            .filter(Racion.id.in_([r.id for r in raciones]))
            .group_by(Racion.fecha)
            .order_by(Racion.fecha)
            .all()
        )

        fechas_grafico = [fila[0] for fila in resultados_fecha]
        cantidades_grafico = [fila[1] for fila in resultados_fecha]

        # Agrupar beneficiarios por plato mediante SQL
        resultados_platos = (
            db.session.query(
                Racion.plato,
                func.sum(Racion.beneficiarios)
            )
            .filter(Racion.id.in_([r.id for r in raciones]))
            .group_by(Racion.plato)
            .all()
        )

        nombres_platos = [fila[0] for fila in resultados_platos]
        beneficiarios_platos = [fila[1] for fila in resultados_platos]

        return render_template(
            "index.html",
            raciones=raciones,
            total_raciones=total_raciones,
            total_beneficiarios=total_beneficiarios,
            total_platos=total_platos,
            buscar=busqueda,
            fechas_grafico=fechas_grafico,
            cantidades_grafico=cantidades_grafico,
            nombres_platos=nombres_platos,
            beneficiarios_platos=beneficiarios_platos
        )

    # Inicio de sesión
    @app.route("/login", methods=["GET", "POST"])
    def login():

        if request.method == "POST":

            username = request.form.get(
                "username", ""
            ).strip()

            password = request.form.get("password", "")

            usuario = Usuario.query.filter_by(
                username=username
            ).first()

            if usuario and check_password_hash(
                usuario.password, password
            ):
                session.clear()

                session["usuario_id"] = usuario.id
                session["username"] = usuario.username
                session["rol"] = usuario.rol

                return redirect(url_for("index"))

            flash(
                "Usuario o contraseña incorrectos.",
                "danger"
            )

        return render_template("login.html")

    # Cerrar sesión
    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():

        session.clear()

        return redirect(url_for("login"))

    # Agregar una ración
    @app.route("/agregar", methods=["POST"])
    @login_required
    def agregar():

        datos, error = validar_racion(request.form)

        if error:
            flash(error, "danger")
            return redirect(url_for("index"))

        nueva_racion = Racion(
            fecha=datos["fecha"],
            plato=datos["plato"],
            cantidad=datos["cantidad"],
            beneficiarios=datos["beneficiarios"]
        )

        db.session.add(nueva_racion)
        db.session.commit()

        flash(
            "Ración registrada correctamente.",
            "success"
        )

        return redirect(url_for("index"))

    # Editar una ración
    @app.route("/editar/<int:id>", methods=["GET", "POST"])
    @login_required
    def editar(id):

        racion = db.session.get(Racion, id)

        if racion is None:
            abort(404)

        if request.method == "POST":

            datos, error = validar_racion(request.form)

            if error:
                flash(error, "danger")
                return redirect(
                    url_for("editar", id=id)
                )

            racion.fecha = datos["fecha"]
            racion.plato = datos["plato"]
            racion.cantidad = datos["cantidad"]
            racion.beneficiarios = datos["beneficiarios"]

            db.session.commit()

            flash(
                "Ración actualizada correctamente.",
                "success"
            )

            return redirect(url_for("index"))

        return render_template(
            "editar.html",
            racion=racion
        )

    # Eliminar una ración: solo administrador
    @app.route("/eliminar/<int:id>", methods=["POST"])
    @login_required
    @admin_required
    def eliminar(id):

        racion = db.session.get(Racion, id)

        if racion is None:
            abort(404)

        db.session.delete(racion)
        db.session.commit()

        flash(
            "Ración eliminada correctamente.",
            "success"
        )

        return redirect(url_for("index"))
 