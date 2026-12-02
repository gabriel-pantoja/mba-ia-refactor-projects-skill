"""Input validation rules, independent of Flask."""
import re
from datetime import datetime

from src.config.constants import (
    COLOR_LENGTH, DATE_FORMAT, MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH,
    MIN_PRIORITY, MIN_TITLE_LENGTH, TASK_STATUSES, USER_ROLES,
)
from src.errors import ValidationError

EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$')


def require_body(data):
    if not data or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data


def title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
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
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(t, str) for t in value):
        return ','.join(value)
    raise ValidationError('Tags inválidas')


def email(value):
    if not isinstance(value, str) or not EMAIL_PATTERN.match(value):
        raise ValidationError('Email inválido')
    return value


def password(value, message):
    if not isinstance(value, str) or len(value) < MIN_PASSWORD_LENGTH:
        raise ValidationError(message)
    return value


def role(value):
    if value not in USER_ROLES:
        raise ValidationError('Role inválido')
    return value


def color(value):
    if not isinstance(value, str) or len(value) != COLOR_LENGTH or not value.startswith('#'):
        raise ValidationError('Cor inválida')
    return value


def name(value, message):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(message)
    return value
