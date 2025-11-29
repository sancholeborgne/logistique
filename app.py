"""
Application principale Flask pour la gestion logistique
"""
from flask import Flask, redirect, url_for
from config import Config

def create_app(config_class=Config):
    """Factory function pour créer l'application Flask"""
    import os
    # Chemin vers le dossier templates
    template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app', 'templates')
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app', 'static')
    app = Flask(__name__, 
                template_folder=template_dir,
                static_folder=static_dir)
    app.config.from_object(config_class)
    
    # Initialiser les extensions
    from app import login_manager
    from app.models import db
    db.init_app(app)
    login_manager.init_app(app)
    
    # Créer les tables si elles n'existent pas
    with app.app_context():
        db.create_all()
        # Créer un admin par défaut si aucun n'existe
        from app.models import User
        if not User.query.filter_by(user_type='admin').first():
            admin = User(email='admin@logistique.fr', user_type='admin')
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
    
    # Enregistrement des blueprints
    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    from app.driver import bp as driver_bp
    app.register_blueprint(driver_bp, url_prefix='/driver')
    
    from app.gestion import bp as gestion_bp
    app.register_blueprint(gestion_bp, url_prefix='/gestion')
    
    # Route principale
    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)

