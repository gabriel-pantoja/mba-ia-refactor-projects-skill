from flask import jsonify, request

from src.controllers import serializers
from src.services import task_service
from src.utils.clock import utcnow


def list_tasks():
    now = utcnow()
    return jsonify([serializers.task_with_relations(t, now) for t in task_service.list_tasks()]), 200


def get_task(task_id):
    return jsonify(serializers.task_detail(task_service.get_task(task_id))), 200


def create_task():
    task = task_service.create_task(request.get_json(silent=True))
    return jsonify(task.to_dict()), 201


def update_task(task_id):
    task = task_service.update_task(task_id, request.get_json(silent=True))
    return jsonify(task.to_dict()), 200


def delete_task(task_id):
    task_service.delete_task(task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = task_service.search_tasks(
        request.args.get('q', ''),
        request.args.get('status', ''),
        request.args.get('priority', ''),
        request.args.get('user_id', ''),
    )
    return jsonify([t.to_dict() for t in tasks]), 200


def task_stats():
    return jsonify(task_service.stats()), 200
