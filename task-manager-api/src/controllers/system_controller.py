from flask import jsonify

from src.config.constants import API_VERSION
from src.utils.clock import utcnow


def health():
    return jsonify({'status': 'ok', 'timestamp': str(utcnow())}), 200


def index():
    return jsonify({'message': 'Task Manager API', 'version': API_VERSION}), 200
