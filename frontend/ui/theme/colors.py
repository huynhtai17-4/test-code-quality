"""Hệ thống bảng màu (Color Tokens) và hằng số giao diện Desktop PyQt6."""

# ── 1. Nền & Chữ ──────────────────────────────────────────────────
SURFACE: str = "#FFFFFF"
SURFACE_ALT: str = "#F5F6F8"
BORDER: str = "#D3D8DF"
BORDER_SOFT: str = "#EEF0F4"
TEXT_MAIN: str = "#1D232B"
TEXT_MUTED: str = "#5B6573"

# ── 2. Sidebar ─────────────────────────────────────────────────────
SIDEBAR_WIDTH: int = 188

# ── 3. Accent ──────────────────────────────────────────────────────
ACCENT: str = "#1F5FA8"

# ── 4. Mức nghiêm trọng ───────────────────────────────────────────
SEV_CRITICAL: str = "#B42318"
SEV_HIGH: str = "#D9622B"
SEV_MEDIUM: str = "#C79A0A"
SEV_LOW: str = "#5E7A94"

# ── 5. Xếp loại ───────────────────────────────────────────────────
GRADE_A: str = "#1E7A4C"
GRADE_B: str = "#4C8A2E"
GRADE_C: str = "#B38A00"
GRADE_D: str = "#D9622B"
GRADE_F: str = "#B42318"

# ── 6. Trạng thái lỗi ─────────────────────────────────────────────
STATUS_OPEN: str = "#B42318"
STATUS_IN_PROGRESS: str = "#C79A0A"
STATUS_FIXED: str = "#1E7A4C"
STATUS_IGNORED: str = "#8A94A1"

# ── Trọng số mặc định (6 tiêu chí, tổng = 1.00) ───────────────────
DEFAULT_WEIGHTS: dict[str, float] = {
    "complexity": 0.20,
    "security": 0.20,
    "pylint": 0.15,
    "health": 0.15,
    "dependency": 0.15,
    "malware": 0.15,
}

# ── Bảng tra cứu ──────────────────────────────────────────────────
SEVERITY_COLORS: dict[str, str] = {
    "Critical": SEV_CRITICAL,
    "High": SEV_HIGH,
    "Medium": SEV_MEDIUM,
    "Low": SEV_LOW,
}

GRADE_COLORS: dict[str, str] = {
    "A": GRADE_A,
    "B": GRADE_B,
    "C": GRADE_C,
    "D": GRADE_D,
    "F": GRADE_F,
}

STATUS_COLORS: dict[str, str] = {
    "open": STATUS_OPEN,
    "in_progress": STATUS_IN_PROGRESS,
    "fixed": STATUS_FIXED,
    "ignored": STATUS_IGNORED,
    "false_positive": STATUS_IGNORED,
}

STATUS_LABELS: dict[str, str] = {
    "open": "Chưa sửa",
    "in_progress": "Đang sửa",
    "fixed": "Đã sửa",
    "ignored": "Báo sai",
    "false_positive": "Báo sai",
}

__all__ = [
    "SURFACE",
    "SURFACE_ALT",
    "BORDER",
    "BORDER_SOFT",
    "TEXT_MAIN",
    "TEXT_MUTED",
    "SIDEBAR_WIDTH",
    "ACCENT",
    "SEV_CRITICAL",
    "SEV_HIGH",
    "SEV_MEDIUM",
    "SEV_LOW",
    "SEVERITY_COLORS",
    "GRADE_A",
    "GRADE_B",
    "GRADE_C",
    "GRADE_D",
    "GRADE_F",
    "GRADE_COLORS",
    "STATUS_OPEN",
    "STATUS_IN_PROGRESS",
    "STATUS_FIXED",
    "STATUS_IGNORED",
    "STATUS_COLORS",
    "STATUS_LABELS",
    "DEFAULT_WEIGHTS",
]
