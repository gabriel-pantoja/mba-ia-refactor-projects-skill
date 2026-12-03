import pytest

from src.config.settings import _secret_key
from src.errors import ValidationError
from src.services import notification_service, validation


def test_weak_password_rejected(client):
    body = {'name': 'W', 'email': 'w@test.com', 'password': '1234567'}
    assert client.post('/users', json=body).status_code == 400


def test_title_with_newline_rejected(client, admin_headers):
    r = client.post('/tasks', json={'title': 'abc\nBcc: x@y.com'}, headers=admin_headers)
    assert r.status_code == 400


def test_description_and_name_limits(client, admin_headers):
    assert client.post('/categories', json={'name': 'c', 'description': 'x' * 301}, headers=admin_headers).status_code == 400
    assert client.post('/tasks', json={'title': 'abcd', 'description': {'a': 1}}, headers=admin_headers).status_code == 400
    assert client.post('/users', json={'name': 'n' * 101, 'email': 'n@test.com', 'password': 'long-enough-1'}).status_code == 400


def test_duplicates_return_409(client, admin_headers):
    client.post('/categories', json={'name': 'dup'}, headers=admin_headers)
    assert client.post('/categories', json={'name': 'dup'}, headers=admin_headers).status_code == 409
    body = {'name': 'A', 'email': 'admin@test.com', 'password': 'long-enough-1'}
    assert client.post('/users', json=body).status_code == 409


def test_pagination(client, admin_headers):
    for i in range(3):
        client.post('/tasks', json={'title': f'task {i}'}, headers=admin_headers)
    assert len(client.get('/tasks?limit=2', headers=admin_headers).get_json()) == 2
    assert client.get('/tasks?limit=abc', headers=admin_headers).status_code == 400
    with pytest.raises(ValidationError):
        validation.pagination('0', '0')


def test_search_escapes_like_wildcards(client, admin_headers):
    client.post('/tasks', json={'title': 'plain task'}, headers=admin_headers)
    assert client.get('/tasks/search?q=%25', headers=admin_headers).get_json() == []


def test_email_message_rejects_header_injection():
    from email.message import EmailMessage
    with pytest.raises(ValueError):
        EmailMessage()['Subject'] = 'x\nBcc: victim@example.com'


def test_notifications_skipped_without_smtp():
    assert notification_service.send_email({'SMTP_HOST': ''}, 'a@b.c', 's', 'b') is False


def test_secret_key_required_outside_debug(monkeypatch):
    monkeypatch.setenv('SECRET_KEY', 'change-me')
    with pytest.raises(RuntimeError):
        _secret_key(debug=False)
    assert _secret_key(debug=True)
    monkeypatch.setenv('SECRET_KEY', 'a-real-secret')
    assert _secret_key(debug=False) == 'a-real-secret'


def test_cors_closed_by_default(client):
    r = client.get('/health', headers={'Origin': 'http://evil.example'})
    assert 'Access-Control-Allow-Origin' not in r.headers
