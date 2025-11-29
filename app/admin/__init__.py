"""
Blueprint Admin pour la gestion administrative
"""
from flask import Blueprint

bp = Blueprint('admin', __name__)

from app.admin import routes


