from database import get_engine, init_db
from sqlalchemy import text


def test_restart_does_not_reset_admin_password():
    with get_engine().begin() as conn:
        conn.execute(text("UPDATE coach SET password_hash='changed-hash' WHERE username='ecb'"))
    init_db()  # simulates an app restart
    with get_engine().begin() as conn:
        value = conn.execute(text("SELECT password_hash FROM coach WHERE username='ecb'")).scalar()
    assert value == "changed-hash"
