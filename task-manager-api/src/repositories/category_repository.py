from src.database import db
from src.models.category import Category


def get(category_id):
    return db.session.get(Category, category_id)


def get_by_name(name):
    return Category.query.filter_by(name=name).first()


def list_all():
    return Category.query.order_by(Category.id).all()


def count():
    return Category.query.count()


def add(category):
    db.session.add(category)


def delete(category):
    db.session.delete(category)
