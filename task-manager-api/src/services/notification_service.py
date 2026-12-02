"""Email notifications. Sends via SMTP only when SMTP_HOST is configured; otherwise logs."""
import logging
import smtplib

from flask import current_app

logger = logging.getLogger(__name__)


def send_email(to, subject, body):
    config = current_app.config
    host = config.get('SMTP_HOST')
    if not host:
        logger.info('SMTP not configured; notification skipped: %s', subject)
        return False
    try:
        with smtplib.SMTP(host, config['SMTP_PORT'], timeout=10) as server:
            server.starttls()
            server.login(config['SMTP_USER'], config['SMTP_PASSWORD'])
            server.sendmail(config['SMTP_USER'], to, f'Subject: {subject}\n\n{body}')
        logger.info('Notification email sent: %s', subject)
        return True
    except Exception:
        logger.exception('Failed to send notification email')
        return False


def notify_task_assigned(user, task):
    subject = f'Nova task atribuída: {task.title}'
    body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f'Prioridade: {task.priority}\nStatus: {task.status}')
    return send_email(user.email, subject, body)
