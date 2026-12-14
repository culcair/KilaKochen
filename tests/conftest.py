import pytest
import os
# Mock SECRET_KEY for testing
os.environ['SECRET_KEY'] = 'test-secret-key'
os.environ['FLASK_CONFIG'] = 'testing'

from kilakochen import create_app, db
from config import TestingConfig


@pytest.fixture
def app():
    """Erstellt eine Test-App mit TestingConfig."""
    app = create_app(TestingConfig)
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    return app


@pytest.fixture
def client(app):
    """Erstellt einen Test-Client."""
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()


class AuthActions(object):
    def __init__(self, client):
        self._client = client

    def login(self, username='ch', password='TestPass123!'):
        return self._client.post(
            '/auth/login',
            data={'username': username, 'password': password}
        )

    def logout(self):
        return self._client.get('/auth/logout')


@pytest.fixture
def auth(client):
    return AuthActions(client)
