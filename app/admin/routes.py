"""
Routes pour l'interface admin
"""
from flask import render_template, request, jsonify, current_app
from flask_login import login_required
from app.admin import bp
from app.models import db, Client, DestinationRecurrente, PointLivraison, Tournee, Driver, Vehicle
from datetime import datetime
import random
import string
import requests
import time
import math
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock

@bp.route('/dashboard')
@login_required
def dashboard():
    """Page dashboard avec statistiques"""
    # Données de test pour les statistiques
    stats = {
        'total_tournees': 12,
        'tournees_en_cours': 3,
        'points_livres': 45,
        'points_restants': 15,
        'poids_total': 1250.5,
        'chauffeurs_actifs': 5
    }
    
    return render_template('admin/dashboard.html', stats=stats)

@bp.route('/points/destinations-recurrentes')
@login_required
def destinations_recurrentes():
    """Gestion des destinations récurrentes"""
    return render_template('admin/destinations_recurrentes.html')

@bp.route('/points/saisie-rapide')
@login_required
def saisie_rapide():
    """Saisie rapide des points de livraison"""
    return render_template('admin/saisie_rapide.html')

@bp.route('/points/voir-points')
@login_required
def voir_points():
    """Voir les points de livraison"""
    return render_template('admin/voir_points.html')

@bp.route('/tournees')
@login_required
def tournees():
    """Page principale des tournées (redirection vers planification)"""
    return render_template('admin/tournees.html')

@bp.route('/tournees/planification')
@login_required
def planification_tournees():
    """Page de planification des tournées avec carte"""
    return render_template('admin/planification_tournees.html')

@bp.route('/tournees/suivi')
@login_required
def suivi_tournees():
    """Page de suivi des tournées"""
    return render_template('admin/suivi_tournees.html')

@bp.route('/clients')
@login_required
def clients():
    """Gestion des clients"""
    return render_template('admin/clients.html')


# ============ API Clients ============

@bp.route('/api/clients', methods=['GET'])
@login_required
def api_get_clients():
    """Récupère la liste des clients avec filtres optionnels"""
    # Filtres
    status = request.args.get('status', 'active')  # active, archived, all
    search = request.args.get('search', '')
    client_type = request.args.get('type', '')
    
    query = Client.query
    
    # Filtre par statut
    if status == 'active':
        query = query.filter(Client.is_active == True)
    elif status == 'archived':
        query = query.filter(Client.is_active == False)
    
    # Filtre par type
    if client_type:
        query = query.filter(Client.client_type == client_type)
    
    # Recherche
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            db.or_(
                Client.name.ilike(search_term),
                Client.email.ilike(search_term),
                Client.phone.ilike(search_term),
                Client.contact_first_name.ilike(search_term),
                Client.contact_last_name.ilike(search_term)
            )
        )
    
    # Tri par nom
    clients = query.order_by(Client.name).all()
    
    return jsonify({
        'success': True,
        'clients': [c.to_dict() for c in clients]
    })


@bp.route('/api/clients', methods=['POST'])
@login_required
def api_create_client():
    """Crée un nouveau client"""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    # Validation du nom (obligatoire)
    if not data.get('name'):
        return jsonify({'success': False, 'error': 'Le nom du client est obligatoire'}), 400
    
    try:
        client = Client(
            name=data.get('name'),
            contact_first_name=data.get('contact_first_name'),
            contact_last_name=data.get('contact_last_name'),
            contact_role=data.get('contact_role'),
            address=data.get('address'),
            postal_code=data.get('postal_code'),
            city=data.get('city'),
            country=data.get('country', 'France'),
            email=data.get('email'),
            phone=data.get('phone'),
            vat_number=data.get('vat_number'),
            client_type=data.get('client_type', 'transport'),
            is_active=data.get('is_active', True),
            pricing_config=data.get('pricing_config', {})
        )
        
        db.session.add(client)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Client créé avec succès',
            'client': client.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/clients/<int:client_id>', methods=['GET'])
@login_required
def api_get_client(client_id):
    """Récupère un client par son ID"""
    client = Client.query.get_or_404(client_id)
    return jsonify({
        'success': True,
        'client': client.to_dict()
    })


@bp.route('/api/clients/<int:client_id>', methods=['PUT'])
@login_required
def api_update_client(client_id):
    """Met à jour un client"""
    client = Client.query.get_or_404(client_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    try:
        # Mise à jour des champs
        if 'name' in data:
            client.name = data['name']
        if 'contact_first_name' in data:
            client.contact_first_name = data['contact_first_name']
        if 'contact_last_name' in data:
            client.contact_last_name = data['contact_last_name']
        if 'contact_role' in data:
            client.contact_role = data['contact_role']
        if 'address' in data:
            client.address = data['address']
        if 'postal_code' in data:
            client.postal_code = data['postal_code']
        if 'city' in data:
            client.city = data['city']
        if 'country' in data:
            client.country = data['country']
        if 'email' in data:
            client.email = data['email']
        if 'phone' in data:
            client.phone = data['phone']
        if 'vat_number' in data:
            client.vat_number = data['vat_number']
        if 'client_type' in data:
            client.client_type = data['client_type']
        if 'is_active' in data:
            client.is_active = data['is_active']
        if 'pricing_config' in data:
            client.pricing_config = data['pricing_config']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Client mis à jour avec succès',
            'client': client.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/clients/<int:client_id>', methods=['DELETE'])
@login_required
def api_delete_client(client_id):
    """Supprime un client"""
    client = Client.query.get_or_404(client_id)
    
    try:
        db.session.delete(client)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Client supprimé avec succès'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/clients/<int:client_id>/archive', methods=['POST'])
