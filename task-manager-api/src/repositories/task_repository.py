from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from src.config.constants import CLOSED_STATUSES, STATUS_DONE
from src.database import db
from src.models.task import Task


def get(task_id):
    return db.session.get(Task, task_id)


def _page(query, limit, offset):
    query = query.order_by(Task.id)
    if limit is not None:
        query = query.limit(limit).offset(offset or 0)
    return query.all()


def _escape_like(text):
    return text.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')


def list_all_with_relations(limit=None, offset=0):
    query = Task.query.options(joinedload(Task.user), joinedload(Task.category))
    return _page(query, limit, offset)


def list_by_user(user_id, limit=None, offset=0):
    return _page(Task.query.filter_by(user_id=user_id), limit, offset)


def search(text=None, status=None, priority=None, user_id=None, limit=None, offset=0):
    query = Task.query
    if text:
        pattern = f'%{_escape_like(text)}%'
        query = query.filter(db.or_(Task.title.like(pattern, escape='\\'),
                                    Task.description.like(pattern, escape='\\')))
    if status:
        query = query.filter(Task.status == status)
    if priority is not None:
        query = query.filter(Task.priority == priority)
    if user_id is not None:
        query = query.filter(Task.user_id == user_id)
    return _page(query, limit, offset)


def _scoped(query, user_id):
    return query.filter(Task.user_id == user_id) if user_id is not None else query


def count(user_id=None):
    return _scoped(Task.query, user_id).count()


def count_by_status(user_id=None):
    rows = _scoped(db.session.query(Task.status, func.count(Task.id)), user_id).group_by(Task.status).all()
    return dict(rows)


def count_by_priority(user_id=None):
    rows = _scoped(db.session.query(Task.priority, func.count(Task.id)), user_id).group_by(Task.priority).all()
    return dict(rows)


def _overdue_filter(now):
    return db.and_(Task.due_date.isnot(None), Task.due_date < now, Task.status.notin_(CLOSED_STATUSES))


def count_overdue(now, user_id=None):
    return _scoped(Task.query, user_id).filter(_overdue_filter(now)).count()


def list_overdue(now):
    return Task.query.filter(_overdue_filter(now)).order_by(Task.id).all()


def count_created_since(since):
    return Task.query.filter(Task.created_at >= since).count()


def count_done_updated_since(since):
    return Task.query.filter(Task.status == STATUS_DONE, Task.updated_at >= since).count()


def stats_by_user():
    """Returns {user_id: (total, completed)} in a single aggregated query."""
    completed = func.sum(case((Task.status == STATUS_DONE, 1), else_=0))
    rows = db.session.query(Task.user_id, func.count(Task.id), completed).group_by(Task.user_id).all()
    return {user_id: (total, int(done or 0)) for user_id, total, done in rows}


def count_by_user():
    return {user_id: total for user_id, (total, _) in stats_by_user().items()}


def count_by_category():
    rows = db.session.query(Task.category_id, func.count(Task.id)).group_by(Task.category_id).all()
    return dict(rows)


def add(task):
    db.session.add(task)


def delete(task):
    db.session.delete(task)


def delete_by_user(user_id):
    Task.query.filter_by(user_id=user_id).delete(synchronize_session=False)


def unset_category(category_id):
    Task.query.filter_by(category_id=category_id).update({Task.category_id: None}, synchronize_session=False)
