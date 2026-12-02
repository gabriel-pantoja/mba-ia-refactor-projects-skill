from flask import jsonify, request

from src.controllers import serializers
from src.services import category_service


def list_categories():
    items = category_service.list_categories_with_task_counts()
    return jsonify([serializers.category_with_count(c, n) for c, n in items]), 200


def create_category():
    category = category_service.create_category(request.get_json(silent=True))
    return jsonify(category.to_dict()), 201


def update_category(cat_id):
    category = category_service.update_category(cat_id, request.get_json(silent=True))
    return jsonify(category.to_dict()), 200


def delete_category(cat_id):
    category_service.delete_category(cat_id)
    return jsonify({'message': 'Categoria deletada'}), 200
