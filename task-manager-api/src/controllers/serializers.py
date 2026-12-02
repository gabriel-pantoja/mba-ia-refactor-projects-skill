"""Response shaping helpers."""


def task_detail(task):
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return data


def task_with_relations(task, now=None):
    data = task.to_dict()
    data['overdue'] = task.is_overdue(now)
    data['user_name'] = task.user.name if task.user else None
    data['category_name'] = task.category.name if task.category else None
    return data


def task_brief(task, now=None):
    return {
        'id': task.id,
        'title': task.title,
        'description': task.description,
        'status': task.status,
        'priority': task.priority,
        'created_at': str(task.created_at),
        'due_date': str(task.due_date) if task.due_date else None,
        'overdue': task.is_overdue(now),
    }


def category_with_count(category, task_count):
    data = category.to_dict()
    data['task_count'] = task_count
    return data


def user_with_count(user, task_count):
    data = user.to_dict()
    data['task_count'] = task_count
    return data


