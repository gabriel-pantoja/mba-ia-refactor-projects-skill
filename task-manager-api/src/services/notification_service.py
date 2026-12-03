"""Email notifications. Sends via SMTP only when SMTP_HOST is configured; otherwise logs.

Messages are built with EmailMessage (header values containing newlines are rejected) and
delivered on a background thread so a slow SMTP server never blocks a request.
"""
import logging
import smtplib
import threading
from email.message import EmailMessage

logger = logging.getLogger(__name__)

SMTP_TIMEOUT_SECONDS = 10


def smtp_settings(config):
    return {key: config.get(key) for key in ('SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD')}


def _deliver(smtp, to, subject, body):
    try:
        message = EmailMessage()
        message['Subject'] = subject
        message['From'] = smtp['SMTP_USER']
        message['To'] = to
        message.set_content(body)
        with smtplib.SMTP(smtp['SMTP_HOST'], smtp['SMTP_PORT'], timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.starttls()
            server.login(smtp['SMTP_USER'], smtp['SMTP_PASSWORD'])
            server.send_message(message)
        logger.info('Notification email sent: %s', subject)
        return True
    except Exception:
        logger.exception('Failed to send notification email')
        return False


def send_email(smtp, to, subject, body, background=True):
    if not smtp.get('SMTP_HOST'):
        logger.info('SMTP not configured; notification skipped: %s', subject)
        return False
    if not background:
        return _deliver(smtp, to, subject, body)
    threading.Thread(target=_deliver, args=(smtp, to, subject, body), daemon=True).start()
    return True


def notify_task_assigned(user, task, smtp):
    subject = f'Nova task atribuída: {task.title}'
    body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
            f'Prioridade: {task.priority}\nStatus: {task.status}')
    return send_email(smtp, user.email, subject, body)
