import logging

from src.config.constants import DEFAULT_COLOR, MAX_CATEGORY_DESCRIPTION_LENGTH
from src.database import commit, transaction
from src.errors import ConflictError, NotFoundError
from src.models.category import Category
from src.repositories import category_repository, task_repository
from src.services import validation

logger = logging.getLogger(__name__)


def list_categories_with_task_counts():
    counts = task_repository.count_by_category()
    return [(c, counts.get(c.id, 0)) for c in category_repository.list_all()]


CATEGORY_CONFLICT = 'Categoria já cadastrada'


def _ensure_name_free(name, current_id=None):
    existing = category_repository.get_by_name(name)
    if existing and existing.id != current_id:
        raise ConflictError(CATEGORY_CONFLICT)


def get_category(category_id):
    category = category_repository.get(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def create_category(data):
    validation.require_body(data)
    name = validation.name(data.get('name'), 'Nome é obrigatório')
    color = validation.color(data.get('color', DEFAULT_COLOR))
    description = validation.description(data.get('description', ''), MAX_CATEGORY_DESCRIPTION_LENGTH)
    _ensure_name_free(name)
    category = Category(name=name, description=description, color=color)
    with transaction('Erro ao criar categoria', CATEGORY_CONFLICT):
        category_repository.add(category)
    return category


def update_category(category_id, data):
    category = get_category(category_id)
    validation.require_body(data)
    if 'name' in data:
        category.name = validation.name(data['name'], 'Nome é obrigatório')
        _ensure_name_free(category.name, category.id)
    if 'description' in data:
        category.description = validation.description(data['description'], MAX_CATEGORY_DESCRIPTION_LENGTH)
    if 'color' in data:
        category.color = validation.color(data['color'])
    commit('Erro ao atualizar', CATEGORY_CONFLICT)
    return category


def delete_category(category_id):
    category = get_category(category_id)
    with transaction('Erro ao deletar'):
        task_repository.unset_category(category_id)
        category_repository.delete(category)
    logger.info('Category deleted: id=%s', category_id)
