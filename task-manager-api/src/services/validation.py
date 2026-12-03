"""Input validation rules, independent of Flask."""
import re
from datetime import datetime

from src.config.constants import (
    COLOR_LENGTH, DATE_FORMAT, DEFAULT_PAGE_SIZE, MAX_NAME_LENGTH, MAX_PAGE_SIZE, MAX_PRIORITY,
    MAX_TAGS_LENGTH, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH,
    TASK_STATUSES, USER_ROLES,
)
from src.errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')
CONTROL_CHARS = re.compile(r'[\x00-\x1f\x7f]')


def require_body(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if CONTROL_CHARS.search(value):
        raise ValidationError('Título contém caracteres inválidos')
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def status(value):
    if value not in TASK_STATUSES:
        raise ValidationError('Status inválido')
    return value


def priority(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError('Prioridade inválida')
    if value < MIN_PRIORITY or value > MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return value


def int_param(value, error_message):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def pagination(limit, offset):
    """Optional ?limit/?offset query params -> (limit, offset) with a capped page size."""
    limit = int_param(limit, 'limit inválido') if limit not in (None, '') else DEFAULT_PAGE_SIZE
    offset = int_param(offset, 'offset inválido') if offset not in (None, '') else 0
    if limit < 1 or offset < 0:
        raise ValidationError('limit/offset inválidos')
    return min(limit, MAX_PAGE_SIZE), offset


def reference_id(value, field):
    """Optional foreign-key id: falsy -> None, otherwise must be an int."""
    if not value:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f'{field} inválido')
    return value


def due_date(value, error_message):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        raise ValidationError(error_message)


def tags(value):
    if value is None:
        return None
    if isinstance(value, list) and all(isinstance(t, str) for t in value):
        value = ','.join(value)
    if not isinstance(value, str):
        raise ValidationError('Tags inválidas')
    if len(value) > MAX_TAGS_LENGTH:
        raise ValidationError('Tags muito longas')
    return value


def description(value, max_length, message='Descrição inválida'):
    """Optional free text: None or a string up to max_length."""
    if value is None:
        return None
    if not isinstance(value, str) or len(value) > max_length:
        raise ValidationError(message)
    return value


def email(value):
    if not isinstance(value, str) or len(value) > 150 or not EMAIL_PATTERN.match(value):
        raise ValidationError('Email inválido')
    return value


def password(value, message):
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return value


def role(value):
    if not isinstance(value, str) or value not in USER_ROLES:
        raise ValidationError('Role inválido')
    return value


def color(value):
    if not isinstance(value, str) or len(value) != COLOR_LENGTH or not value.startswith('#'):
        raise ValidationError('Cor inválida')
    return value


def name(value, message, max_length=MAX_NAME_LENGTH):
    if not isinstance(value, str) or not value.strip() or len(value) > max_length:
        raise ValidationError(message)
    return value
