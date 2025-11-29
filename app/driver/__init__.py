"""
Blueprint Driver pour l'interface chauffeur
"""
from flask import Blueprint

bp = Blueprint('driver', __name__)

from app.driver import routes


