# Application de Gestion Logistique

Application web/mobile pour la gestion logistique avec création de tournées, suivi en temps réel et gestion des points de livraison.

## Technologies

- **Backend**: Flask (Python)
- **Frontend**: Tailwind CSS (mobile-first)
- **Architecture**: Blueprints Flask pour séparation des modules

## Structure du projet

```
logistique/
├── app/
│   ├── admin/          # Blueprint admin
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── driver/         # Blueprint chauffeur
│   │   ├── __init__.py
│   │   └── routes.py
│   └── templates/      # Templates Jinja2
│       ├── base.html
│       ├── admin/
│       └── driver/
├── app.py              # Application principale
├── config.py           # Configuration
└── requirements.txt    # Dépendances Python
```

## Installation

1. Créer un environnement virtuel :
```bash
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate
```

2. Installer les dépendances :
```bash
pip install -r requirements.txt
```

3. Lancer l'application :
```bash
python app.py
```

L'application sera accessible sur http://localhost:5000

## Fonctionnalités

### Interface Admin
- Dashboard avec statistiques
- Gestion des points de livraison
- Création et gestion des tournées
- Gestion des clients et tarifs

### Interface Chauffeur
- Dashboard personnel
- Suivi de la tournée du jour
- Validation des points
- Transmission de documents

## Configuration du Géocodage

L'application supporte plusieurs providers de géocodage pour améliorer les performances. Par défaut, Nominatim (OpenStreetMap) est utilisé, mais vous pouvez configurer des providers plus performants.

### Providers disponibles

1. **Google Maps Geocoding API** (Recommandé pour la performance)
   - Très performant, jusqu'à 50 requêtes/seconde
   - Crédit gratuit de $200/mois (environ 40,000 requêtes)
   - Configuration :
     ```bash
     export GEOCODING_PROVIDER=google
     export GOOGLE_MAPS_API_KEY=votre_cle_api
     ```

2. **Mapbox Geocoding API**
   - Performant, jusqu'à 600 requêtes/minute
   - Gratuit jusqu'à 100,000 requêtes/mois
   - Configuration :
     ```bash
     export GEOCODING_PROVIDER=mapbox
     export MAPBOX_ACCESS_TOKEN=votre_token
     ```

3. **HERE Geocoding API**
   - Spécialisé pour le transport/logistique
   - Gratuit jusqu'à 250,000 requêtes/mois
   - Configuration :
     ```bash
     export GEOCODING_PROVIDER=here
     export HERE_API_KEY=votre_cle_api
     ```

4. **Nominatim (OpenStreetMap)** - Par défaut
   - Gratuit, sans clé API
   - Limite : 1 requête/seconde (plus lent)
   - Aucune configuration nécessaire

### Configuration

#### Option 1 : Variables d'environnement (recommandé)
```bash
export GEOCODING_PROVIDER=google
export GOOGLE_MAPS_API_KEY=votre_cle_api_google
```

#### Option 2 : Fichier .env
Créez un fichier `.env` à la racine du projet :
```
GEOCODING_PROVIDER=google
GOOGLE_MAPS_API_KEY=votre_cle_api_google
```

### Obtenir une clé API

- **Google Maps** : https://console.cloud.google.com/google/maps-apis
- **Mapbox** : https://account.mapbox.com/access-tokens/
- **HERE** : https://developer.here.com/

### Performance

- **Google/Mapbox/Here** : ~0.1 seconde entre chaque requête (10x plus rapide)
- **Nominatim** : ~1.1 seconde entre chaque requête (limite imposée)

Pour 100 adresses :
- Avec Google/Mapbox/Here : ~10 secondes
- Avec Nominatim : ~110 secondes

## Design

L'application est conçue avec une approche **mobile-first** pour une utilisation optimale sur smartphone, tablette et desktop.