@login_required
def api_archive_client(client_id):
    """Archive ou désarchive un client"""
    client = Client.query.get_or_404(client_id)
    
    try:
        client.is_active = not client.is_active
        db.session.commit()
        
        status = 'archivé' if not client.is_active else 'réactivé'
        return jsonify({
            'success': True,
            'message': f'Client {status} avec succès',
            'client': client.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


# ============ API Destinations Récurrentes ============

@bp.route('/api/destinations-recurrentes', methods=['GET'])
@login_required
def api_get_destinations():
    """Récupère la liste des destinations récurrentes avec filtres"""
    status = request.args.get('status', 'active')  # active, archived, all
    search = request.args.get('search', '')
    client_id = request.args.get('client_id', '')
    
    query = DestinationRecurrente.query.join(Client)
    
    # Filtre par statut
    if status == 'active':
        query = query.filter(DestinationRecurrente.is_active == True)
    elif status == 'archived':
        query = query.filter(DestinationRecurrente.is_active == False)
    
    # Filtre par client
    if client_id:
        query = query.filter(DestinationRecurrente.client_id == int(client_id))
    
    # Recherche
    if search:
        search_term = f'%{search}%'
        query = query.filter(
            db.or_(
                DestinationRecurrente.nom_usuel.ilike(search_term),
                DestinationRecurrente.nom_destinataire.ilike(search_term),
                DestinationRecurrente.adresse_destinataire.ilike(search_term),
                DestinationRecurrente.code_postal.ilike(search_term),
                DestinationRecurrente.ville.ilike(search_term),
                Client.name.ilike(search_term)
            )
        )
    
    # Tri par nom
    destinations = query.order_by(
        DestinationRecurrente.nom_usuel
    ).all()
    
    return jsonify({
        'success': True,
        'destinations': [d.to_dict() for d in destinations]
    })


@bp.route('/api/destinations-recurrentes', methods=['POST'])
@login_required
def api_create_destination():
    """Crée une nouvelle destination récurrente"""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    # Validations
    if not data.get('client_id'):
        return jsonify({'success': False, 'error': 'Le client est obligatoire'}), 400
    if not data.get('nom_usuel'):
        return jsonify({'success': False, 'error': 'Le nom usuel est obligatoire'}), 400
    if not data.get('nom_destinataire'):
        return jsonify({'success': False, 'error': 'Le nom du destinataire est obligatoire'}), 400
    if not data.get('adresse_destinataire'):
        return jsonify({'success': False, 'error': 'L\'adresse du destinataire est obligatoire'}), 400
    if not data.get('code_postal'):
        return jsonify({'success': False, 'error': 'Le code postal est obligatoire'}), 400
    
    try:
        destination = DestinationRecurrente(
            client_id=data.get('client_id'),
            nom_usuel=data.get('nom_usuel'),
            code_interne=data.get('code_interne'),
            nom_destinataire=data.get('nom_destinataire'),
            adresse_destinataire=data.get('adresse_destinataire'),
            code_postal=data.get('code_postal'),
            ville=data.get('ville'),
            contact=data.get('contact'),
            telephone=data.get('telephone'),
            zone_livraison=data.get('zone_livraison'),
            horaires_livraison=data.get('horaires_livraison'),
            instructions_speciales=data.get('instructions_speciales'),
            jours_habituels=data.get('jours_habituels', []),
            is_active=data.get('is_active', True)
        )
        
        db.session.add(destination)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Destination créée avec succès',
            'destination': destination.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/destinations-recurrentes/<int:dest_id>', methods=['GET'])
@login_required
def api_get_destination(dest_id):
    """Récupère une destination par son ID"""
    destination = DestinationRecurrente.query.get_or_404(dest_id)
    return jsonify({
        'success': True,
        'destination': destination.to_dict()
    })


@bp.route('/api/destinations-recurrentes/<int:dest_id>', methods=['PUT'])
@login_required
def api_update_destination(dest_id):
    """Met à jour une destination récurrente"""
    destination = DestinationRecurrente.query.get_or_404(dest_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    try:
        # Mise à jour des champs
        if 'client_id' in data:
            destination.client_id = data['client_id']
        if 'nom_usuel' in data:
            destination.nom_usuel = data['nom_usuel']
        if 'code_interne' in data:
            destination.code_interne = data['code_interne']
        if 'nom_destinataire' in data:
            destination.nom_destinataire = data['nom_destinataire']
        if 'adresse_destinataire' in data:
            destination.adresse_destinataire = data['adresse_destinataire']
        if 'code_postal' in data:
            destination.code_postal = data['code_postal']
        if 'ville' in data:
            destination.ville = data['ville']
        if 'contact' in data:
            destination.contact = data['contact']
        if 'telephone' in data:
            destination.telephone = data['telephone']
        if 'zone_livraison' in data:
            destination.zone_livraison = data['zone_livraison']
        if 'horaires_livraison' in data:
            destination.horaires_livraison = data['horaires_livraison']
        if 'instructions_speciales' in data:
            destination.instructions_speciales = data['instructions_speciales']
        if 'jours_habituels' in data:
            destination.jours_habituels = data['jours_habituels']
        if 'is_active' in data:
            destination.is_active = data['is_active']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Destination mise à jour avec succès',
            'destination': destination.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/destinations-recurrentes/<int:dest_id>', methods=['DELETE'])
@login_required
def api_delete_destination(dest_id):
    """Supprime une destination récurrente"""
    destination = DestinationRecurrente.query.get_or_404(dest_id)
    
    try:
        db.session.delete(destination)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Destination supprimée avec succès'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/destinations-recurrentes/<int:dest_id>/archive', methods=['POST'])
@login_required
def api_archive_destination(dest_id):
    """Archive ou désarchive une destination"""
    destination = DestinationRecurrente.query.get_or_404(dest_id)
    
    try:
        destination.is_active = not destination.is_active
        db.session.commit()
        
        status = 'archivée' if not destination.is_active else 'réactivée'
        return jsonify({
            'success': True,
            'message': f'Destination {status} avec succès',
            'destination': destination.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/destinations-recurrentes/by-day', methods=['GET'])
@login_required
def api_get_destinations_by_day():
    """Récupère les destinations pour un jour donné"""
    day = request.args.get('day', '')  # lun, mar, mer, jeu, ven, sam, dim
    date = request.args.get('date', '')  # Date au format YYYY-MM-DD
    
    if not day:
        # Si pas de jour spécifié, déterminer le jour de la semaine depuis la date
        if date:
            try:
                date_obj = datetime.strptime(date, '%Y-%m-%d')
                day_num = date_obj.weekday()  # 0 = lundi, 6 = dimanche
                jours_map = ['lun', 'mar', 'mer', 'jeu', 'ven', 'sam', 'dim']
                day = jours_map[day_num]
            except:
                pass
    
    query = DestinationRecurrente.query.filter(DestinationRecurrente.is_active == True)
    
    if day:
        # Filtrer par jour habituel (recherche dans le JSON)
        query = query.filter(
            DestinationRecurrente._jours_habituels.like(f'%"{day}"%')
        )
    
    destinations = query.order_by(
        DestinationRecurrente.nom_usuel
    ).all()
    
    return jsonify({
        'success': True,
        'destinations': [d.to_dict() for d in destinations],
        'day': day
    })


# ============ API Points de Livraison ============

def generate_reference():
    """Génère une référence unique pour un point (ex: PL-435)"""
    prefix = 'PL'
    number = random.randint(100, 9999)
    return f'{prefix}-{number}'

@bp.route('/api/points-livraison', methods=['POST'])
@login_required
def api_create_points():
    """Crée des points de livraison depuis la saisie rapide"""
    data = request.get_json()
    
    if not data or not data.get('points'):
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    try:
        created_points = []
        for point_data in data['points']:
            # Générer une référence unique
            reference = generate_reference()
            while PointLivraison.query.filter_by(reference=reference).first():
                reference = generate_reference()
            
            point = PointLivraison(
                destination_id=point_data['destination_id'],
                date_livraison=datetime.strptime(point_data['date_livraison'], '%Y-%m-%d').date(),
                poids=point_data['poids'],
                nb_colis=point_data.get('nb_colis', 1),
                prix=point_data.get('prix', 0.0),
                reference=reference,
                statut='non_assigné'
            )
            
            db.session.add(point)
            created_points.append(point)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{len(created_points)} point(s) créé(s) avec succès',
            'points': [p.to_dict() for p in created_points]
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/points-livraison', methods=['GET'])
@login_required
def api_get_points():
    """Récupère les points de livraison avec filtres"""
    date = request.args.get('date', '')
    statut = request.args.get('statut', '')  # non_assigné, assigné, etc.
    tournee_id = request.args.get('tournee_id', '')
    
    query = PointLivraison.query
    
    if date:
        try:
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
            query = query.filter(PointLivraison.date_livraison == date_obj)
        except:
            pass
    
    if statut:
        query = query.filter(PointLivraison.statut == statut)
    
    if tournee_id:
        query = query.filter(PointLivraison.tournee_id == int(tournee_id))
    
    points = query.order_by(PointLivraison.date_livraison, PointLivraison.reference).all()
    
    return jsonify({
        'success': True,
        'points': [p.to_dict() for p in points]
    })


@bp.route('/api/points-livraison/<int:point_id>', methods=['GET'])
@login_required
def api_get_point(point_id):
    """Récupère un point par son ID"""
    point = PointLivraison.query.get_or_404(point_id)
    return jsonify({
        'success': True,
        'point': point.to_dict()
    })


@bp.route('/api/points-livraison/<int:point_id>', methods=['PUT'])
@login_required
def api_update_point(point_id):
    """Met à jour un point de livraison"""
    point = PointLivraison.query.get_or_404(point_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    try:
        if 'poids' in data:
            point.poids = data['poids']
        if 'nb_colis' in data:
            point.nb_colis = data['nb_colis']
        if 'prix' in data:
            point.prix = data['prix']
        if 'statut' in data:
            point.statut = data['statut']
        if 'tournee_id' in data:
            point.tournee_id = data['tournee_id'] if data['tournee_id'] else None
        if 'latitude' in data:
            point.latitude = data['latitude']
        if 'longitude' in data:
            point.longitude = data['longitude']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Point mis à jour avec succès',
            'point': point.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/points-livraison/<int:point_id>', methods=['DELETE'])
@login_required
def api_delete_point(point_id):
    """Supprime un point de livraison"""
    point = PointLivraison.query.get_or_404(point_id)
    
    try:
        db.session.delete(point)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Point supprimé avec succès'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


# ============ API Tournées ============

@bp.route('/api/tournees', methods=['GET'])
@login_required
def api_get_tournees():
    """Récupère les tournées avec filtres"""
    date = request.args.get('date', '')
    statut = request.args.get('statut', '')
    chauffeur_id = request.args.get('chauffeur_id', '')
    
    query = Tournee.query
    
    if date:
        try:
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
            query = query.filter(Tournee.date_tournee == date_obj)
        except:
            pass
    
    if statut:
        query = query.filter(Tournee.statut == statut)
    
    if chauffeur_id:
        query = query.filter(Tournee.chauffeur_id == int(chauffeur_id))
    
    tournees = query.order_by(Tournee.date_tournee.desc(), Tournee.nom).all()
    
    return jsonify({
        'success': True,
        'tournees': [t.to_dict() for t in tournees]
    })


@bp.route('/api/tournees', methods=['POST'])
@login_required
def api_create_tournee():
    """Crée une nouvelle tournée"""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    if not data.get('nom'):
        return jsonify({'success': False, 'error': 'Le nom de la tournée est obligatoire'}), 400
    
    if not data.get('date_tournee'):
        return jsonify({'success': False, 'error': 'La date de la tournée est obligatoire'}), 400
    
    try:
        tournee = Tournee(
            nom=data['nom'],
            date_tournee=datetime.strptime(data['date_tournee'], '%Y-%m-%d').date(),
            chauffeur_id=data.get('chauffeur_id'),
            vehicule_id=data.get('vehicule_id'),
            statut=data.get('statut', 'planifiée'),
            commentaire_chauffeur=data.get('commentaire_chauffeur'),
            ordre_points=data.get('ordre_points', [])
        )
        
        db.session.add(tournee)
        db.session.flush()  # Pour obtenir l'ID
        
        # Assigner les points à la tournée
        if data.get('point_ids'):
            points = PointLivraison.query.filter(PointLivraison.id.in_(data['point_ids'])).all()
            for point in points:
                point.tournee_id = tournee.id
                point.statut = 'assigné'
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Tournée créée avec succès',
            'tournee': tournee.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/tournees/<int:tournee_id>', methods=['GET'])
@login_required
def api_get_tournee(tournee_id):
    """Récupère une tournée par son ID"""
    tournee = Tournee.query.get_or_404(tournee_id)
    return jsonify({
        'success': True,
        'tournee': tournee.to_dict()
    })


@bp.route('/api/tournees/<int:tournee_id>', methods=['PUT'])
@login_required
def api_update_tournee(tournee_id):
    """Met à jour une tournée"""
    tournee = Tournee.query.get_or_404(tournee_id)
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'Données manquantes'}), 400
    
    try:
        if 'nom' in data:
            tournee.nom = data['nom']
        if 'date_tournee' in data:
            tournee.date_tournee = datetime.strptime(data['date_tournee'], '%Y-%m-%d').date()
        if 'chauffeur_id' in data:
            tournee.chauffeur_id = data['chauffeur_id'] if data['chauffeur_id'] else None
        if 'vehicule_id' in data:
            tournee.vehicule_id = data['vehicule_id'] if data['vehicule_id'] else None
        if 'statut' in data:
            tournee.statut = data['statut']
        if 'commentaire_chauffeur' in data:
            tournee.commentaire_chauffeur = data['commentaire_chauffeur']
        if 'ordre_points' in data:
            tournee.ordre_points = data['ordre_points']
        
        # Gérer l'assignation des points
        if 'point_ids' in data:
            # Retirer les points actuels
            for point in tournee.points_livraison:
                point.tournee_id = None
                if point.statut == 'assigné':
                    point.statut = 'non_assigné'
            
            # Ajouter les nouveaux points
            if data['point_ids']:
                points = PointLivraison.query.filter(PointLivraison.id.in_(data['point_ids'])).all()
                for point in points:
                    point.tournee_id = tournee.id
                    point.statut = 'assigné'
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Tournée mise à jour avec succès',
            'tournee': tournee.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


# ============ API Optimisation Tournées ============

def haversine_distance(lat1, lon1, lat2, lon2):
    """Calcule la distance en km entre deux points GPS (formule de Haversine)"""
    R = 6371  # Rayon de la Terre en km
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat/2) * math.sin(dlat/2) + \
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * \
        math.sin(dlon/2) * math.sin(dlon/2)
    
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    distance = R * c
    
    return distance

def calculate_route_distance(points, depot=None, return_to_depot=True):
    """
    Calcule la distance totale d'une route en passant par tous les points
    Si depot est fourni et return_to_depot=True, ajoute la distance de retour au dépôt
    """
    if len(points) < 2:
        if len(points) == 1 and depot and return_to_depot:
            # Aller-retour au dépôt
            p = points[0]
            if p.get('latitude') and p.get('longitude'):
                return 2 * haversine_distance(
                    depot['lat'], depot['lon'],
                    p['latitude'], p['longitude']
                )
        return 0
    
    total_distance = 0
    
    # Distance du dépôt au premier point
    if depot and return_to_depot:
        first_point = points[0]
        if first_point.get('latitude') and first_point.get('longitude'):
            total_distance += haversine_distance(
                depot['lat'], depot['lon'],
                first_point['latitude'], first_point['longitude']
            )
    
    # Distance entre les points
    for i in range(len(points) - 1):
        p1 = points[i]
        p2 = points[i + 1]
        if p1.get('latitude') and p1.get('longitude') and p2.get('latitude') and p2.get('longitude'):
            total_distance += haversine_distance(
                p1['latitude'], p1['longitude'],
                p2['latitude'], p2['longitude']
            )
    
    # Distance du dernier point au dépôt
    if depot and return_to_depot:
        last_point = points[-1]
        if last_point.get('latitude') and last_point.get('longitude'):
            total_distance += haversine_distance(
                last_point['latitude'], last_point['longitude'],
                depot['lat'], depot['lon']
            )
    
    return total_distance

def optimize_route_2opt(points, depot=None):
    """
    Optimise l'ordre des points avec l'algorithme 2-opt
    Améliore une solution initiale en testant des échanges de segments
    """
    if len(points) < 3:
        return points
    
    # Filtrer les points avec coordonnées
    valid_points = [p for p in points if p.get('latitude') and p.get('longitude')]
    invalid_points = [p for p in points if not (p.get('latitude') and p.get('longitude'))]
    
    if len(valid_points) < 2:
        return points
    
    # Créer une solution initiale avec Nearest Neighbor
    route = optimize_route_nearest_neighbor(valid_points, depot)
    
    # Appliquer 2-opt pour améliorer la route
    improved = True
    max_iterations = 100
    iterations = 0
    
    while improved and iterations < max_iterations:
        improved = False
        iterations += 1
        best_distance = calculate_route_distance(route, depot)
        
        for i in range(1, len(route) - 1):
            for j in range(i + 1, len(route)):
                if j - i == 1:
                    continue  # Pas besoin d'inverser des segments adjacents
                
                # Créer une nouvelle route en inversant le segment entre i et j
                new_route = route[:i] + route[i:j+1][::-1] + route[j+1:]
                new_distance = calculate_route_distance(new_route, depot)
                
                if new_distance < best_distance:
                    route = new_route
                    best_distance = new_distance
                    improved = True
                    break
            
            if improved:
                break
    
    # Ajouter les points sans coordonnées à la fin
    route.extend(invalid_points)
    
    return route


def optimize_route_nearest_neighbor(points, depot=None):
    """Algorithme Nearest Neighbor pour créer une solution initiale"""
    if len(points) < 2:
        return points
    
    valid_points = [p for p in points if p.get('latitude') and p.get('longitude')]
    if len(valid_points) < 2:
        return points
    
    # Si on a un dépôt, commencer par le point le plus proche du dépôt
    if depot:
        start_point = min(valid_points, key=lambda p:
            haversine_distance(depot['lat'], depot['lon'], 
                             p['latitude'], p['longitude']))
    else:
        # Sinon, trouver le point le plus au centre
        avg_lat = sum(p['latitude'] for p in valid_points) / len(valid_points)
        avg_lon = sum(p['longitude'] for p in valid_points) / len(valid_points)
        start_point = min(valid_points, key=lambda p: 
            haversine_distance(avg_lat, avg_lon, p['latitude'], p['longitude']))
    
    route = [start_point]
    remaining = [p for p in valid_points if p['id'] != start_point['id']]
    current = start_point
    
    while remaining:
        nearest = min(remaining, key=lambda p:
            haversine_distance(current['latitude'], current['longitude'], 
                             p['latitude'], p['longitude']))
        route.append(nearest)
        remaining.remove(nearest)
        current = nearest
    
    return route


def optimize_route(points, depot=None):
    """Wrapper pour utiliser 2-opt par défaut"""
    return optimize_route_2opt(points, depot)

def find_best_cluster_seed(remaining_points, max_weight, max_distance, max_points, depot=None):
    """
    Trouve le meilleur point de départ pour créer un cluster optimal
    Teste plusieurs points de départ et choisit celui qui permet d'ajouter le plus de points
    """
    if not remaining_points:
        return None, []
    
    best_seed = None
    best_cluster = []
    best_score = -1
    
    # Tester les premiers N points comme seeds (pour éviter de tout tester si beaucoup de points)
    test_seeds = remaining_points[:min(10, len(remaining_points))]
    
    for seed in test_seeds:
        # Créer un cluster à partir de ce seed
        cluster = [seed]
        cluster_weight = seed.get('poids', 0)
        temp_remaining = [p for p in remaining_points if p['id'] != seed['id']]
        
        # Essayer d'ajouter des points au cluster
        changed = True
        while changed and len(cluster) < max_points:
            changed = False
            best_point = None
            best_improvement = float('inf')
            
            for point in temp_remaining:
                # Vérifier les contraintes
                new_weight = cluster_weight + point.get('poids', 0)
                if new_weight > max_weight:
                    continue
                
                if len(cluster) >= max_points:
                    continue
                
                # Tester si on peut ajouter ce point
                test_cluster = cluster + [point]
                optimized = optimize_route(test_cluster, depot)
                estimated_distance = calculate_route_distance(optimized, depot)
                
                if estimated_distance <= max_distance:
                    # Score basé sur la distance ajoutée et le poids utilisé
                    # On veut maximiser le nombre de points tout en minimisant la distance
                    distance_added = estimated_distance - calculate_route_distance(cluster, depot)
                    # Score = distance ajoutée (on veut minimiser)
                    if distance_added < best_improvement:
                        best_improvement = distance_added
                        best_point = point
            
            if best_point:
                cluster.append(best_point)
                cluster_weight += best_point.get('poids', 0)
                temp_remaining.remove(best_point)
                changed = True
        
        # Score du cluster = nombre de points * 1000 - distance totale
        # On veut maximiser le nombre de points et minimiser la distance
        optimized_cluster = optimize_route(cluster, depot)
        cluster_distance = calculate_route_distance(optimized_cluster, depot)
        score = len(cluster) * 1000 - cluster_distance
        
        if score > best_score:
            best_score = score
            best_seed = seed
            best_cluster = optimized_cluster
    
    return best_seed, best_cluster


def cluster_points(points, max_weight=1000, max_distance=250, max_points=20, depot=None):
    """
    Clustérise les points en tournées selon les contraintes
    Utilise une approche intelligente qui teste plusieurs points de départ
    """
    # Filtrer les points avec coordonnées
    valid_points = [p for p in points if p.get('latitude') and p.get('longitude')]
    invalid_points = [p for p in points if not (p.get('latitude') and p.get('longitude'))]
    
    clusters = []
    remaining = valid_points.copy()
    
    # Créer des clusters jusqu'à ce qu'il n'y ait plus de points
    while remaining:
        # Trouver le meilleur seed et créer le cluster optimal
        seed, cluster = find_best_cluster_seed(remaining, max_weight, max_distance, max_points, depot)
        
        if not seed or not cluster:
            # Si on ne peut plus créer de cluster, arrêter
            break
        
        # Retirer les points du cluster de la liste des points restants
        cluster_ids = {p['id'] for p in cluster}
        remaining = [p for p in remaining if p['id'] not in cluster_ids]
        
        clusters.append(cluster)
    
    # Ajouter les points invalides dans le dernier cluster ou créer un nouveau cluster
    if invalid_points:
        if clusters:
            clusters[-1].extend(invalid_points)
        else:
            clusters.append(invalid_points)
    
    return clusters

@bp.route('/api/tournees/optimize', methods=['POST'])
@login_required
def api_optimize_tournees():
    """Crée automatiquement des tournées optimisées depuis les points disponibles"""
    data = request.get_json()
    
    date = data.get('date')
    max_weight = data.get('max_weight', 1000)  # 1 tonne par défaut
    max_distance = data.get('max_distance', 250)  # 250 km par défaut
    max_points = data.get('max_points', 20)  # 20 points par défaut
    
    if not date:
        return jsonify({'success': False, 'error': 'Date manquante'}), 400
    
    try:
        # Récupérer tous les points non assignés pour cette date
        points = PointLivraison.query.filter(
            PointLivraison.date_livraison == datetime.strptime(date, '%Y-%m-%d').date(),
            PointLivraison.statut == 'non_assigné',
            PointLivraison.tournee_id.is_(None)
        ).all()
        
        if not points:
            return jsonify({
                'success': False,
                'error': 'Aucun point disponible pour cette date'
            }), 404
        
        # Convertir en dictionnaires avec les informations nécessaires
        points_data = []
        for point in points:
            points_data.append({
                'id': point.id,
                'reference': point.reference,
                'poids': point.poids,
                'prix': point.prix,
                'latitude': point.latitude,
                'longitude': point.longitude,
                'destination': {
                    'nom_destinataire': point.destination.nom_destinataire if point.destination else None,
                    'client_name': point.destination.client.name if point.destination and point.destination.client else None
                } if point.destination else None
            })
        
        # Calculer le dépôt (centroïde des points ou configuré)
        depot = None
        if points_data:
            valid_points = [p for p in points_data if p.get('latitude') and p.get('longitude')]
            if valid_points:
                avg_lat = sum(p['latitude'] for p in valid_points) / len(valid_points)
                avg_lon = sum(p['longitude'] for p in valid_points) / len(valid_points)
                depot = {'lat': avg_lat, 'lon': avg_lon}
        
        # Clustériser les points avec le dépôt
        clusters = cluster_points(points_data, max_weight, max_distance, max_points, depot)
        
        # Créer les tournées
        created_tournees = []
        for idx, cluster in enumerate(clusters):
            if not cluster:
                continue
            
            # Générer un nom pour la tournée
            first_point = cluster[0]
            last_point = cluster[-1]
            client_name = first_point.get('destination', {}).get('client_name', 'N/A')
            dest_name = first_point.get('destination', {}).get('nom_destinataire', 'N/A')
            tournee_name = f"{client_name}->{dest_name}"
            
            if len(cluster) > 1:
                tournee_name += f" (+{len(cluster)-1})"
            
            # Créer la tournée
            tournee = Tournee(
                nom=tournee_name,
                date_tournee=datetime.strptime(date, '%Y-%m-%d').date(),
                statut='planifiée',
                ordre_points=[p['id'] for p in cluster]
            )
            
            db.session.add(tournee)
            db.session.flush()
            
            # Assigner les points à la tournée
            for point_data in cluster:
                point = PointLivraison.query.get(point_data['id'])
                if point:
                    point.tournee_id = tournee.id
                    point.statut = 'assigné'
            
            # Calculer la distance de la route optimisée (avec retour au dépôt)
            route_distance = calculate_route_distance(cluster, depot)
            
            created_tournees.append({
                'id': tournee.id,
                'nom': tournee.nom,
                'points': [p['id'] for p in cluster],
                'distance': round(route_distance, 1),
                'poids_total': sum(p['poids'] for p in cluster),
                'prix_total': sum(p['prix'] for p in cluster),
                'nombre_points': len(cluster)
            })
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'{len(created_tournees)} tournée(s) créée(s) automatiquement',
            'tournees': created_tournees
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/tournees/<int:tournee_id>/move-point', methods=['POST'])
@login_required
def api_move_point_to_tournee(tournee_id):
    """Déplace un point d'une tournée vers une autre"""
    data = request.get_json()
    
    if not data or not data.get('point_id'):
        return jsonify({'success': False, 'error': 'ID du point manquant'}), 400
    
    point_id = data['point_id']
    source_tournee_id = data.get('source_tournee_id')  # Peut être null si le point n'est pas assigné
    
    try:
        point = PointLivraison.query.get_or_404(point_id)
        target_tournee = Tournee.query.get_or_404(tournee_id)
        
        # Retirer le point de la tournée source si elle existe
        if source_tournee_id:
            source_tournee = Tournee.query.get(source_tournee_id)
            if source_tournee:
                # Retirer de l'ordre des points si présent
                ordre = source_tournee.ordre_points
                # Convertir point_id en int pour la comparaison
                point_id_int = int(point_id) if isinstance(point_id, str) else point_id
                if point_id_int in ordre:
                    ordre.remove(point_id_int)
                    source_tournee.ordre_points = ordre
        
        # Ajouter le point à la tournée cible
        point.tournee_id = target_tournee.id
        point.statut = 'assigné'
        
        # Ajouter à l'ordre des points de la tournée cible
        ordre_cible = target_tournee.ordre_points
        point_id_int = int(point_id) if isinstance(point_id, str) else point_id
        if point_id_int not in ordre_cible:
            ordre_cible.append(point_id_int)
            target_tournee.ordre_points = ordre_cible
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Point déplacé avec succès',
            'tournee': target_tournee.to_dict()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


@bp.route('/api/tournees/<int:tournee_id>', methods=['DELETE'])
@login_required
def api_delete_tournee(tournee_id):
    """Supprime une tournée"""
    tournee = Tournee.query.get_or_404(tournee_id)
    
    try:
        # Libérer les points
        for point in tournee.points_livraison:
            point.tournee_id = None
            if point.statut == 'assigné':
                point.statut = 'non_assigné'
        
        db.session.delete(tournee)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Tournée supprimée avec succès'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500


# ============ API Utilitaires ============

@bp.route('/api/chauffeurs', methods=['GET'])
@login_required
def api_get_chauffeurs():
    """Récupère la liste des chauffeurs"""
    from app.models import User
    chauffeurs = Driver.query.join(User).filter(User.is_active == True).all()
    return jsonify({
        'success': True,
        'chauffeurs': [{
            'id': c.id,
            'first_name': c.first_name,
            'last_name': c.last_name,
            'full_name': f"{c.first_name} {c.last_name}"
        } for c in chauffeurs]
    })


@bp.route('/api/vehicules', methods=['GET'])
@login_required
def api_get_vehicules():
    """Récupère la liste des véhicules actifs"""
    vehicules = Vehicle.query.filter(Vehicle.is_active == True).all()
    return jsonify({
        'success': True,
        'vehicules': [{
            'id': v.id,
            'registration': v.registration,
            'category': v.category
        } for v in vehicules]
    })


# ============ API Géocodage ============

def geocode_with_google(address, api_key):
    """Géocode avec Google Maps Geocoding API"""
    url = 'https://maps.googleapis.com/maps/api/geocode/json'
    params = {
        'address': address,
        'key': api_key,
        'region': 'fr',  # Prioriser la France
        'language': 'fr'
    }
    
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        if data['status'] == 'OK' and data.get('results'):
            location = data['results'][0]['geometry']['location']
            return {
                'success': True,
                'latitude': location['lat'],
                'longitude': location['lng'],
                'display_name': data['results'][0]['formatted_address']
            }
        elif data['status'] == 'ZERO_RESULTS':
            return {'success': False, 'error': 'Aucun résultat trouvé'}
        else:
            return {'success': False, 'error': f"Erreur Google: {data.get('status', 'UNKNOWN')}"}
    
    return {'success': False, 'error': f'Erreur HTTP {response.status_code}'}


def geocode_with_mapbox(address, access_token):
    """Géocode avec Mapbox Geocoding API"""
    url = 'https://api.mapbox.com/geocoding/v5/mapbox.places/' + requests.utils.quote(address) + '.json'
    params = {
        'access_token': access_token,
        'country': 'FR',  # Limiter à la France
        'limit': 1,
        'language': 'fr'
    }
    
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        if data.get('features') and len(data['features']) > 0:
            feature = data['features'][0]
            coords = feature['geometry']['coordinates']
            return {
                'success': True,
                'latitude': coords[1],
                'longitude': coords[0],
                'display_name': feature.get('place_name', address)
            }
        else:
            return {'success': False, 'error': 'Aucun résultat trouvé'}
    
    return {'success': False, 'error': f'Erreur HTTP {response.status_code}'}


def geocode_with_here(address, api_key):
    """Géocode avec HERE Geocoding API"""
    url = 'https://geocode.search.hereapi.com/v1/geocode'
    params = {
        'q': address,
        'apikey': api_key,
        'in': 'countryCode:FRA',  # Limiter à la France
        'limit': 1
    }
    
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        data = response.json()
        if data.get('items') and len(data['items']) > 0:
            item = data['items'][0]
            position = item['position']
            return {
                'success': True,
                'latitude': position['lat'],
                'longitude': position['lng'],
                'display_name': item['address'].get('label', address)
            }
        else:
            return {'success': False, 'error': 'Aucun résultat trouvé'}
    
    return {'success': False, 'error': f'Erreur HTTP {response.status_code}'}


def geocode_with_nominatim(address):
    """Géocode avec Nominatim (OpenStreetMap) - Fallback gratuit"""
    url = 'https://nominatim.openstreetmap.org/search'
    params = {
        'q': address,
        'format': 'json',
        'limit': 1,
        'countrycodes': 'fr',
        'addressdetails': 1
    }
    headers = {
        'User-Agent': 'LogistiqueApp/1.0'
    }
    
    response = requests.get(url, params=params, headers=headers, timeout=10)
    
    if response.status_code == 200:
        results = response.json()
        if results and len(results) > 0:
            result = results[0]
            return {
                'success': True,
                'latitude': float(result['lat']),
                'longitude': float(result['lon']),
                'display_name': result.get('display_name', address)
            }
        else:
            return {'success': False, 'error': 'Aucun résultat trouvé'}
    
    return {'success': False, 'error': f'Erreur HTTP {response.status_code}'}


def geocode_address(address, provider=None, api_key=None, access_token=None):
    """
    Géocode une adresse en utilisant le provider configuré
    Retourne un dictionnaire avec 'success', 'latitude', 'longitude', 'display_name' ou 'error'
    """
    # Déterminer le provider à utiliser
    if not provider:
        provider = os.environ.get('GEOCODING_PROVIDER', 'nominatim')
    
    # Essayer le provider principal
    if provider == 'google':
        if not api_key:
            api_key = os.environ.get('GOOGLE_MAPS_API_KEY', '')
        if api_key:
            result = geocode_with_google(address, api_key)
            if result['success']:
                return result
        # Fallback sur Nominatim si pas de clé ou échec
        provider = 'nominatim'
    
    if provider == 'mapbox':
        if not access_token:
            access_token = os.environ.get('MAPBOX_ACCESS_TOKEN', '')
        if access_token:
            result = geocode_with_mapbox(address, access_token)
            if result['success']:
                return result
        # Fallback sur Nominatim si pas de token ou échec
        provider = 'nominatim'
    
    if provider == 'here':
        if not api_key:
            api_key = os.environ.get('HERE_API_KEY', '')
        if api_key:
            result = geocode_with_here(address, api_key)
            if result['success']:
                return result
        # Fallback sur Nominatim si pas de clé ou échec
        provider = 'nominatim'
    
    # Fallback sur Nominatim (toujours disponible)
    return geocode_with_nominatim(address)


@bp.route('/api/geocode', methods=['POST'])
@login_required
def api_geocode():
    """Géocode une adresse en utilisant le provider configuré"""
    data = request.get_json()
    
    if not data or not data.get('address'):
        return jsonify({'success': False, 'error': 'Adresse manquante'}), 400
    
    address = data['address']
    
    try:
        provider = os.environ.get('GEOCODING_PROVIDER', 'nominatim')
        result = geocode_address(address, provider=provider)
        
        if result['success']:
            return jsonify({
                'success': True,
                'latitude': result['latitude'],
                'longitude': result['longitude'],
                'display_name': result.get('display_name', address)
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Erreur lors du géocodage')
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Erreur lors du géocodage: {str(e)}'
        }), 500


def geocode_single_point(point, provider):
    """Géocode un seul point (utilisé pour le threading)"""
    if point.latitude and point.longitude:
        return {
            'point_id': point.id,
            'latitude': point.latitude,
            'longitude': point.longitude,
            'success': True
        }
    
    # Construire l'adresse complète
    dest = point.destination
    if not dest:
        return {
            'point_id': point.id,
            'reference': point.reference,
            'error': 'Destination introuvable',
            'address': 'N/A',
            'success': False
        }
    
    address_parts = []
    if dest.adresse_destinataire:
        address_parts.append(dest.adresse_destinataire)
    if dest.code_postal:
        address_parts.append(dest.code_postal)
    if dest.ville:
        address_parts.append(dest.ville)
    address_parts.append('France')
    
    address = ', '.join(address_parts)
    
    try:
        result = geocode_address(address, provider=provider)
        
        if result['success']:
            return {
                'point_id': point.id,
                'reference': point.reference,
                'latitude': result['latitude'],
                'longitude': result['longitude'],
                'success': True
            }
        else:
            return {
                'point_id': point.id,
                'reference': point.reference,
                'error': result.get('error', 'Adresse introuvable'),
                'address': address,
                'success': False
            }
    except Exception as e:
        return {
            'point_id': point.id,
            'reference': point.reference,
            'error': str(e),
            'address': address,
            'success': False
        }


@bp.route('/api/geocode-batch', methods=['POST'])
@login_required
def api_geocode_batch():
    """Géocode plusieurs points de livraison avec le provider configuré (optimisé avec threading)"""
    data = request.get_json()
    
    if not data or not data.get('point_ids'):
        return jsonify({'success': False, 'error': 'IDs de points manquants'}), 400
    
    point_ids = data['point_ids']
    points = PointLivraison.query.filter(PointLivraison.id.in_(point_ids)).all()
    
    if not points:
        return jsonify({'success': False, 'error': 'Aucun point trouvé'}), 404
    
    geocoded = []
    errors = []
    
    # Déterminer le provider
    provider = os.environ.get('GEOCODING_PROVIDER', 'nominatim')
    
    # Pour Nominatim, on doit respecter la limite de 1 req/s mais on peut préparer les requêtes
    # Pour les autres providers, on peut paralléliser davantage
    if provider == 'nominatim':
        # Séquentiel avec délai pour Nominatim
        delay_between_requests = 1.1
        for point in points:
            result = geocode_single_point(point, provider)
            
            if result['success']:
                # Mettre à jour le point
                point.latitude = result['latitude']
                point.longitude = result['longitude']
                geocoded.append({
                    'point_id': result['point_id'],
                    'latitude': result['latitude'],
                    'longitude': result['longitude']
                })
            else:
                errors.append({
                    'point_id': result['point_id'],
                    'reference': result.get('reference', 'N/A'),
                    'error': result.get('error', 'Erreur inconnue'),
                    'address': result.get('address', 'N/A')
                })
            
            time.sleep(delay_between_requests)
    else:
        # Pour les autres providers, utiliser threading pour paralléliser
        max_workers = min(10, len(points))  # Maximum 10 threads en parallèle
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Soumettre toutes les tâches
            future_to_point = {
                executor.submit(geocode_single_point, point, provider): point 
                for point in points
            }
            
            # Collecter les résultats au fur et à mesure
            for future in as_completed(future_to_point):
                result = future.result()
                
                if result['success']:
                    point = future_to_point[future]
                    point.latitude = result['latitude']
                    point.longitude = result['longitude']
                    geocoded.append({
                        'point_id': result['point_id'],
                        'latitude': result['latitude'],
                        'longitude': result['longitude']
                    })
                else:
                    errors.append({
                        'point_id': result['point_id'],
                        'reference': result.get('reference', 'N/A'),
                        'error': result.get('error', 'Erreur inconnue'),
                        'address': result.get('address', 'N/A')
                    })
    
    # Sauvegarder les modifications
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'geocoded': geocoded,
            'errors': errors,
            'message': f'{len(geocoded)} point(s) géocodé(s) avec succès',
            'provider': provider
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Erreur lors de la sauvegarde: {str(e)}'
        }), 500
