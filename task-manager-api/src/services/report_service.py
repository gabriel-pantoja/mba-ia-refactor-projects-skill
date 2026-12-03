from datetime import timedelta

from src.config.constants import HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_DAYS, STATUS_DONE, STATUS_PENDING, TASK_STATUSES
from src.repositories import category_repository, task_repository, user_repository
from src.services.task_service import completion_rate
from src.services.user_service import get_user
from src.utils.clock import utcnow


def summary():
    now = utcnow()
    by_status = task_repository.count_by_status()
    by_priority = task_repository.count_by_priority()
    overdue = task_repository.list_overdue(now)
    since = now - timedelta(days=RECENT_DAYS)
    stats_by_user = task_repository.stats_by_user()

    user_productivity = []
    for user in user_repository.list_all():
        total, completed = stats_by_user.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': completion_rate(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': task_repository.count(),
            'total_users': user_repository.count(),
            'total_categories': category_repository.count(),
        },
        'tasks_by_status': {s: by_status.get(s, 0) for s in TASK_STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue),
            'tasks': [{
                'id': t.id,
                'title': t.title,
                'due_date': str(t.due_date),
                'days_overdue': (now - t.due_date).days,
            } for t in overdue],
        },
        'recent_activity': {
            'tasks_created_last_7_days': task_repository.count_created_since(since),
            'tasks_completed_last_7_days': task_repository.count_done_updated_since(since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user_id):
    user = get_user(user_id)
    by_status = task_repository.count_by_status(user_id)
    by_priority = task_repository.count_by_priority(user_id)
    total = task_repository.count(user_id)
    done = by_status.get(STATUS_DONE, 0)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': done,
            'pending': by_status.get(STATUS_PENDING, 0),
            'in_progress': by_status.get('in_progress', 0),
            'cancelled': by_status.get('cancelled', 0),
            'overdue': task_repository.count_overdue(utcnow(), user_id),
            'high_priority': sum(n for level, n in by_priority.items() if level <= HIGH_PRIORITY_MAX),
            'completion_rate': completion_rate(done, total),
        },
    }
