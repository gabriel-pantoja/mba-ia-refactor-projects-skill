import logging

from src.config.constants import ADMIN_ROLE, DEFAULT_ROLE, MIN_PASSWORD_LENGTH
from src.database import commit, transaction
from src.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from src.models.user import User
from src.repositories import task_repository, user_repository
from src.services import validation

logger = logging.getLogger(__name__)

ADMIN_ONLY_MESSAGE = 'Apenas administradores podem realizar esta ação'
EMAIL_CONFLICT = 'Email já cadastrado'
LAST_ADMIN_MESSAGE = 'Não é possível remover, desativar ou rebaixar o último administrador'


def list_users_with_task_counts(limit=None, offset=None):
    limit, offset = validation.pagination(limit, offset)
    counts = task_repository.count_by_user()
    return [(u, counts.get(u.id, 0)) for u in user_repository.list_all(limit, offset)]


def get_user(user_id):
    user = user_repository.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def get_user_with_tasks(user_id, limit=None, offset=None):
    user = get_user(user_id)
    limit, offset = validation.pagination(limit, offset)
    return user, task_repository.list_by_user(user_id, limit, offset)


def create_user(data, actor=None):
    validation.require_body(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    role = data.get('role', DEFAULT_ROLE)

    if not name:
        raise ValidationError('Nome é obrigatório')
    validation.name(name, 'Nome inválido')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    validation.email(email)
    validation.password(password, f'Senha deve ter no mínimo {MIN_PASSWORD_LENGTH} caracteres')
    if user_repository.get_by_email(email):
        raise ConflictError(EMAIL_CONFLICT)
    validation.role(role)
    if role != DEFAULT_ROLE and not (actor and actor.is_admin()):
        raise ForbiddenError(ADMIN_ONLY_MESSAGE)

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    with transaction('Erro ao criar usuário', EMAIL_CONFLICT):
        user_repository.add(user)
    logger.info('User created: id=%s', user.id)
    return user


def update_user(user_id, data, actor):
    user = get_user(user_id)
    if not (actor.is_admin() or actor.id == user.id):
        raise ForbiddenError(ADMIN_ONLY_MESSAGE)
    validation.require_body(data)
    if not actor.is_admin() and ('role' in data or 'active' in data):
        raise ForbiddenError(ADMIN_ONLY_MESSAGE)

    if 'name' in data:
        user.name = validation.name(data['name'], 'Nome inválido')
    if 'email' in data:
        validation.email(data['email'])
        existing = user_repository.get_by_email(data['email'])
        if existing and existing.id != user_id:
            raise ConflictError(EMAIL_CONFLICT)
        user.email = data['email']
    if 'password' in data:
        validation.password(data['password'], 'Senha muito curta')
        user.set_password(data['password'])
    new_role = validation.role(data['role']) if 'role' in data else user.role
    new_active = user.active
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Active inválido')
        new_active = data['active']
    losing_admin = user.is_admin() and user.active and (new_role != ADMIN_ROLE or not new_active)
    if losing_admin:
        _ensure_other_admin_exists()
    user.role, user.active = new_role, new_active

    commit('Erro ao atualizar', EMAIL_CONFLICT)
    return user


def _ensure_other_admin_exists():
    if user_repository.count_active_admins() <= 1:
        raise ConflictError(LAST_ADMIN_MESSAGE)


def delete_user(user_id):
    user = get_user(user_id)
    if user.is_admin() and user.active:
        _ensure_other_admin_exists()
    with transaction('Erro ao deletar'):
        task_repository.delete_by_user(user_id)
        user_repository.delete(user)
    logger.info('User deleted: id=%s', user_id)
