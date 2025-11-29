"""
Routes pour la gestion des utilisateurs et chauffeurs
"""
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.gestion import bp
from app.models import db, User, Driver, Vehicle
from datetime import datetime
import secrets
import string
import os
from werkzeug.utils import secure_filename

# Vérifier que l'utilisateur est admin
def admin_required(f):
    """Décorateur pour vérifier que l'utilisateur est admin"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            flash('Accès refusé. Vous devez être administrateur.', 'error')
            return redirect(url_for('admin.dashboard'))
        return f(*args, **kwargs)
    return decorated_function

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'}
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'app', 'static', 'uploads')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_password(length=12):
    """Génère un mot de passe aléatoire"""
    characters = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(characters) for _ in range(length))

@bp.route('/chauffeurs')
@login_required
@admin_required
def chauffeurs():
    """Liste des chauffeurs"""
    filter_type = request.args.get('filter', 'actifs')  # actifs, archives, tous
    search = request.args.get('search', '')
    
    query = Driver.query.join(User)
    
    if filter_type == 'actifs':
        query = query.filter(User.is_active == True)
    elif filter_type == 'archives':
        query = query.filter(User.is_active == False)
    # 'tous' ne filtre pas
    
    if search:
        query = query.filter(
            db.or_(
                Driver.first_name.ilike(f'%{search}%'),
                Driver.last_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                Driver.phone.ilike(f'%{search}%')
            )
        )
    
    chauffeurs = query.order_by(Driver.last_name, Driver.first_name).all()
    
    return render_template('gestion/chauffeurs.html', 
                         chauffeurs=chauffeurs, 
                         filter_type=filter_type,
                         search=search)

@bp.route('/chauffeurs/ajouter', methods=['GET', 'POST'])
@login_required
@admin_required
def ajouter_chauffeur():
    """Formulaire d'ajout de chauffeur"""
    if request.method == 'POST':
        try:
            # Récupérer les données du formulaire
            email = request.form.get('email')
            password = request.form.get('password')
            first_name = request.form.get('first_name')
            last_name = request.form.get('last_name')
            
            if User.query.filter_by(email=email).first():
                flash('Cet email est déjà utilisé.', 'error')
                return render_template('gestion/ajouter_chauffeur.html')
            
            # Construire le nom complet
            full_name = f"{first_name} {last_name}".strip() if first_name or last_name else None
            
            # Créer l'utilisateur
            user = User(
                email=email, 
                user_type='driver', 
                is_active=True,
                full_name=full_name
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()  # Pour obtenir l'ID
            
            # Créer le chauffeur
            driver = Driver(
                user_id=user.id,
                first_name=first_name,
                last_name=last_name,
                phone=request.form.get('phone'),
                address=request.form.get('address'),
                assigned_vehicle=request.form.get('assigned_vehicle')
            )
            
            # Traiter les dates
            if request.form.get('license_date'):
                driver.license_date = datetime.strptime(request.form.get('license_date'), '%Y-%m-%d').date()
            if request.form.get('fco_date'):
                driver.fco_date = datetime.strptime(request.form.get('fco_date'), '%Y-%m-%d').date()
            if request.form.get('id_validity_date'):
                driver.id_validity_date = datetime.strptime(request.form.get('id_validity_date'), '%Y-%m-%d').date()
            if request.form.get('birth_date'):
                driver.birth_date = datetime.strptime(request.form.get('birth_date'), '%Y-%m-%d').date()
            
            # Traiter les fichiers uploadés
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            file_fields = {
                'license_file': 'license',
                'fco_file': 'fco',
                'id_document_file': 'id_document',
                'health_card_file': 'health_card',
                'proof_of_residence_file': 'proof_of_residence'
            }
            
            for form_field, db_field in file_fields.items():
                if form_field in request.files:
                    file = request.files[form_field]
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(f"{user.id}_{db_field}_{file.filename}")
                        filepath = os.path.join(UPLOAD_FOLDER, filename)
                        file.save(filepath)
                        setattr(driver, db_field + '_file', filename)
            
            db.session.add(driver)
            db.session.commit()
            
            flash(f'Chauffeur {driver.first_name} {driver.last_name} ajouté avec succès!', 'success')
            return redirect(url_for('gestion.chauffeurs'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de l\'ajout du chauffeur: {str(e)}', 'error')
    
    return render_template('gestion/ajouter_chauffeur.html')

@bp.route('/chauffeurs/<int:id>/modifier', methods=['GET', 'POST'])
@login_required
@admin_required
def modifier_chauffeur(id):
    """Modifier un chauffeur"""
    driver = Driver.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            driver.user.email = request.form.get('email')
            driver.first_name = request.form.get('first_name')
            driver.last_name = request.form.get('last_name')
            
            # Mettre à jour le nom complet de l'utilisateur
            first_name = driver.first_name or ''
            last_name = driver.last_name or ''
            driver.user.full_name = f"{first_name} {last_name}".strip() if first_name or last_name else None
            
            driver.phone = request.form.get('phone')
            driver.address = request.form.get('address')
            driver.assigned_vehicle = request.form.get('assigned_vehicle')
            
            # Traiter les dates
            if request.form.get('license_date'):
                driver.license_date = datetime.strptime(request.form.get('license_date'), '%Y-%m-%d').date()
            if request.form.get('fco_date'):
                driver.fco_date = datetime.strptime(request.form.get('fco_date'), '%Y-%m-%d').date()
            if request.form.get('id_validity_date'):
                driver.id_validity_date = datetime.strptime(request.form.get('id_validity_date'), '%Y-%m-%d').date()
            if request.form.get('birth_date'):
                driver.birth_date = datetime.strptime(request.form.get('birth_date'), '%Y-%m-%d').date()
            
            # Traiter les fichiers uploadés
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            file_fields = {
                'license_file': 'license',
                'fco_file': 'fco',
                'id_document_file': 'id_document',
                'health_card_file': 'health_card',
                'proof_of_residence_file': 'proof_of_residence'
            }
            
            for form_field, db_field in file_fields.items():
                if form_field in request.files:
                    file = request.files[form_field]
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(f"{driver.user_id}_{db_field}_{file.filename}")
                        filepath = os.path.join(UPLOAD_FOLDER, filename)
                        file.save(filepath)
                        setattr(driver, db_field + '_file', filename)
            
            db.session.commit()
            flash('Chauffeur modifié avec succès!', 'success')
            return redirect(url_for('gestion.chauffeurs'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de la modification: {str(e)}', 'error')
    
    return render_template('gestion/modifier_chauffeur.html', driver=driver)

@bp.route('/chauffeurs/<int:id>/archiver', methods=['POST'])
@login_required
@admin_required
def archiver_chauffeur(id):
    """Archiver/désarchiver un chauffeur"""
    driver = Driver.query.get_or_404(id)
    driver.user.is_active = not driver.user.is_active
    db.session.commit()
    
    action = 'archivé' if not driver.user.is_active else 'réactivé'
    flash(f'Chauffeur {action} avec succès!', 'success')
    return redirect(url_for('gestion.chauffeurs'))

@bp.route('/generate-password')
@login_required
@admin_required
def generate_password_route():
    """Génère un mot de passe aléatoire"""
    return jsonify({'password': generate_password()})

@bp.route('/users')
@login_required
@admin_required
def users():
    """Liste des utilisateurs"""
    filter_type = request.args.get('filter', 'actifs')  # actifs, archives, tous
    search = request.args.get('search', '')
    
    query = User.query
    
    if filter_type == 'actifs':
        query = query.filter(User.is_active == True)
    elif filter_type == 'archives':
        query = query.filter(User.is_active == False)
    # 'tous' ne filtre pas
    
    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.user_type.ilike(f'%{search}%')
            )
        )
    
    users_list = query.order_by(User.full_name, User.email).all()
    
    return render_template('gestion/users.html', 
                         users=users_list, 
                         filter_type=filter_type,
                         search=search)

@bp.route('/users/ajouter', methods=['GET', 'POST'])
@login_required
@admin_required
def ajouter_user():
    """Formulaire d'ajout d'utilisateur"""
    if request.method == 'POST':
        try:
            email = request.form.get('email')
            password = request.form.get('password')
            password_confirm = request.form.get('password_confirm')
            full_name = request.form.get('full_name')
            user_type = request.form.get('user_type')
            
            # Validations
            if User.query.filter_by(email=email).first():
                flash('Cet email est déjà utilisé.', 'error')
                return render_template('gestion/ajouter_user.html')
            
            if password != password_confirm:
                flash('Les mots de passe ne correspondent pas.', 'error')
                return render_template('gestion/ajouter_user.html')
            
            if not password or len(password) < 6:
                flash('Le mot de passe doit contenir au moins 6 caractères.', 'error')
                return render_template('gestion/ajouter_user.html')
            
            user = User(
                email=email,
                full_name=full_name,
                user_type=user_type,
                is_active=True
            )
            user.set_password(password)
            
            db.session.add(user)
            db.session.commit()
            
            flash(f'Utilisateur {full_name or email} ajouté avec succès!', 'success')
            return redirect(url_for('gestion.users'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de l\'ajout de l\'utilisateur: {str(e)}', 'error')
    
    return render_template('gestion/ajouter_user.html')

@bp.route('/users/<int:id>/modifier', methods=['GET', 'POST'])
@login_required
@admin_required
def modifier_user(id):
    """Modifier un utilisateur"""
    user = User.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            email = request.form.get('email')
            full_name = request.form.get('full_name')
            user_type = request.form.get('user_type')
            password = request.form.get('password')
            password_confirm = request.form.get('password_confirm')
            
            # Vérifier si l'email existe déjà pour un autre utilisateur
            existing_user = User.query.filter_by(email=email).first()
            if existing_user and existing_user.id != user.id:
                flash('Cet email est déjà utilisé par un autre utilisateur.', 'error')
                return render_template('gestion/modifier_user.html', user=user)
            
            user.email = email
            user.full_name = full_name
            user.user_type = user_type
            
            # Mettre à jour le mot de passe si fourni
            if password:
                if password != password_confirm:
                    flash('Les mots de passe ne correspondent pas.', 'error')
                    return render_template('gestion/modifier_user.html', user=user)
                
                if len(password) < 6:
                    flash('Le mot de passe doit contenir au moins 6 caractères.', 'error')
                    return render_template('gestion/modifier_user.html', user=user)
                
                user.set_password(password)
            
            db.session.commit()
            flash('Utilisateur modifié avec succès!', 'success')
            return redirect(url_for('gestion.users'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de la modification: {str(e)}', 'error')
    
    return render_template('gestion/modifier_user.html', user=user)

@bp.route('/users/<int:id>/archiver', methods=['POST'])
@login_required
@admin_required
def archiver_user(id):
    """Archiver/désarchiver un utilisateur"""
    user = User.query.get_or_404(id)
    
    # Empêcher l'auto-archivage
    if user.id == current_user.id:
        flash('Vous ne pouvez pas archiver votre propre compte.', 'error')
        return redirect(url_for('gestion.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    action = 'archivé' if not user.is_active else 'réactivé'
    flash(f'Utilisateur {action} avec succès!', 'success')
    return redirect(url_for('gestion.users'))

@bp.route('/users/<int:id>/supprimer', methods=['POST'])
@login_required
@admin_required
def supprimer_user(id):
    """Supprimer un utilisateur"""
    user = User.query.get_or_404(id)
    
    # Empêcher l'auto-suppression
    if user.id == current_user.id:
        flash('Vous ne pouvez pas supprimer votre propre compte.', 'error')
        return redirect(url_for('gestion.users'))
    
    try:
        db.session.delete(user)
        db.session.commit()
        flash('Utilisateur supprimé avec succès!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erreur lors de la suppression: {str(e)}', 'error')
    
    return redirect(url_for('gestion.users'))

@bp.route('/vehicules')
@login_required
@admin_required
def vehicules():
    """Liste des véhicules"""
    filter_type = request.args.get('filter', 'actifs')  # actifs, archives, tous
    search = request.args.get('search', '')
    
    query = Vehicle.query
    
    if filter_type == 'actifs':
        query = query.filter(Vehicle.is_active == True)
    elif filter_type == 'archives':
        query = query.filter(Vehicle.is_active == False)
    # 'tous' ne filtre pas
    
    if search:
        query = query.filter(
            db.or_(
                Vehicle.registration.ilike(f'%{search}%'),
                Vehicle.category.ilike(f'%{search}%'),
                Vehicle.gray_card_code.ilike(f'%{search}%'),
                Vehicle.license_number.ilike(f'%{search}%')
            )
        )
    
    vehicules = query.order_by(Vehicle.registration).all()
    
    return render_template('gestion/vehicules.html', 
                         vehicules=vehicules, 
                         filter_type=filter_type,
                         search=search)

@bp.route('/vehicules/ajouter', methods=['GET', 'POST'])
@login_required
@admin_required
def ajouter_vehicule():
    """Formulaire d'ajout de véhicule"""
    if request.method == 'POST':
        try:
            vehicle = Vehicle(
                registration=request.form.get('registration'),
                category=request.form.get('category'),
                gray_card_code=request.form.get('gray_card_code'),
                license_number=request.form.get('license_number')
            )
            
            # Traiter les dates
            if request.form.get('technical_inspection_date'):
                vehicle.technical_inspection_date = datetime.strptime(request.form.get('technical_inspection_date'), '%Y-%m-%d').date()
            if request.form.get('green_card_validity_date'):
                vehicle.green_card_validity_date = datetime.strptime(request.form.get('green_card_validity_date'), '%Y-%m-%d').date()
            
            # Traiter les fichiers uploadés
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            file_fields = {
                'technical_inspection_file': 'technical_inspection',
                'frc_file': 'frc',
                'lease_contract_file': 'lease_contract',
                'green_card_file': 'green_card',
                'gray_card_file': 'gray_card',
                'license_file': 'license'
            }
            
            for form_field, db_field in file_fields.items():
                if form_field in request.files:
                    file = request.files[form_field]
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(f"vehicle_{db_field}_{file.filename}")
                        filepath = os.path.join(UPLOAD_FOLDER, filename)
                        file.save(filepath)
                        setattr(vehicle, db_field + '_file', filename)
            
            db.session.add(vehicle)
            db.session.commit()
            
            flash(f'Véhicule {vehicle.registration} ajouté avec succès!', 'success')
            return redirect(url_for('gestion.vehicules'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de l\'ajout du véhicule: {str(e)}', 'error')
    
    return render_template('gestion/ajouter_vehicule.html')

@bp.route('/vehicules/<int:id>/modifier', methods=['GET', 'POST'])
@login_required
@admin_required
def modifier_vehicule(id):
    """Modifier un véhicule"""
    vehicle = Vehicle.query.get_or_404(id)
    
    if request.method == 'POST':
        try:
            vehicle.registration = request.form.get('registration')
            vehicle.category = request.form.get('category')
            vehicle.gray_card_code = request.form.get('gray_card_code')
            vehicle.license_number = request.form.get('license_number')
            
            # Traiter les dates
            if request.form.get('technical_inspection_date'):
                vehicle.technical_inspection_date = datetime.strptime(request.form.get('technical_inspection_date'), '%Y-%m-%d').date()
            if request.form.get('green_card_validity_date'):
                vehicle.green_card_validity_date = datetime.strptime(request.form.get('green_card_validity_date'), '%Y-%m-%d').date()
            
            # Traiter les fichiers uploadés
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            file_fields = {
                'technical_inspection_file': 'technical_inspection',
                'frc_file': 'frc',
                'lease_contract_file': 'lease_contract',
                'green_card_file': 'green_card',
                'gray_card_file': 'gray_card',
                'license_file': 'license'
            }
            
            for form_field, db_field in file_fields.items():
                if form_field in request.files:
                    file = request.files[form_field]
                    if file and file.filename and allowed_file(file.filename):
                        filename = secure_filename(f"vehicle_{vehicle.id}_{db_field}_{file.filename}")
                        filepath = os.path.join(UPLOAD_FOLDER, filename)
                        file.save(filepath)
                        setattr(vehicle, db_field + '_file', filename)
            
            db.session.commit()
            flash('Véhicule modifié avec succès!', 'success')
            return redirect(url_for('gestion.vehicules'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erreur lors de la modification: {str(e)}', 'error')
    
    return render_template('gestion/modifier_vehicule.html', vehicle=vehicle)

@bp.route('/vehicules/<int:id>/archiver', methods=['POST'])
@login_required
@admin_required
def archiver_vehicule(id):
    """Archiver/désarchiver un véhicule"""
    vehicle = Vehicle.query.get_or_404(id)
    vehicle.is_active = not vehicle.is_active
    db.session.commit()
    
    action = 'archivé' if not vehicle.is_active else 'réactivé'
    flash(f'Véhicule {action} avec succès!', 'success')
    return redirect(url_for('gestion.vehicules'))

