from .models import Notification


def send_notification(recipient, title, text, url=''):
    Notification.objects.create(recipient=recipient, title=title, text=text, url=url)
