#!/usr/bin/env python3
"""
Script d'import des destinations récurrentes depuis un fichier CSV
Toutes les destinations seront associées au client "Nadaud"
"""
import csv
import sys
import os
from datetime import datetime
from flask import Flask

# Ajouter le répertoire parent au path pour importer les modules de l'app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.models import db, Client, DestinationRecurrente
from config import Config

def create_app():
    """Crée l'application Flask pour le script"""
    template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app', 'templates')
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app', 'static')
    app = Flask(__name__, 
                template_folder=template_dir,
                static_folder=static_dir)
    app.config.from_object(Config)
    
    # Initialiser la base de données
    db.init_app(app)
    
    return app

def normalize_jours_habituels(jours_str):
    """Convertit les jours du format CSV vers le format JSON attendu"""
    if not jours_str or not jours_str.strip():
        return []
    
    # Mapping des jours français vers les codes courts
    jours_map = {
        'lundi': 'lun',
        'mardi': 'mar',
        'mercredi': 'mer',
        'jeudi': 'jeu',
        'vendredi': 'ven',
        'samedi': 'sam',
        'dimanche': 'dim'
    }
    
    # Nettoyer et séparer les jours
    jours_list = [j.strip().lower() for j in jours_str.split(',')]
    jours_codes = []
    
    for jour in jours_list:
        jour_clean = jour.strip()
        if jour_clean in jours_map:
            jours_codes.append(jours_map[jour_clean])
    
    return jours_codes

def normalize_horaires(horaires_str):
    """Normalise les horaires de livraison"""
    if not horaires_str or not horaires_str.strip():
        return None
    
    # Nettoyer les horaires (ex: "00H-12H" -> "00:00-12:00")
    horaires = horaires_str.strip()
    # Remplacer "H" par ":00" si nécessaire
    horaires = horaires.replace('H', ':00')
    # Supprimer les espaces
    horaires = horaires.replace(' ', '')
    
    return horaires

def get_or_create_client(name):
    """Récupère le client existant (recherche insensible à la casse) ou crée s'il n'existe pas"""
    # Recherche insensible à la casse
    from sqlalchemy import func
    client = Client.query.filter(func.lower(Client.name) == name.lower()).first()
    
    if not client:
        print(f"⚠ Client '{name}' non trouvé. Création d'un nouveau client...")
        client = Client(
            name=name,
            client_type='transport',
            is_active=True,
            country='France'
        )
        db.session.add(client)
        db.session.commit()
        print(f"✓ Client '{name}' créé avec succès (ID: {client.id})")
    else:
        print(f"✓ Client '{client.name}' trouvé (ID: {client.id})")
    
    return client

def fix_duplicate_clients():
    """Déplace les destinations du client 'Nadaud' vers 'NADAUD' si nécessaire"""
    from sqlalchemy import func
    
    # Chercher tous les clients qui ressemblent à "Nadaud" (insensible à la casse)
    clients = Client.query.filter(func.lower(Client.name).like('%nadaud%')).all()
    
    if len(clients) > 1:
        print(f"\n⚠ {len(clients)} client(s) trouvé(s) avec 'Nadaud' dans le nom:")
        for c in clients:
            dest_count = DestinationRecurrente.query.filter_by(client_id=c.id).count()
            print(f"  - '{c.name}' (ID: {c.id}) - {dest_count} destination(s)")
        
        # Trouver le client principal (celui avec le plus de destinations ou le nom exact)
        main_client = None
        for c in clients:
            if c.name.upper() == 'NADAUD':
                main_client = c
                break
        
        if not main_client:
            # Prendre celui avec le plus de destinations
            main_client = max(clients, key=lambda c: DestinationRecurrente.query.filter_by(client_id=c.id).count())
        
        print(f"\n✓ Client principal sélectionné: '{main_client.name}' (ID: {main_client.id})")
        
        # Déplacer les destinations des autres clients vers le client principal
        moved_count = 0
        for c in clients:
            if c.id != main_client.id:
                destinations = DestinationRecurrente.query.filter_by(client_id=c.id).all()
                for dest in destinations:
                    dest.client_id = main_client.id
                    moved_count += 1
                print(f"  → {len(destinations)} destination(s) déplacée(s) de '{c.name}' vers '{main_client.name}'")
        
        if moved_count > 0:
            db.session.commit()
            print(f"\n✓ {moved_count} destination(s) déplacée(s) avec succès")
            
            # Supprimer les clients en double (sauf le principal)
            for c in clients:
                if c.id != main_client.id:
                    db.session.delete(c)
                    print(f"  → Client '{c.name}' supprimé")
            db.session.commit()
        
        return main_client
    
    elif len(clients) == 1:
        return clients[0]
    
    return None

