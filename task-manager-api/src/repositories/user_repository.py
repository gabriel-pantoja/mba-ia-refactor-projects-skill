from src.database import db
from src.models.user import User


def get(user_id):
    return db.session.get(User, user_id)


def get_by_email(email):
    return User.query.filter_by(email=email).first()


def list_all():
    return User.query.order_by(User.id).all()


def count():
    return User.query.count()


def add(user):
    db.session.add(user)


def delete(user):
    db.session.delete(user)
