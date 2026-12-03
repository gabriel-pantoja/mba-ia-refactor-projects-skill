from src.config.constants import ADMIN_ROLE
from src.database import db
from src.models.user import User


def get(user_id):
    return db.session.get(User, user_id)


def get_by_email(email):
    return User.query.filter_by(email=email).first()


def list_all(limit=None, offset=0):
    query = User.query.order_by(User.id)
    if limit is not None:
        query = query.limit(limit).offset(offset or 0)
    return query.all()


def count_active_admins():
    return User.query.filter_by(role=ADMIN_ROLE, active=True).count()


def count():
    return User.query.count()


def add(user):
    db.session.add(user)


def delete(user):
    db.session.delete(user)
