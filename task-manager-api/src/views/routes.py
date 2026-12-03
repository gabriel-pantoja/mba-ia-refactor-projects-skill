"""URL -> controller mapping. No logic here besides attaching route-level auth.

Access rules:
  public ........ /, /health, POST /login, POST /users (role other than 'user' needs an admin token)
  authenticated . every other route
  admin/manager . POST/PUT /categories, GET /reports/summary
  admin ......... GET /users, DELETE /users|/tasks|/categories
  self or admin . GET /users/<id>, /users/<id>/tasks, /reports/user/<id>, PUT /users/<id>
  assignee/admin/manager . PUT /tasks/<id> (enforced in the service)
"""
from flask import Blueprint

from src.config.constants import ADMIN_ROLE, PRIVILEGED_ROLES
from src.controllers import (
    category_controller, report_controller, system_controller, task_controller, user_controller,
)
from src.middlewares.auth import optional_auth, require_admin, require_auth, require_roles, require_self_or_roles
from src.middlewares.rate_limit import limit_login

system_bp = Blueprint('system', __name__)
system_bp.add_url_rule('/', 'index', system_controller.index, methods=['GET'])
system_bp.add_url_rule('/health', 'health', system_controller.health, methods=['GET'])

task_bp = Blueprint('tasks', __name__)
task_bp.add_url_rule('/tasks', 'list_tasks', require_auth(task_controller.list_tasks), methods=['GET'])
task_bp.add_url_rule('/tasks', 'create_task', require_auth(task_controller.create_task), methods=['POST'])
task_bp.add_url_rule('/tasks/search', 'search_tasks', require_auth(task_controller.search_tasks), methods=['GET'])
task_bp.add_url_rule('/tasks/stats', 'task_stats', require_auth(task_controller.task_stats), methods=['GET'])
task_bp.add_url_rule('/tasks/<int:task_id>', 'get_task', require_auth(task_controller.get_task), methods=['GET'])
task_bp.add_url_rule('/tasks/<int:task_id>', 'update_task', require_auth(task_controller.update_task), methods=['PUT'])
task_bp.add_url_rule('/tasks/<int:task_id>', 'delete_task', require_admin(task_controller.delete_task), methods=['DELETE'])

user_bp = Blueprint('users', __name__)
user_bp.add_url_rule('/users', 'list_users', require_admin(user_controller.list_users), methods=['GET'])
user_bp.add_url_rule('/users', 'create_user', optional_auth(user_controller.create_user), methods=['POST'])
user_bp.add_url_rule('/users/<int:user_id>', 'get_user',
                     require_self_or_roles('user_id', ADMIN_ROLE)(user_controller.get_user), methods=['GET'])
user_bp.add_url_rule('/users/<int:user_id>', 'update_user', require_auth(user_controller.update_user), methods=['PUT'])
user_bp.add_url_rule('/users/<int:user_id>', 'delete_user', require_admin(user_controller.delete_user), methods=['DELETE'])
user_bp.add_url_rule('/users/<int:user_id>/tasks', 'get_user_tasks',
                     require_self_or_roles('user_id', ADMIN_ROLE)(user_controller.get_user_tasks), methods=['GET'])
user_bp.add_url_rule('/login', 'login', limit_login(user_controller.login), methods=['POST'])

report_bp = Blueprint('reports', __name__)
report_bp.add_url_rule('/reports/summary', 'summary_report',
                       require_roles(*PRIVILEGED_ROLES)(report_controller.summary_report), methods=['GET'])
report_bp.add_url_rule('/reports/user/<int:user_id>', 'user_report',
                       require_self_or_roles('user_id', ADMIN_ROLE)(report_controller.user_report), methods=['GET'])

category_bp = Blueprint('categories', __name__)
category_bp.add_url_rule('/categories', 'list_categories', require_auth(category_controller.list_categories), methods=['GET'])
category_bp.add_url_rule('/categories', 'create_category',
                         require_roles(*PRIVILEGED_ROLES)(category_controller.create_category), methods=['POST'])
category_bp.add_url_rule('/categories/<int:cat_id>', 'update_category',
                         require_roles(*PRIVILEGED_ROLES)(category_controller.update_category), methods=['PUT'])
category_bp.add_url_rule('/categories/<int:cat_id>', 'delete_category',
                         require_admin(category_controller.delete_category), methods=['DELETE'])


def register_routes(app):
    for blueprint in (system_bp, task_bp, user_bp, report_bp, category_bp):
        app.register_blueprint(blueprint)
