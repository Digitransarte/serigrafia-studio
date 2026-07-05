import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'serigrafia-studio-dev-key-2024')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f"sqlite:///{os.path.join(BASE_DIR, 'serigrafia.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    APP_NAME = "Serigrafia Studio"
    VERSION = "1.0.0"
