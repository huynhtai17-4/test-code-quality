"""Định nghĩa tập luật tĩnh đa ngôn ngữ (bảo mật, phong cách, độ phức tạp)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Pattern

LANGUAGE_MAP: dict[str, str] = {
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".vue": "Vue",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".php": "PHP",
    ".java": "Java",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".hpp": "C++",
    ".cs": "C#",
    ".go": "Go",
    ".rb": "Ruby",
    ".kt": "Kotlin",
    ".swift": "Swift",
    ".rs": "Rust",
    ".sql": "SQL",
    ".sh": "Shell",
}

IGNORED_DIRS: frozenset[str] = frozenset({
    ".git",
    "node_modules",
    "dist",
    "build",
    "out",
    "target",
    "__pycache__",
    ".venv",
    "venv",
    ".next",
    ".nuxt",
    "vendor",
    ".idea",
    ".vscode",
    ".pytest_cache",
})

_NGON_NGU_WEB_JS = frozenset({"JavaScript", "TypeScript", "Vue", "HTML", "PHP"})
_NGON_NGU_C = frozenset({"C", "C++"})
_NGON_NGU_PHP = frozenset({"PHP"})
_NGON_NGU_HE_THONG = frozenset({
    "JavaScript", "TypeScript", "PHP", "Java", "C", "C++", "C#", "Go", "Ruby", "Shell",
})

_TU_KHOA_GIA_TRI_MAU = (
    "changeme",
    "example",
    "sample",
    "placeholder",
    "your_",
    "your-",
    "<your",
    "xxxx",
    "****",
    "dummy",
    "test_only",
    "process.env",
)


@dataclass(frozen=True)
class SecurityRule:
    """Cấu trúc mô tả một luật kiểm tra bảo mật đa ngôn ngữ."""

    rule_code: str
    severity: str
    pattern: Pattern[str]
    message: str
    remediation: str
    languages: frozenset[str] | None = None
    max_per_file: int = 5


_SQL_CLAUSE = (
    r"(?:SELECT\b[^;\"'`\n]{1,100}\bFROM\s+[a-zA-Z_`\"\[]"
    r"|INSERT\s+INTO\s+[a-zA-Z_`\"\[]"
    r"|UPDATE\s+[a-zA-Z_`\"\[][a-zA-Z0-9_.`\"\[\]]*\s+SET\b"
    r"|DELETE\s+FROM\s+[a-zA-Z_`\"\[]"
    r")"
)

SECURITY_RULES: tuple[SecurityRule, ...] = (
    SecurityRule(
        rule_code="ML_SEC_EVAL",
        severity="Critical",
        languages=_NGON_NGU_WEB_JS,
        pattern=re.compile(
            r"(?:\beval\s*\(|\bnew\s+Function\s*\(|\b(?:setTimeout|setInterval)\s*\(\s*['\"`]"
            r"|\bcreate_function\s*\()",
            re.IGNORECASE,
        ),
        message="Phát hiện thực thi mã động nguy hiểm (eval / new Function / chuỗi thực thi).",
        remediation=(
            "Loại bỏ eval() và new Function(); thay bằng JSON.parse() hoặc ánh xạ hàm tường minh."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_XSS_DOM",
        severity="High",
        languages=_NGON_NGU_WEB_JS,
        pattern=re.compile(
            r"(?:\.innerHTML\s*=|\.outerHTML\s*=|\bdocument\.write(?:ln)?\s*\("
            r"|\.insertAdjacentHTML\s*\(|\bdangerouslySetInnerHTML\b|\bv-html\s*=)"
        ),
        message="Phát hiện ghi trực tiếp HTML vào DOM có nguy cơ tấn công XSS.",
        remediation=(
            "Sử dụng textContent/innerText hoặc sanitize HTML bằng DOMPurify trước khi gán vào DOM."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_SQLI",
        severity="Critical",
        languages=frozenset({
            "JavaScript", "TypeScript", "PHP", "Java", "C#", "Go", "Ruby", "Kotlin", "SQL",
        }),
        pattern=re.compile(
            rf"(?:\"\s*{_SQL_CLAUSE}[^\"\n]{{0,140}}\"\s*(?:\+|\.)\s*\$?[a-zA-Z_$]"
            rf"|'\s*{_SQL_CLAUSE}[^'\n]{{0,140}}'\s*(?:\+|\.)\s*\$?[a-zA-Z_$]"
            rf"|`\s*{_SQL_CLAUSE}[^`\n]{{0,140}}`\s*(?:\+|\.)\s*\$?[a-zA-Z_$]"
            rf"|`[^`\n]{{0,20}}{_SQL_CLAUSE}[^`\n]{{0,140}}\$\{{[^}}]+\}}"
            rf"|\"\s*{_SQL_CLAUSE}[^\"\n]{{0,140}}\$[a-zA-Z_]"
            r"|\b(?:mysqli_query|mysql_query|pg_query|executeQuery)\s*\([^)\n]{0,120}"
            r"(?:\.\s*\$[a-zA-Z_]|\+\s*[a-zA-Z_$]))",
            re.IGNORECASE,
        ),
        message="Phát hiện ghép chuỗi biến động vào câu lệnh SQL (nguy cơ SQL Injection).",
        remediation=(
            "Sử dụng Prepared Statement / Parameterized Query (?, $1, :param) thay vì nối chuỗi."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_CMD_EXEC",
        severity="High",
        languages=_NGON_NGU_HE_THONG,
        pattern=re.compile(
            r"(?:\b(?:execSync|shell_exec|passthru|proc_open)\s*\("
            r"|\bchild_process\b[^\n]{0,60}\bexec\s*\("
            r"|\bRuntime\.getRuntime\(\)\.exec\s*\("
            r"|\b(?:os\.)?system\s*\([^\n)]+\)"
            r"|\bexec\.Command\s*\(\s*['\"](?:sh|bash|cmd)['\"])",
        ),
        message="Phát hiện thực thi lệnh hệ điều hành có nguy cơ Command Injection.",
        remediation=(
            "Tránh gọi shell trực tiếp; dùng API an toàn với mảng tham số (execFile/spawn với shell:false) "
            "và kiểm tra chặt đầu vào."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_SECRET",
        severity="High",
        languages=None,
        pattern=re.compile(
            r"(?:AKIA[0-9A-Z]{16}"
            r"|ghp_[A-Za-z0-9]{20,}"
            r"|sk-[A-Za-z0-9]{20,}"
            r"|-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE\s+KEY-----"
            r"|\b(?:password|passwd|secret|api_?key|access_?token|auth_?token|private_?key)\b"
            r"\s*[:=]\s*['\"][^'\"\n]{8,}['\"])",
            re.IGNORECASE,
        ),
        message="Phát hiện thông tin nhạy cảm/khóa bí mật được gán cứng trong mã nguồn.",
        remediation=(
            "Di chuyển mật khẩu, API key và token sang biến môi trường (.env) hoặc trình quản lý secret."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_UNSAFE_C",
        severity="High",
        languages=_NGON_NGU_C,
        pattern=re.compile(r"\b(?:gets|strcpy|strcat|sprintf|vsprintf|scanf)\s*\("),
        message="Sử dụng hàm C/C++ không kiểm tra giới hạn bộ đệm (nguy cơ Buffer Overflow).",
        remediation=(
            "Thay thế bằng các hàm an toàn có giới hạn kích thước như fgets(), strncpy(), strncat(), snprintf()."
        ),
    ),
    SecurityRule(
        rule_code="ML_SEC_PHP_INPUT",
        severity="High",
        languages=_NGON_NGU_PHP,
        pattern=re.compile(
            r"(?:\b(?:echo|print|include|include_once|require|require_once|eval|system|exec|shell_exec)\b"
            r"[^\n;]{0,100}\$_(?:GET|POST|REQUEST|COOKIE)\s*\["
            r"|\$_(?:GET|POST|REQUEST|COOKIE)\s*\[[^\]]+\][^\n;]{0,60}"
            r"(?:->query|\.\s*['\"]|\b(?:SELECT|INSERT|UPDATE|DELETE)\b))",
            re.IGNORECASE,
        ),
        message="Sử dụng trực tiếp dữ liệu đầu vào PHP ($_GET/$_POST/$_REQUEST) chưa lọc/mã hóa.",
        remediation=(
            "Lọc dữ liệu bằng filter_input(), thoát HTML bằng htmlspecialchars() và dùng PDO prepared statements."
        ),
    ),
)

DEBUG_PATTERN: Pattern[str] = re.compile(
    r"\b(?:console\.(?:log|debug)|var_dump|print_r|alert)\s*\(|\bdebugger\s*;"
)

_STYLE_SKIP_LONG_LINE = re.compile(r"(?:https?://|data:image/|data:font/|base64,|xmlns=)", re.IGNORECASE)


def la_dong_comment_hoac_trong(dong: str) -> bool:
    """Kiểm tra dòng mã là dòng trống hoặc chú thích thuần túy."""
    sach = dong.strip()
    if not sach:
        return True
    return sach.startswith(("//", "#", "/*", "*", "*/", "<!--", "--"))


def la_gia_tri_secret_gia(dong: str) -> bool:
    """Loại trừ các chuỗi ví dụ/placeholder phổ biến để giảm cảnh báo giả cho ML_SEC_SECRET."""
    thuong = dong.lower()
    return any(tu_khoa in thuong for tu_khoa in _TU_KHOA_GIA_TRI_MAU)


def kiem_tra_dong_dai_hop_le(dong: str, gioi_han: int = 120) -> bool:
    """Trả về True nếu dòng vượt ngưỡng độ dài và không phải URL/SVG/data URI."""
    if len(dong) <= gioi_han:
        return False
    return not _STYLE_SKIP_LONG_LINE.search(dong)
