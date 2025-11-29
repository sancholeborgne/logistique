"""
Routes pour l'interface chauffeur
"""
from flask import render_template, request, jsonify
from app.driver import bp

@bp.route('/dashboard')
def dashboard():
    """Dashboard chauffeur"""
    return render_template('driver/dashboard.html')

@bp.route('/tournee')
def tournee():
    """Tournée du jour pour le chauffeur"""
    return render_template('driver/tournee.html')

@bp.route('/documents')
def documents():
    """Gestion des documents"""
    return render_template('driver/documents.html')


