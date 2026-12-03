from flask import current_app, g, jsonify, request

from src.controllers import serializers
from src.services import auth_service, user_service
from src.services.validation import require_body
from src.utils.clock import utcnow


def list_users():
    users = user_service.list_users_with_task_counts(request.args.get('limit'), request.args.get('offset'))
    return jsonify([serializers.user_with_count(u, n) for u, n in users]), 200


def get_user(user_id):
    user, tasks = user_service.get_user_with_tasks(user_id, request.args.get('limit'), request.args.get('offset'))
    data = user.to_dict()
    data['tasks'] = [t.to_dict() for t in tasks]
    return jsonify(data), 200


def create_user():
    user = user_service.create_user(request.get_json(silent=True), actor=g.get('current_user'))
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    user = user_service.update_user(user_id, request.get_json(silent=True), g.current_user)
    return jsonify(user.to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    _, tasks = user_service.get_user_with_tasks(user_id, request.args.get('limit'), request.args.get('offset'))
    now = utcnow()
    return jsonify([serializers.task_brief(t, now) for t in tasks]), 200


def login():
    data = require_body(request.get_json(silent=True))
    user, token = auth_service.login(data.get('email'), data.get('password'), current_app.config['SECRET_KEY'])
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': token,
    }), 200
