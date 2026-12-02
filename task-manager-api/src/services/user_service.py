import logging

from src.database import transaction
from src.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from src.models.user import User
from src.repositories import task_repository, user_repository
from src.services import validation

logger = logging.getLogger(__name__)

ADMIN_ONLY_MESSAGE = 'Apenas administradores podem realizar esta ação'


def list_users_with_task_counts():
    counts = task_repository.count_by_user()
    return [(u, counts.get(u.id, 0)) for u in user_repository.list_all()]


def get_user(user_id):
    user = user_repository.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def get_user_with_tasks(user_id):
    user = get_user(user_id)
    return user, task_repository.list_by_user(user_id)


def create_user(data, actor=None):
    validation.require_body(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    role = data.get('role', 'user')

    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    validation.email(email)
    validation.password(password, 'Senha deve ter no mínimo 4 caracteres')
    if user_repository.get_by_email(email):
        raise ConflictError('Email já cadastrado')
    validation.role(role)
    if role != 'user' and not (actor and actor.is_admin()):
        raise ForbiddenError(ADMIN_ONLY_MESSAGE)

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    with transaction('Erro ao criar usuário'):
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
            raise ConflictError('Email já cadastrado')
        user.email = data['email']
    if 'password' in data:
        validation.password(data['password'], 'Senha muito curta')
        user.set_password(data['password'])
    if 'role' in data:
        user.role = validation.role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Active inválido')
        user.active = data['active']

    with transaction('Erro ao atualizar'):
        pass
    return user


def delete_user(user_id):
    user = get_user(user_id)
    with transaction('Erro ao deletar'):
        task_repository.delete_by_user(user_id)
        user_repository.delete(user)
    logger.info('User deleted: id=%s', user_id)
