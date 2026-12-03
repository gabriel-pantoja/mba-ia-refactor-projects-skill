from werkzeug.security import check_password_hash, generate_password_hash

from src.config.constants import ADMIN_ROLE, DEFAULT_ROLE, MANAGER_ROLE, USER_ROLES
from src.database import db
from src.utils.clock import utcnow


class User(db.Model):
    __tablename__ = 'users'

    __table_args__ = (
        db.CheckConstraint('role IN (%s)' % ','.join(f"'{r}'" for r in USER_ROLES), name='ck_users_role'),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        """Public representation: never includes the password hash."""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, pwd):
        self.password = generate_password_hash(pwd)

    def check_password(self, pwd):
        return check_password_hash(self.password, pwd)

    def is_admin(self):
        return self.role == ADMIN_ROLE

    def is_manager(self):
        return self.role == MANAGER_ROLE
