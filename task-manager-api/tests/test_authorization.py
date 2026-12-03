import pytest

# (method, url, body) for every protected route, and the minimum caller each one accepts.
PROTECTED = [
    ('GET', '/tasks', None), ('GET', '/tasks/stats', None), ('GET', '/tasks/search', None),
    ('POST', '/tasks', {'title': 'new task'}), ('PUT', '/tasks/1', {'title': 'edited'}),
    ('GET', '/users', None), ('GET', '/users/1', None), ('GET', '/users/1/tasks', None),
    ('PUT', '/users/1', {'name': 'x'}), ('GET', '/reports/summary', None), ('GET', '/reports/user/1', None),
    ('GET', '/categories', None), ('POST', '/categories', {'name': 'c'}), ('PUT', '/categories/1', {'name': 'c'}),
    ('DELETE', '/tasks/1', None), ('DELETE', '/users/1', None), ('DELETE', '/categories/1', None),
]


@pytest.mark.parametrize('method,url,body', PROTECTED)
def test_anonymous_gets_401(client, method, url, body):
    assert client.open(url, method=method, json=body).status_code == 401


@pytest.mark.parametrize('method,url,body', [
    ('GET', '/users', None), ('POST', '/categories', {'name': 'c'}), ('GET', '/reports/summary', None),
    ('DELETE', '/tasks/1', None), ('DELETE', '/users/1', None), ('DELETE', '/categories/1', None),
    ('GET', '/users/1', None), ('PUT', '/users/1', {'name': 'x'}),
])
def test_regular_user_gets_403(client, make_user, method, url, body):
    _, headers = make_user()
    assert client.open(url, method=method, json=body, headers=headers).status_code == 403


def test_role_escalation_blocked(client, make_user):
    user_id, headers = make_user()
    assert client.put(f'/users/{user_id}', json={'role': 'admin'}, headers=headers).status_code == 403
    signup = {'name': 'E', 'email': 'e@test.com', 'password': 'long-enough-1', 'role': 'admin'}
    assert client.post('/users', json=signup).status_code == 403
    assert client.post('/users', json=signup, headers=headers).status_code == 403


def test_admin_can_do_privileged_actions(client, admin_headers):
    assert client.get('/users', headers=admin_headers).status_code == 200
    cat = client.post('/categories', json={'name': 'ops'}, headers=admin_headers)
    assert cat.status_code == 201
    assert client.delete(f"/categories/{cat.get_json()['id']}", headers=admin_headers).status_code == 200


def test_regular_user_edits_only_own_tasks(client, admin_headers, make_user):
    me, headers = make_user()
    other, _ = make_user('other@test.com')
    mine = client.post('/tasks', json={'title': 'mine', 'user_id': me}, headers=admin_headers).get_json()['id']
    theirs = client.post('/tasks', json={'title': 'theirs', 'user_id': other}, headers=admin_headers).get_json()['id']
    assert client.put(f'/tasks/{mine}', json={'title': 'edited'}, headers=headers).status_code == 200
    assert client.put(f'/tasks/{theirs}', json={'title': 'edited'}, headers=headers).status_code == 403


def test_last_admin_is_protected(client, admin_headers):
    admin_id = client.get('/users', headers=admin_headers).get_json()[0]['id']
    assert client.delete(f'/users/{admin_id}', headers=admin_headers).status_code == 409
    assert client.put(f'/users/{admin_id}', json={'role': 'user'}, headers=admin_headers).status_code == 409


def test_no_password_in_responses(client, admin_headers, make_user):
    user_id, _ = make_user()
    for url in ('/users', f'/users/{user_id}'):
        assert 'password' not in client.get(url, headers=admin_headers).get_data(as_text=True)
