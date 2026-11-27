from app.core.settings import settings
from app.external import EmailNotifier, LocalStorage, Notifier, Storage, WhatsAppNotifier


def get_storage() -> Storage:
    return LocalStorage(settings.STORAGE_DIR)


def get_email_notifier() -> Notifier:
    return EmailNotifier()


def get_whatsapp_notifier() -> Notifier:
    return WhatsAppNotifier()
