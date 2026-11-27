"""Send one test message with the current SMTP settings.

Usage: python -m app.jobs.test_mail someone@example.org
"""
import asyncio
import sys

from app.core.settings import settings
from app.external import EmailNotifier


async def main(recipient: str) -> None:
    print(
        f"host={settings.SMTP_HOST!r} port={settings.SMTP_PORT} security={settings.SMTP_SECURITY} "
        f"user={settings.SMTP_USER!r} from={settings.SMTP_FROM or settings.SMTP_USER!r}"
    )
    await EmailNotifier().send(recipient, "Проверка почты StudDocs: письмо отправлено.", "StudDocs: тест")
    print("sent")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m app.jobs.test_mail <recipient>")
    asyncio.run(main(sys.argv[1]))
