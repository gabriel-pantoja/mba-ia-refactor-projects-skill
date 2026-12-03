import logging

from src.config.constants import DEFAULT_PRIORITY, MAX_TASK_DESCRIPTION_LENGTH, PRIVILEGED_ROLES, STATUS_DONE, STATUS_PENDING
from src.database import commit, transaction
from src.errors import ForbiddenError, NotFoundError, ValidationError
from src.models.task import Task
from src.repositories import category_repository, task_repository, user_repository
from src.services import validation
from src.utils.clock import utcnow

logger = logging.getLogger(__name__)


def list_tasks(limit=None, offset=None):
    limit, offset = validation.pagination(limit, offset)
    return task_repository.list_all_with_relations(limit, offset)


def get_task(task_id):
    task = task_repository.get(task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    return task


def search_tasks(text, status, priority, user_id, limit=None, offset=None):
    priority = validation.int_param(priority, 'Prioridade inválida') if priority else None
    user_id = validation.int_param(user_id, 'user_id inválido') if user_id else None
    limit, offset = validation.pagination(limit, offset)
    return task_repository.search(text, status, priority, user_id, limit, offset)


def _ensure_user(user_id):
    user = user_repository.get(user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')
    return user


def _ensure_category(category_id):
    if not category_repository.get(category_id):
        raise NotFoundError('Categoria não encontrada')


def _ensure_can_edit(task, actor):
    """Admin/manager edit anything; others only tasks assigned to them (or unassigned ones)."""
    if actor.role in PRIVILEGED_ROLES or task.user_id is None or task.user_id == actor.id:
        return
    raise ForbiddenError('Você só pode alterar tasks atribuídas a você')


def _description(data, default=''):
    return validation.description(data.get('description', default), MAX_TASK_DESCRIPTION_LENGTH)


def create_task(data, notifier=None):
    validation.require_body(data)
    if not data.get('title'):
        raise ValidationError('Título é obrigatório')
    title = validation.title(data['title'])
    status = validation.status(data.get('status', STATUS_PENDING))
    priority = validation.priority(data.get('priority', DEFAULT_PRIORITY))
    user_id = validation.reference_id(data.get('user_id'), 'user_id')
    category_id = validation.reference_id(data.get('category_id'), 'category_id')
    due_date = validation.due_date(data.get('due_date'), 'Formato de data inválido. Use YYYY-MM-DD')
    tags = validation.tags(data.get('tags')) or None

    assignee = _ensure_user(user_id) if user_id else None
    if category_id:
        _ensure_category(category_id)

    task = Task(title=title, description=_description(data), status=status, priority=priority,
                user_id=user_id, category_id=category_id, due_date=due_date, tags=tags)
    with transaction('Erro ao criar task'):
        task_repository.add(task)
    logger.info('Task created: id=%s', task.id)
    if assignee and notifier:
        notifier(assignee, task)
    return task


def update_task(task_id, data, actor, notifier=None):
    task = get_task(task_id)
    _ensure_can_edit(task, actor)
    validation.require_body(data)

    if 'title' in data:
        task.title = validation.title(data['title'])
    if 'description' in data:
        task.description = _description(data, None)
    if 'status' in data:
        task.status = validation.status(data['status'])
    if 'priority' in data:
        task.priority = validation.priority(data['priority'])

    new_assignee = None
    if 'user_id' in data:
        user_id = validation.reference_id(data['user_id'], 'user_id')
        if user_id:
            user = _ensure_user(user_id)
            new_assignee = user if user_id != task.user_id else None
        task.user_id = user_id
    if 'category_id' in data:
        category_id = validation.reference_id(data['category_id'], 'category_id')
        if category_id:
            _ensure_category(category_id)
        task.category_id = category_id
    if 'due_date' in data:
        task.due_date = validation.due_date(data['due_date'], 'Formato de data inválido')
    if 'tags' in data:
        task.tags = validation.tags(data['tags'])

    task.updated_at = utcnow()
    commit('Erro ao atualizar')
    logger.info('Task updated: id=%s', task.id)
    if new_assignee and notifier:
        notifier(new_assignee, task)
    return task


def delete_task(task_id):
    task = get_task(task_id)
    with transaction('Erro ao deletar'):
        task_repository.delete(task)
    logger.info('Task deleted: id=%s', task_id)


def stats():
    now = utcnow()
    total = task_repository.count()
    by_status = task_repository.count_by_status()
    done = by_status.get(STATUS_DONE, 0)
    return {
        'total': total,
        'pending': by_status.get(STATUS_PENDING, 0),
        'in_progress': by_status.get('in_progress', 0),
        'done': done,
        'cancelled': by_status.get('cancelled', 0),
        'overdue': task_repository.count_overdue(now),
        'completion_rate': completion_rate(done, total),
    }


def completion_rate(part, total):
    return round((part / total) * 100, 2) if total > 0 else 0
