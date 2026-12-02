import logging

from src.config.constants import DEFAULT_COLOR
from src.database import transaction
from src.errors import NotFoundError
from src.models.category import Category
from src.repositories import category_repository, task_repository
from src.services import validation

logger = logging.getLogger(__name__)


def list_categories_with_task_counts():
    counts = task_repository.count_by_category()
    return [(c, counts.get(c.id, 0)) for c in category_repository.list_all()]


def get_category(category_id):
    category = category_repository.get(category_id)
    if not category:
        raise NotFoundError('Categoria não encontrada')
    return category


def create_category(data):
    validation.require_body(data)
    name = validation.name(data.get('name'), 'Nome é obrigatório')
    color = validation.color(data.get('color', DEFAULT_COLOR))
    category = Category(name=name, description=data.get('description', ''), color=color)
    with transaction('Erro ao criar categoria'):
        category_repository.add(category)
    return category


def update_category(category_id, data):
    category = get_category(category_id)
    validation.require_body(data)
    if 'name' in data:
        category.name = validation.name(data['name'], 'Nome é obrigatório')
    if 'description' in data:
        category.description = data['description']
    if 'color' in data:
        category.color = validation.color(data['color'])
    with transaction('Erro ao atualizar'):
        pass
    return category


def delete_category(category_id):
    category = get_category(category_id)
    with transaction('Erro ao deletar'):
        task_repository.unset_category(category_id)
        category_repository.delete(category)
    logger.info('Category deleted: id=%s', category_id)
