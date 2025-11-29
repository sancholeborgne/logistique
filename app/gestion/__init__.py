"""
Blueprint Gestion pour la gestion des utilisateurs et chauffeurs
"""
from flask import Blueprint

bp = Blueprint('gestion', __name__)

from app.gestion import routes


