from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    # Blueprints
    from routes.projetos import projetos_bp
    from routes.clientes import clientes_bp
    from routes.dashboard import dashboard_bp
    from routes.financeiro import financeiro_bp
    from routes.atelier import atelier_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(projetos_bp, url_prefix='/projetos')
    app.register_blueprint(clientes_bp, url_prefix='/clientes')
    app.register_blueprint(financeiro_bp, url_prefix='/financeiro')
    app.register_blueprint(atelier_bp, url_prefix='/atelier')

    # Create tables
    with app.app_context():
        import models
        db.create_all()

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5050)
