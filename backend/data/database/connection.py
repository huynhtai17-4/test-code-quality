"""Module quản lý kết nối cơ sở dữ liệu MySQL trực tiếp qua mysql.connector.connect."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Generator

import mysql.connector
from mysql.connector import errorcode

from backend.config import DB_CONFIG


@contextmanager
def lay_ket_noi_mysql() -> Generator[Any, None, None]:
    """Context manager mở kết nối MySQL trực tiếp và tự động đóng sau khi dùng xong."""
    conn = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        yield conn
    finally:
        if conn is not None and conn.is_connected():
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

    try:
        with lay_ket_noi_mysql() as conn:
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
        return True
    except (mysql.connector.Error, RuntimeError, OSError) as exc:
        if isinstance(exc, mysql.connector.Error):
            _in_loi_ket_noi_mysql(exc, target_host, target_port, target_user, target_db)
        else:
            print(f"[-] Lỗi kiểm tra kết nối MySQL: {exc}")
        return False
