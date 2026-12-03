import os

os.environ.setdefault('SECRET_KEY', 'test-secret-key')

import pytest

from src.app import create_app
from src.config.settings import Settings
from src.database import db
from src.models import User


class TestSettings(Settings):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite://'
    AUTO_CREATE_SCHEMA = True
    RATELIMIT_ENABLED = False
    SECRET_KEY = 'test-secret-key'


@pytest.fixture()
def app():
    app = create_app(TestSettings)
    with app.app_context():
        admin = User(name='Admin', email='admin@test.com', role='admin')
        admin.set_password('admin-password')
        db.session.add(admin)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _login(client, email, password):
    return client.post('/login', json={'email': email, 'password': password}).get_json()['token']


@pytest.fixture()
def admin_headers(client):
    return {'Authorization': f"Bearer {_login(client, 'admin@test.com', 'admin-password')}"}


@pytest.fixture()
def make_user(client):
    """Self-registers a regular account through the public sign-up and returns (id, headers)."""
    def _make(email='user@test.com', password='user-password'):
        user = client.post('/users', json={'name': 'User', 'email': email, 'password': password}).get_json()
        return user['id'], {'Authorization': f"Bearer {_login(client, email, password)}"}
    return _make
