#!/usr/bin/env python3
"""
Script pour copier la configuration tarifaire d'un client vers un autre
Utile pour copier la config de CARREFOUR PARIS 15 vers NADAUD
"""
import sys
import os
from flask import Flask

# Ajouter le répertoire parent au path pour importer les modules de l'app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.models import db, Client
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

def copy_pricing_config(source_client_name, target_client_name):
    """Copie la configuration tarifaire d'un client vers un autre"""
    app = create_app()
    
    with app.app_context():
        from sqlalchemy import func
        
        # Trouver le client source
        source_client = Client.query.filter(func.lower(Client.name) == source_client_name.lower()).first()
        if not source_client:
            print(f"✗ Client source '{source_client_name}' non trouvé")
            return False
        
        # Trouver le client cible
        target_client = Client.query.filter(func.lower(Client.name) == target_client_name.lower()).first()
        if not target_client:
            print(f"✗ Client cible '{target_client_name}' non trouvé")
            return False
        
        print(f"✓ Client source trouvé: '{source_client.name}' (ID: {source_client.id})")
        print(f"✓ Client cible trouvé: '{target_client.name}' (ID: {target_client.id})")
        
        # Vérifier la configuration tarifaire source
        source_config = source_client.pricing_config
        if not source_config or not source_config.get('mode'):
            print(f"⚠ Le client source '{source_client.name}' n'a pas de configuration tarifaire valide")
            print(f"   Configuration actuelle: {source_config}")
            return False
        
        print(f"\nConfiguration tarifaire source:")
        print(f"  Mode: {source_config.get('mode')}")
        if source_config.get('weight_tiers'):
            print(f"  Paliers de poids: {len(source_config.get('weight_tiers'))} palier(s)")
        if source_config.get('zones'):
            print(f"  Zones: {len(source_config.get('zones'))} zone(s)")
        if source_config.get('options'):
            print(f"  Options: {len(source_config.get('options'))} option(s)")
        
        # Vérifier la configuration tarifaire cible
        target_config = target_client.pricing_config
        if target_config and target_config.get('mode'):
            print(f"\n⚠ Le client cible '{target_client.name}' a déjà une configuration tarifaire:")
            print(f"   Mode: {target_config.get('mode')}")
            response = input("Voulez-vous la remplacer? (o/N): ")
            if response.lower() != 'o':
                print("Opération annulée")
                return False
        
        # Copier la configuration
        target_client.pricing_config = source_config
        db.session.commit()
        
        print(f"\n✓ Configuration tarifaire copiée avec succès!")
        print(f"  De: '{source_client.name}' → Vers: '{target_client.name}'")
        
        return True

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("Usage: python3 copy_pricing_config.py <client_source> <client_cible>")
        print("\nExemple:")
        print("  python3 copy_pricing_config.py 'CARREFOUR PARIS 15' 'NADAUD'")
        sys.exit(1)
    
    source_name = sys.argv[1]
    target_name = sys.argv[2]
    
    print("="*60)
    print("COPIE DE CONFIGURATION TARIFAIRE")
    print("="*60)
    print(f"Source: {source_name}")
    print(f"Cible: {target_name}")
    print("="*60 + "\n")
    
    success = copy_pricing_config(source_name, target_name)
    
    if success:
        print("\n✓ Opération terminée avec succès!")
    else:
        print("\n✗ Opération terminée avec des erreurs")
        sys.exit(1)


