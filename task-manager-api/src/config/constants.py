"""Domain constants (statuses, roles, limits)."""

TASK_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
CLOSED_STATUSES = ('done', 'cancelled')
USER_ROLES = ('user', 'admin', 'manager')
ADMIN_ROLE = 'admin'

MIN_TITLE_LENGTH = 3
MAX_TITLE_LENGTH = 200
MIN_PRIORITY = 1
MAX_PRIORITY = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}

MIN_PASSWORD_LENGTH = 4
DEFAULT_COLOR = '#000000'
COLOR_LENGTH = 7
DATE_FORMAT = '%Y-%m-%d'
RECENT_DAYS = 7
API_VERSION = '1.0'
