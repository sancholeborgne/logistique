"""
Modèles de données pour l'application logistique
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """Modèle utilisateur"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(200))  # Nom complet de l'utilisateur
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    user_type = db.Column(db.String(20), nullable=False)  # 'admin', 'driver', 'mecano'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relation avec Driver
    driver = db.relationship('Driver', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash et définit le mot de passe"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Vérifie le mot de passe"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Vérifie si l'utilisateur est admin"""
        return self.user_type == 'admin'
    
    def is_driver(self):
        """Vérifie si l'utilisateur est chauffeur"""
        return self.user_type == 'driver'
    
    def __repr__(self):
        return f'<User {self.email}>'

class Driver(db.Model):
    """Modèle chauffeur"""
    __tablename__ = 'drivers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    
    # Informations personnelles
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    
    # Documents et dates
    license_file = db.Column(db.String(255))  # Chemin du fichier
    license_date = db.Column(db.Date)
    fco_file = db.Column(db.String(255))
    fco_date = db.Column(db.Date)
    id_document_file = db.Column(db.String(255))
    id_validity_date = db.Column(db.Date)
    health_card_file = db.Column(db.String(255))
    birth_date = db.Column(db.Date)
    proof_of_residence_file = db.Column(db.String(255))
    
    # Véhicule
    assigned_vehicle = db.Column(db.String(100))
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Driver {self.first_name} {self.last_name}>'

class Vehicle(db.Model):
    """Modèle véhicule"""
    __tablename__ = 'vehicles'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informations générales
    registration = db.Column(db.String(20), nullable=False, unique=True, index=True)
    category = db.Column(db.String(20), nullable=False)  # VL, PL, autre
    
    # Contrôle technique
    technical_inspection_file = db.Column(db.String(255))
    technical_inspection_date = db.Column(db.Date)
    
    # Documents administratifs
    frc_file = db.Column(db.String(255))
    lease_contract_file = db.Column(db.String(255))
    green_card_file = db.Column(db.String(255))
    green_card_validity_date = db.Column(db.Date)
    gray_card_file = db.Column(db.String(255))
    gray_card_code = db.Column(db.String(50))
    license_file = db.Column(db.String(255))
    license_number = db.Column(db.String(50))
    
    # Statut
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Vehicle {self.registration}>'


class Client(db.Model):
    """Modèle client avec configuration tarifaire"""
    __tablename__ = 'clients'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Informations générales
    name = db.Column(db.String(200), nullable=False, index=True)
    contact_first_name = db.Column(db.String(100))
    contact_last_name = db.Column(db.String(100))
    contact_role = db.Column(db.String(100))
    
    # Adresse
    address = db.Column(db.Text)
    postal_code = db.Column(db.String(10))
    city = db.Column(db.String(100))
    country = db.Column(db.String(100), default='France')
    
    # Contact
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    
    # Informations fiscales
    vat_number = db.Column(db.String(50))
    
    # Type et statut
    client_type = db.Column(db.String(30), default='transport')  # 'transport', 'logistique'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Configuration tarifaire (JSON)
    # Structure:
    # {
    #   "mode": "weight_tiers" | "zone_weight",
    #   "weight_tiers": [{"min": 0, "max": 100, "price": 15, "unit": "position"}],
    #   "zones": [
    #     {
    #       "name": "Zone 1",
    #       "departments": ["75", "77", "78"],
    #       "tiers": [{"min": 0, "max": 100, "price": 15, "unit": "position"}]
    #     }
    #   ],
    #   "options": [
    #     {"name": "Option 1", "type": "fixed" | "percent", "value": 10}
    #   ]
    # }
    _pricing_config = db.Column('pricing_config', db.Text, default='{}')
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def pricing_config(self):
        """Retourne la config tarifaire comme dict"""
        try:
            return json.loads(self._pricing_config) if self._pricing_config else {}
        except (json.JSONDecodeError, TypeError):
            return {}
    
    @pricing_config.setter
    def pricing_config(self, value):
        """Stocke la config tarifaire comme JSON"""
        if isinstance(value, dict):
            self._pricing_config = json.dumps(value)
        elif isinstance(value, str):
            self._pricing_config = value
        else:
            self._pricing_config = '{}'
    
    @property
    def contact_full_name(self):
        """Retourne le nom complet du contact"""
        parts = [self.contact_first_name, self.contact_last_name]
        return ' '.join(filter(None, parts)) or None
    
    def to_dict(self):
        """Convertit le client en dictionnaire"""
        return {
            'id': self.id,
            'name': self.name,
            'contact_first_name': self.contact_first_name,
            'contact_last_name': self.contact_last_name,
            'contact_role': self.contact_role,
            'address': self.address,
            'postal_code': self.postal_code,
            'city': self.city,
            'country': self.country,
            'email': self.email,
            'phone': self.phone,
            'vat_number': self.vat_number,
            'client_type': self.client_type,
            'is_active': self.is_active,
            'pricing_config': self.pricing_config,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Client {self.name}>'


class DestinationRecurrente(db.Model):
    """Modèle destination récurrente (points de livraison récurrents)"""
    __tablename__ = 'destinations_recurrentes'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Lien avec le client
    client_id = db.Column(db.Integer, db.ForeignKey('clients.id'), nullable=False)
    
    # Informations générales
    nom_usuel = db.Column(db.String(200), nullable=False, index=True)
    code_interne = db.Column(db.String(100))
    
    # Informations destinataire
    nom_destinataire = db.Column(db.String(200), nullable=False)
    adresse_destinataire = db.Column(db.Text, nullable=False)
    code_postal = db.Column(db.String(10), nullable=False, index=True)
    ville = db.Column(db.String(100))
    contact = db.Column(db.String(200))
    telephone = db.Column(db.String(30))
    
    # Informations de livraison
    zone_livraison = db.Column(db.String(200))
    horaires_livraison = db.Column(db.String(20))  # Format: "08:00-12:00" (heure_debut-heure_fin)
    instructions_speciales = db.Column(db.Text)
    
    # Jours habituels (JSON array: ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"])
    _jours_habituels = db.Column('jours_habituels', db.Text, default='[]')
    
    # Moyennes (pour statistiques futures)
    moyenne_poids = db.Column(db.Float)
    moyenne_colis = db.Column(db.Float)
    moyenne_prix = db.Column(db.Float)
    
    # Statut
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relation avec Client
    client = db.relationship('Client', backref='destinations_recurrentes')
    
    @property
    def jours_habituels(self):
        """Retourne les jours habituels comme liste"""
        try:
            return json.loads(self._jours_habituels) if self._jours_habituels else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    @jours_habituels.setter
    def jours_habituels(self, value):
        """Stocke les jours habituels comme JSON"""
        if isinstance(value, list):
            self._jours_habituels = json.dumps(value)
        elif isinstance(value, str):
            self._jours_habituels = value
        else:
            self._jours_habituels = '[]'
    
    @property
    def jours_habituels_display(self):
        """Retourne les jours habituels formatés pour l'affichage"""
        jours = self.jours_habituels
        jours_map = {
            'lun': 'Lun', 'mar': 'Mar', 'mer': 'Mer', 'jeu': 'Jeu',
            'ven': 'Ven', 'sam': 'Sam', 'dim': 'Dim'
        }
        return [jours_map.get(j, j) for j in jours]
    
    def to_dict(self):
        """Convertit la destination en dictionnaire"""
        return {
            'id': self.id,
            'client_id': self.client_id,
            'client_name': self.client.name if self.client else None,
            'client_pricing_config': self.client.pricing_config if self.client else {},
            'nom_usuel': self.nom_usuel,
            'code_interne': self.code_interne,
            'nom_destinataire': self.nom_destinataire,
            'adresse_destinataire': self.adresse_destinataire,
            'code_postal': self.code_postal,
            'ville': self.ville,
            'contact': self.contact,
            'telephone': self.telephone,
            'zone_livraison': self.zone_livraison,
            'horaires_livraison': self.horaires_livraison,
            'instructions_speciales': self.instructions_speciales,
            'jours_habituels': self.jours_habituels,
            'moyenne_poids': self.moyenne_poids,
            'moyenne_colis': self.moyenne_colis,
            'moyenne_prix': self.moyenne_prix,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<DestinationRecurrente {self.nom_usuel}>'


class PointLivraison(db.Model):
    """Modèle point de livraison (créé depuis la saisie rapide)"""
    __tablename__ = 'points_livraison'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Lien avec la destination récurrente
    destination_id = db.Column(db.Integer, db.ForeignKey('destinations_recurrentes.id'), nullable=False)
    
    # Informations de livraison
    date_livraison = db.Column(db.Date, nullable=False, index=True)
    poids = db.Column(db.Float, nullable=False)
    nb_colis = db.Column(db.Integer, default=1)
    prix = db.Column(db.Float, default=0.0)
    
    # Référence (ex: PL-435)
    reference = db.Column(db.String(50), unique=True, index=True)
    
    # Statut
    statut = db.Column(db.String(20), default='non_assigné', nullable=False, index=True)  
    # 'non_assigné', 'assigné', 'en_cours', 'livré', 'annulé'
    
    # Lien avec tournée (peut être null si non assigné)
    tournee_id = db.Column(db.Integer, db.ForeignKey('tournees.id'), nullable=True, index=True)
    
    # Coordonnées GPS (pour la carte)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    destination = db.relationship('DestinationRecurrente', backref='points_livraison')
    tournee = db.relationship('Tournee', backref='points_livraison')
    
    def to_dict(self):
        """Convertit le point en dictionnaire"""
        return {
            'id': self.id,
            'destination_id': self.destination_id,
            'destination': self.destination.to_dict() if self.destination else None,
            'date_livraison': self.date_livraison.isoformat() if self.date_livraison else None,
            'poids': self.poids,
            'nb_colis': self.nb_colis,
            'prix': self.prix,
            'reference': self.reference,
            'statut': self.statut,
            'tournee_id': self.tournee_id,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<PointLivraison {self.reference}>'


class Tournee(db.Model):
    """Modèle tournée"""
    __tablename__ = 'tournees'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Nom de la tournée (ex: "JEAN CHAPIN->ETS DELPLANCHE LAUBERYE")
    nom = db.Column(db.String(200), nullable=False, index=True)
    
    # Date de la tournée
    date_tournee = db.Column(db.Date, nullable=False, index=True)
    
    # Attribution
    chauffeur_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=True)
    vehicule_id = db.Column(db.Integer, db.ForeignKey('vehicles.id'), nullable=True)
    
    # Statut
    statut = db.Column(db.String(20), default='planifiée', nullable=False, index=True)
    # 'planifiée', 'en_cours', 'terminée', 'annulée'
    
    # Commentaire chauffeur
    commentaire_chauffeur = db.Column(db.Text)
    
    # Ordre des points (JSON array d'IDs de points)
    _ordre_points = db.Column('ordre_points', db.Text, default='[]')
    
    # Dates
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    chauffeur = db.relationship('Driver', backref='tournees')
    vehicule = db.relationship('Vehicle', backref='tournees')
    
    @property
    def ordre_points(self):
        """Retourne l'ordre des points comme liste"""
        try:
            return json.loads(self._ordre_points) if self._ordre_points else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    @ordre_points.setter
    def ordre_points(self, value):
        """Stocke l'ordre des points comme JSON"""
        if isinstance(value, list):
            self._ordre_points = json.dumps(value)
        elif isinstance(value, str):
            self._ordre_points = value
        else:
            self._ordre_points = '[]'
    
    @property
    def poids_total(self):
        """Calcule le poids total de la tournée"""
        return sum(p.poids for p in self.points_livraison)
    
    @property
    def prix_total(self):
        """Calcule le prix total de la tournée"""
        return sum(p.prix for p in self.points_livraison)
    
    @property
    def nombre_points(self):
        """Retourne le nombre de points dans la tournée"""
        return len(self.points_livraison)
    
    @property
    def distance_totale(self):
        """Calcule la distance totale de la tournée en km"""
        import math
        
        # Récupérer les points dans l'ordre
        points_ordered = []
        if self.ordre_points:
            point_dict = {p.id: p for p in self.points_livraison}
            for point_id in self.ordre_points:
                if point_id in point_dict:
                    points_ordered.append(point_dict[point_id])
            # Ajouter les points non ordonnés
            for point in self.points_livraison:
                if point.id not in self.ordre_points:
                    points_ordered.append(point)
        else:
            points_ordered = list(self.points_livraison)
        
        # Filtrer les points avec coordonnées
        valid_points = [p for p in points_ordered if p.latitude and p.longitude]
        
        if len(valid_points) < 2:
            return 0.0
        
        # Calculer la distance totale
        total_distance = 0.0
        R = 6371  # Rayon de la Terre en km
        
        for i in range(len(valid_points) - 1):
            p1 = valid_points[i]
            p2 = valid_points[i + 1]
            
            dlat = math.radians(p2.latitude - p1.latitude)
            dlon = math.radians(p2.longitude - p1.longitude)
            
            a = math.sin(dlat/2) * math.sin(dlat/2) + \
                math.cos(math.radians(p1.latitude)) * math.cos(math.radians(p2.latitude)) * \
                math.sin(dlon/2) * math.sin(dlon/2)
            
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            distance = R * c
            
            total_distance += distance
        
        return round(total_distance, 1)
    
    def to_dict(self):
        """Convertit la tournée en dictionnaire"""
        return {
            'id': self.id,
            'nom': self.nom,
            'date_tournee': self.date_tournee.isoformat() if self.date_tournee else None,
            'chauffeur_id': self.chauffeur_id,
            'chauffeur': {
                'id': self.chauffeur.id,
                'first_name': self.chauffeur.first_name,
                'last_name': self.chauffeur.last_name,
                'full_name': f"{self.chauffeur.first_name} {self.chauffeur.last_name}"
            } if self.chauffeur else None,
            'vehicule_id': self.vehicule_id,
            'vehicule': {
                'id': self.vehicule.id,
                'registration': self.vehicule.registration,
                'category': self.vehicule.category
            } if self.vehicule else None,
            'statut': self.statut,
            'commentaire_chauffeur': self.commentaire_chauffeur,
            'ordre_points': self.ordre_points,
            'poids_total': self.poids_total,
            'prix_total': self.prix_total,
            'nombre_points': self.nombre_points,
            'distance': self.distance_totale,
            'points': [p.to_dict() for p in self.points_livraison],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Tournee {self.nom}>'

