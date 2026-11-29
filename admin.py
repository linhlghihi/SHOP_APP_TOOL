"""Create or reset the sole administrator from a trusted local terminal."""
import secrets
import sys
from contextlib import closing

from dashboard import database, init_db, password_hasher


def main():
    init_db()
    key = "shop_" + secrets.token_urlsafe(32)
    hashed = password_hasher.hash(key)
    with closing(database()) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO admin VALUES (1,?,?)", ("admin", hashed))
        conn.execute("DELETE FROM sessions")
        conn.execute("DELETE FROM login_attempts")
    print("Admin key (chỉ hiện lần này, hãy lưu trong trình quản lý mật khẩu):")
    print(key)
    print("Đã thu hồi các phiên đăng nhập cũ.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, EOFError, KeyboardInterrupt) as exc:
        print(f"Không thay đổi tài khoản: {exc}", file=sys.stderr)
        sys.exit(1)
