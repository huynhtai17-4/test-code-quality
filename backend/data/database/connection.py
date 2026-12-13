"""Module quản lý kết nối cơ sở dữ liệu MySQL qua Connection Pool."""

from __future__ import annotations

import logging
import threading
from contextlib import contextmanager
from typing import Any, Generator

import mysql.connector
from mysql.connector import errorcode
from mysql.connector.pooling import MySQLConnectionPool

from backend.config import DB_CONFIG
from backend.data.database.migrations import chay_cap_nhat_csdl

logger = logging.getLogger(__name__)

POOL_SIZE: int = 5
POOL_NAME: str = "code_quality_pool"

_POOL_LOCK = threading.Lock()
_POOL_STATE: dict[str, Any] = {"pool": None}
_MYSQL_MIGRATED: bool = False


def lay_pool_ket_noi() -> MySQLConnectionPool:
    """Khởi tạo hoặc trả về MySQLConnectionPool hiện có cho MySQL."""
    pool = _POOL_STATE["pool"]
    if pool is None:
        with _POOL_LOCK:
            pool = _POOL_STATE["pool"]
            if pool is None:
                pool = MySQLConnectionPool(
                    pool_name=POOL_NAME,
                    pool_size=POOL_SIZE,
                    pool_reset_session=True,
                    **DB_CONFIG,
                )
                _POOL_STATE["pool"] = pool
    return pool


@contextmanager
def lay_ket_noi_mysql() -> Generator[Any, None, None]:
    """Context manager cung cấp kết nối MySQL an toàn theo luồng từ Connection Pool."""
    global _MYSQL_MIGRATED  # pylint: disable=global-statement
    conn = None
    try:
        pool = lay_pool_ket_noi()
        conn = pool.get_connection()
        if not _MYSQL_MIGRATED:
            with _POOL_LOCK:
                if not _MYSQL_MIGRATED:
                    chay_cap_nhat_csdl(conn=conn)
                    _MYSQL_MIGRATED = True
        yield conn
    finally:
        if conn is not None:
            conn.close()


def _in_loi_ket_noi_mysql(
    err: mysql.connector.Error,
    target_host: str,
    target_port: int,
    target_user: str,
    target_db: str,
) -> None:
    """In thông báo chi tiết theo mã lỗi kết nối MySQL."""
    print("[-] Kết nối MySQL thất bại!")
    if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
        print(f"-> NGUYÊN NHÂN: Sai tên đăng nhập (user='{target_user}') hoặc mật khẩu.")
    elif err.errno == errorcode.ER_BAD_DB_ERROR:
        print(f"-> NGUYÊN NHÂN: Cơ sở dữ liệu '{target_db}' chưa tồn tại trên MySQL Server.")
    elif err.errno in (errorcode.CR_CONN_HOST_ERROR, errorcode.CR_CONNECTION_ERROR):
        print(f"-> NGUYÊN NHÂN: Không thể kết nối MySQL tại {target_host}:{target_port}.")
    else:
        print(f"-> NGUYÊN NHÂN: Lỗi kết nối MySQL: {err}")


def kiem_tra_ket_noi_mysql() -> bool:
    """Kiểm tra kết nối và tính sẵn sàng của cơ sở dữ liệu MySQL."""
    target_host = DB_CONFIG.get("host", "127.0.0.1")
    target_port = DB_CONFIG.get("port", 3306)
    target_user = DB_CONFIG.get("user", "root")
    target_db = DB_CONFIG.get("database", "")
    print("[*] Kiểm tra kết nối CSDL (MYSQL):")
    print(f"    - Host: {target_host}:{target_port} | User: {target_user} | DB: {target_db}")

    conn = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        if not conn.is_connected():
            print("[-] Không thể thiết lập kết nối tới MySQL Server.")
            return False

        cursor = conn.cursor()
        try:
            cursor.execute("SELECT DATABASE(), VERSION();")
            current_db, full_version = cursor.fetchone()
        finally:
            cursor.close()

        print(f"[+] Kết nối MySQL thành công! (Version: {full_version}, DB: {current_db})")
        pool = lay_pool_ket_noi()
        with lay_ket_noi_mysql() as pool_conn:
            if pool_conn.is_connected():
                print(f"[+] Pool '{pool.pool_name}' sẵn sàng (kích thước: {POOL_SIZE}).")
        return True
    except (mysql.connector.Error, RuntimeError, OSError) as exc:
        if isinstance(exc, mysql.connector.Error):
            _in_loi_ket_noi_mysql(exc, target_host, target_port, target_user, target_db)
        else:
            print(f"[-] Lỗi kiểm tra kết nối MySQL: {exc}")
        return False
    finally:
        if conn is not None and conn.is_connected():
            conn.close()