def import_destinations(csv_file_path, client_name='Nadaud', clean_duplicates=False):
    """Importe les destinations récurrentes depuis le CSV
    
    Args:
        csv_file_path: Chemin vers le fichier CSV
        client_name: Nom du client (recherche insensible à la casse)
        clean_duplicates: Si True, supprime les destinations existantes avant import
    """
    app = create_app()
    
    with app.app_context():
        # Corriger les clients en double si nécessaire
        print("Vérification des clients en double...")
        fixed_client = fix_duplicate_clients()
        
        # Récupérer le client existant (recherche insensible à la casse)
        client = get_or_create_client(client_name)
        
        # Si clean_duplicates est True, supprimer les destinations existantes du client
        if clean_duplicates:
            existing_destinations = DestinationRecurrente.query.filter_by(client_id=client.id).all()
            if existing_destinations:
                count = len(existing_destinations)
                print(f"\n⚠ Suppression de {count} destination(s) existante(s) du client '{client.name}'...")
                for dest in existing_destinations:
                    db.session.delete(dest)
                db.session.commit()
                print(f"✓ {count} destination(s) supprimée(s)\n")
        
        # Lire le CSV
        destinations_importees = 0
        destinations_ignorees = 0
        erreurs = []
        
        try:
            with open(csv_file_path, 'r', encoding='utf-8-sig') as f:
                # Le CSV utilise des point-virgules comme délimiteur
                reader = csv.DictReader(f, delimiter=';')
                
                for row_num, row in enumerate(reader, start=2):  # Commence à 2 car ligne 1 = header
                    try:
                        # Vérifier si la destination est active
                        actif = row.get('Actif', '').strip().lower()
                        if actif != 'oui' and actif != 'yes' and actif != '1':
                            destinations_ignorees += 1
                            continue
                        
                        # Récupérer les données
                        nom_usuel = row.get('Nom Usuel', '').strip()
                        if not nom_usuel:
                            print(f"⚠ Ligne {row_num}: Nom Usuel vide, ignorée")
                            destinations_ignorees += 1
                            continue
                        
                        code_interne = row.get('Code Interne', '').strip() or None
                        nom_destinataire = row.get('Nom Destinataire', '').strip()
                        adresse_destinataire = row.get('Adresse Destinataire', '').strip()
                        code_postal = row.get('Code Postal Destinataire', '').strip()
                        ville = row.get('Ville Destinataire', '').strip()
                        contact = row.get('Contact Destinataire', '').strip() or None
                        telephone = row.get('Téléphone Destinataire', '').strip() or None
                        jours_habituels_str = row.get('Jours Habituels', '').strip()
                        horaires_livraison = normalize_horaires(row.get('Horaires Livraison', '').strip())
                        instructions_speciales = row.get('Instructions Spéciales', '').strip() or None
                        
                        # Validation des champs obligatoires
                        if not nom_destinataire:
                            print(f"⚠ Ligne {row_num}: Nom Destinataire vide pour '{nom_usuel}', ignorée")
                            destinations_ignorees += 1
                            continue
                        
                        if not adresse_destinataire:
                            print(f"⚠ Ligne {row_num}: Adresse Destinataire vide pour '{nom_usuel}', ignorée")
                            destinations_ignorees += 1
                            continue
                        
                        if not code_postal:
                            print(f"⚠ Ligne {row_num}: Code Postal vide pour '{nom_usuel}', ignorée")
                            destinations_ignorees += 1
                            continue
                        
                        # Convertir les jours habituels
                        jours_habituels = normalize_jours_habituels(jours_habituels_str)
                        
                        # Vérifier si la destination existe déjà (par nom_usuel et client)
                        existing = DestinationRecurrente.query.filter_by(
                            client_id=client.id,
                            nom_usuel=nom_usuel
                        ).first()
                        
                        if existing:
                            print(f"⚠ Ligne {row_num}: Destination '{nom_usuel}' existe déjà, ignorée")
                            destinations_ignorees += 1
                            continue
                        
                        # Créer la destination
                        destination = DestinationRecurrente(
                            client_id=client.id,
                            nom_usuel=nom_usuel,
                            code_interne=code_interne,
                            nom_destinataire=nom_destinataire,
                            adresse_destinataire=adresse_destinataire,
                            code_postal=code_postal,
                            ville=ville or None,
                            contact=contact,
                            telephone=telephone,
                            horaires_livraison=horaires_livraison,
                            instructions_speciales=instructions_speciales,
                            jours_habituels=jours_habituels,
                            is_active=True
                        )
                        
                        db.session.add(destination)
                        destinations_importees += 1
                        
                        print(f"✓ Ligne {row_num}: '{nom_usuel}' ajoutée")
                        
                    except Exception as e:
                        erreur_msg = f"Ligne {row_num}: Erreur - {str(e)}"
                        print(f"✗ {erreur_msg}")
                        erreurs.append(erreur_msg)
                        continue
                
                # Commit toutes les destinations
                db.session.commit()
                
                print("\n" + "="*60)
                print("RÉSUMÉ DE L'IMPORT")
                print("="*60)
                print(f"✓ Destinations importées: {destinations_importees}")
                print(f"⚠ Destinations ignorées: {destinations_ignorees}")
                print(f"✗ Erreurs: {len(erreurs)}")
                
                if erreurs:
                    print("\nErreurs détaillées:")
                    for err in erreurs:
                        print(f"  - {err}")
                
                print("="*60)
                
        except FileNotFoundError:
            print(f"✗ Erreur: Fichier '{csv_file_path}' introuvable")
            return False
        except Exception as e:
            print(f"✗ Erreur lors de la lecture du fichier: {str(e)}")
            db.session.rollback()
            return False
    
    return True

if __name__ == '__main__':
    # Chemin du fichier CSV
    csv_file = os.path.join(os.path.dirname(__file__), 'destinations_recurrentes.csv')
    
    if not os.path.exists(csv_file):
        print(f"✗ Erreur: Fichier '{csv_file}' introuvable")
        print("Assurez-vous que le fichier CSV est dans le répertoire racine du projet")
        sys.exit(1)
    
    print("="*60)
    print("IMPORT DES DESTINATIONS RÉCURRENTES")
    print("="*60)
    print(f"Fichier: {csv_file}")
    print(f"Client: Nadaud")
    print("="*60 + "\n")
    
    success = import_destinations(csv_file, client_name='Nadaud')
    
    if success:
        print("\n✓ Import terminé avec succès!")
    else:
        print("\n✗ Import terminé avec des erreurs")
        sys.exit(1)

