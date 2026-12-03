from flask import Blueprint, render_template, session
from app.auth import login_obrigatorio

bp = Blueprint("agenda", __name__)


@bp.route("/agenda")
@login_obrigatorio
def agenda_do_dia():
    return render_template("agenda.html", nome=session["nome"], perfil=session["perfil"])