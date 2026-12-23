"""Send one plain test email through Resend, to check RESEND_API_KEY and EMAIL_FROM in backend/.env.

Usage, from the backend folder:  .venv\\Scripts\\python.exe send_test_email.py you@example.com

With EMAIL_FROM=onboarding@resend.dev, only your own Resend account's address receives it.
"""

import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from fastapi import HTTPException  # noqa: E402

from emailer import send_email  # noqa: E402


async def main(to: str) -> int:
    try:
        email_id = await send_email(to=[to], subject="Test email from your radar",
                                    html="<p>This is a test. If you can read it, email is set up.</p>")
    except HTTPException as exc:
        print(f"Not sent: {exc.detail}. Check RESEND_API_KEY and EMAIL_FROM in backend/.env, and any error above.")
        return 1
    print(f"Sent. Resend email id: {email_id}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or "@" not in sys.argv[1]:
        print("Usage: python send_test_email.py you@example.com")
        sys.exit(2)
    import logging

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    sys.exit(asyncio.run(main(sys.argv[1])))
