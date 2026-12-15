"""Module kiểm tra lỗ hổng bảo mật CVE trong thư viện phụ thuộc (pip-audit & npm audit)."""

import json
import os
import shutil
import subprocess  # nosec B404
from pathlib import Path
from typing import Any

_TU_KHOA_NGHIEM_TRONG = frozenset({
    "critical",
    "remote code execution",
    "rce",
    "arbitrary code",
    "arbitrary command",
    "command injection",
    "sql injection",
})

_TU_KHOA_LOI_MANG = (
    "connection",
    "network",
    "timeout",
    "temporary failure",
    "getaddrinfo",
    "failed to establish",
    "proxy",
    "socket",
    "unreachable",
    "enotfound",
    "eai_again",
    "econnrefused",
)

_ANH_XA_MUC_DO_NPM = {
    "critical": "Critical",
    "high": "High",
    "moderate": "Medium",
    "medium": "Medium",
    "low": "Low",
    "info": "Low",
}


def _xac_dinh_muc_do_cve(mo_ta: str, ma_lo_hong: str) -> str:
    """Xác định mức độ nghiêm trọng (Critical hoặc High) dựa trên mã và mô tả lỗi."""
    van_ban_kiem_tra = f"{ma_lo_hong} {mo_ta}".lower()
    if any(tu_khoa in van_ban_kiem_tra for tu_khoa in _TU_KHOA_NGHIEM_TRONG):
        return "Critical"
    return "High"


def _dinh_dang_lo_hong_thu_vien(
    goi_thu_vien: str,
    phien_ban_cai_dat: str,
    lo_hong: dict[str, Any],
    tep_tuong_doi: str,
) -> dict[str, Any]:
    """Chuẩn hóa một lỗ hổng CVE từ pip-audit sang định dạng issue chuẩn của hệ thống."""
    ma_lo_hong = lo_hong.get("id", "")
    cac_phien_ban_va = lo_hong.get("fix_versions") or []
    mo_ta = lo_hong.get("description", "")

    muc_do = _xac_dinh_muc_do_cve(mo_ta, ma_lo_hong)
    chuoi_ban_va = ", ".join(cac_phien_ban_va) if cac_phien_ban_va else "Chưa có bản vá chính thức"
    thong_bao = (
        f"Thư viện {goi_thu_vien}=={phien_ban_cai_dat} dính lỗ hổng {ma_lo_hong}. "
        f"Bản vá khuyến nghị: {chuoi_ban_va}."
    )
    huong_dan = (
        f"Nâng cấp {goi_thu_vien} lên phiên bản đã vá ({chuoi_ban_va}) trong requirements.txt."
        if cac_phien_ban_va
        else f"Kiểm tra cập nhật hoặc thay thế thư viện {goi_thu_vien}."
    )

    return {
        "tool": "pip-audit",
        "file": tep_tuong_doi,
        "line": 0,
        "test_id": ma_lo_hong,
        "rule_code": ma_lo_hong,
        "severity": muc_do,
        "package": goi_thu_vien,
        "installed_version": phien_ban_cai_dat,
        "vuln_id": ma_lo_hong,
        "fix_versions": cac_phien_ban_va,
        "description": mo_ta,
        "message": thong_bao,
        "remediation": huong_dan,
    }


def _tinh_duong_dan_tuong_doi(tep: Path, thu_muc_goc: Path) -> str:
    """Tính đường dẫn tương đối chuẩn POSIX so với thư mục gốc."""
    try:
        return str(tep.relative_to(thu_muc_goc)).replace("\\", "/")
    except ValueError:
        return os.path.relpath(str(tep), str(thu_muc_goc)).replace("\\", "/")


def _tim_cac_tep_phu_thuoc(duong_dan_muc_tieu: str | Path) -> tuple[Path, Path, Path, Path]:
    """Xác định requirements.txt, package-lock.json, package.json và thư mục gốc."""
    muc_tieu = Path(duong_dan_muc_tieu).resolve()
    if muc_tieu.is_file():
        thu_muc_goc = muc_tieu.parent
        tep_req = muc_tieu if muc_tieu.name == "requirements.txt" else thu_muc_goc / "requirements.txt"
    else:
        thu_muc_goc = muc_tieu if muc_tieu.is_dir() else muc_tieu.parent
        tep_req = thu_muc_goc / "requirements.txt"

    tep_lock = thu_muc_goc / "package-lock.json"
    tep_pkg = thu_muc_goc / "package.json"
    return tep_req, tep_lock, tep_pkg, thu_muc_goc


def _phan_tich_ket_qua_pip_audit(
    noi_dung_stdout: str,
    tep_requirements: Path,
    thu_muc_goc: Path,
) -> list[dict[str, Any]]:
    """Giải mã JSON từ pip-audit và trả về danh sách các lỗi đã chuẩn hóa."""
    if not noi_dung_stdout:
        return []

    du_lieu = json.loads(noi_dung_stdout)
    tep_tuong_doi = _tinh_duong_dan_tuong_doi(tep_requirements, thu_muc_goc)

    danh_sach_loi: list[dict[str, Any]] = []
    for phu_thuoc in du_lieu.get("dependencies", []):
        ten_goi = phu_thuoc.get("name", "")
        phien_ban = phu_thuoc.get("version", "")
        for lo_hong in phu_thuoc.get("vulns") or []:
            danh_sach_loi.append(
                _dinh_dang_lo_hong_thu_vien(ten_goi, phien_ban, lo_hong, tep_tuong_doi)
            )
    return danh_sach_loi


def _trich_xuat_via_npm(chi_tiet: dict[str, Any]) -> tuple[str, str]:
    """Bóc tách mã tư vấn và mô tả ngắn từ trường `via` của npm audit v2."""
    tieu_de_list: list[str] = []
    ma_tu_van = ""
    for muc_via in chi_tiet.get("via") or []:
        if isinstance(muc_via, dict):
            tieu_de = str(muc_via.get("title") or "").strip()
            if tieu_de and tieu_de not in tieu_de_list:
                tieu_de_list.append(tieu_de)
            if not ma_tu_van:
                nguon = muc_via.get("url") or muc_via.get("source") or ""
                ma_tu_van = str(nguon).rstrip("/").rsplit("/", 1)[-1]
        elif isinstance(muc_via, str) and not tieu_de_list:
            tieu_de_list.append(f"ảnh hưởng gián tiếp qua {muc_via}")
    mo_ta = "; ".join(tieu_de_list) if tieu_de_list else "Lỗ hổng bảo mật trong gói npm."
    return ma_tu_van, mo_ta


def _dinh_dang_lo_hong_npm_v2(
    ten_goi: str,
    chi_tiet: dict[str, Any],
    tep_lock_tuong_doi: str,
) -> dict[str, Any]:
    """Chuẩn hóa một mục lỗ hổng npm audit v2 sang định dạng issue chuẩn."""
    muc_do = _ANH_XA_MUC_DO_NPM.get(str(chi_tiet.get("severity", "moderate")).lower(), "Medium")
    pham_vi = str(chi_tiet.get("range", "*"))
    ma_tu_van, mo_ta_ngan = _trich_xuat_via_npm(chi_tiet)
    ma_loi = ma_tu_van or f"NPM_{ten_goi.upper().replace('-', '_')}"

    ban_va = chi_tiet.get("fixAvailable")
    if isinstance(ban_va, dict):
        goi_va = f"{ban_va.get('name', ten_goi)}@{ban_va.get('version', 'latest')}"
        huong_dan = f"Chạy `npm audit fix` hoặc cập nhật {goi_va}."
    elif ban_va:
        huong_dan = f"Chạy `npm audit fix` để cập nhật gói {ten_goi} lên bản vá."
    else:
        huong_dan = f"Kiểm tra thay thế hoặc nâng cấp thủ công gói {ten_goi} (phạm vi {pham_vi})."

    return {
        "tool": "npm-audit",
        "file": tep_lock_tuong_doi,
        "line": 0,
        "test_id": ma_loi,
        "rule_code": ma_loi,
        "severity": muc_do,
        "package": ten_goi,
        "installed_version": pham_vi,
        "vuln_id": ma_loi,
        "message": f"Gói npm '{ten_goi}' (phạm vi {pham_vi}) có lỗ hổng {muc_do}: {mo_ta_ngan}.",
        "remediation": huong_dan,
    }


def _dinh_dang_lo_hong_npm_v6(
    ma_adv: str,
    chi_tiet: dict[str, Any],
    tep_lock_tuong_doi: str,
) -> dict[str, Any]:
    """Chuẩn hóa một mục advisory npm audit v6 sang định dạng issue chuẩn."""
    ten_goi = str(chi_tiet.get("module_name", ""))
    muc_do = _ANH_XA_MUC_DO_NPM.get(str(chi_tiet.get("severity", "moderate")).lower(), "Medium")
    tieu_de = str(chi_tiet.get("title", "Lỗ hổng bảo mật npm"))
    ban_va = str(chi_tiet.get("patched_versions", ""))
    ma_loi = f"NPM-{ma_adv}"
    return {
        "tool": "npm-audit",
        "file": tep_lock_tuong_doi,
        "line": 0,
        "test_id": ma_loi,
        "rule_code": ma_loi,
        "severity": muc_do,
        "package": ten_goi,
        "installed_version": str(chi_tiet.get("vulnerable_versions", "*")),
        "vuln_id": ma_loi,
        "message": f"Gói npm '{ten_goi}' gặp lỗ hổng {muc_do}: {tieu_de}.",
        "remediation": (
            f"Cập nhật {ten_goi} lên {ban_va} hoặc chạy `npm audit fix`."
            if ban_va
            else f"Chạy `npm audit fix` để xử lý lỗ hổng của {ten_goi}."
        ),
    }


def _phan_tich_ket_qua_npm_audit(
    noi_dung_stdout: str,
    tep_lock_tuong_doi: str = "package-lock.json",
) -> list[dict[str, Any]]:
    """Giải mã JSON từ `npm audit --json` sang định dạng issue chuẩn."""
    if not noi_dung_stdout:
        return []
    du_lieu = json.loads(noi_dung_stdout)
    if not isinstance(du_lieu, dict):
        return []

    lo_hong_v2 = du_lieu.get("vulnerabilities")
    if isinstance(lo_hong_v2, dict):
        return [
            _dinh_dang_lo_hong_npm_v2(str(ten_goi), chi_tiet, tep_lock_tuong_doi)
            for ten_goi, chi_tiet in lo_hong_v2.items()
            if isinstance(chi_tiet, dict)
        ]

    advisories = du_lieu.get("advisories")
    if isinstance(advisories, dict):
        return [
            _dinh_dang_lo_hong_npm_v6(str(ma_adv), chi_tiet, tep_lock_tuong_doi)
            for ma_adv, chi_tiet in advisories.items()
            if isinstance(chi_tiet, dict)
        ]
    return []


def _thong_bao_loi_audit(ten_cong_cu: str, noi_dung_stderr: str) -> str:
    """Tạo thông báo cảnh báo dễ hiểu khi pip-audit hoặc npm audit gặp sự cố."""
    loi_chu_thuong = noi_dung_stderr.lower()
    if any(tu_khoa in loi_chu_thuong for tu_khoa in _TU_KHOA_LOI_MANG):
        return f"Không thể kết nối cơ sở dữ liệu lỗ hổng ({ten_cong_cu}): {noi_dung_stderr}"
    return f"{ten_cong_cu} kết thúc với cảnh báo: {noi_dung_stderr}"


def _chay_pip_audit(
    tep_requirements: Path,
    thu_muc_goc: Path,
    timeout_seconds: int,
) -> tuple[list[dict[str, Any]], str | None]:
    """Chạy pip-audit cho requirements.txt và trả về (issues, warning_message)."""
    lenh_pip_audit = shutil.which("pip-audit")
    if not lenh_pip_audit:
        return [], "Không tìm thấy công cụ pip-audit trên hệ thống."

    cau_lenh = [lenh_pip_audit, "-r", str(tep_requirements), "-f", "json"]
    try:
        tien_trinh = subprocess.run(  # nosec B603
            cau_lenh,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
        noi_dung_stdout = (tien_trinh.stdout or "").strip()
        noi_dung_stderr = (tien_trinh.stderr or "").strip()
        if tien_trinh.returncode != 0 and not noi_dung_stdout:
            return [], _thong_bao_loi_audit("pip-audit", noi_dung_stderr)
        return _phan_tich_ket_qua_pip_audit(noi_dung_stdout, tep_requirements, thu_muc_goc), None
    except subprocess.TimeoutExpired:
        return [], "Quá thời gian kết nối cơ sở dữ liệu PyPA/CVE (pip-audit)."
    except (OSError, json.JSONDecodeError) as loi:
        return [], f"Lỗi khi chạy pip-audit: {loi}"


def _chay_npm_audit(
    tep_lock: Path,
    thu_muc_goc: Path,
    timeout_seconds: int,
) -> tuple[list[dict[str, Any]], str | None]:
    """Chạy `npm audit --json` an toàn trong thư mục chứa package-lock.json."""
    lenh_npm = shutil.which("npm")
    if not lenh_npm:
        return [], "Tìm thấy package-lock.json nhưng hệ thống chưa cài đặt npm."

    tep_tuong_doi = _tinh_duong_dan_tuong_doi(tep_lock, thu_muc_goc)
    try:
        tien_trinh = subprocess.run(  # nosec B603
            [lenh_npm, "audit", "--json"],
            cwd=str(thu_muc_goc),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
            shell=False,
        )
        noi_dung_stdout = (tien_trinh.stdout or "").strip()
        noi_dung_stderr = (tien_trinh.stderr or "").strip()
        if not noi_dung_stdout:
            return [], _thong_bao_loi_audit("npm audit", noi_dung_stderr or "Không có dữ liệu phản hồi")

        du_lieu_loi = _phan_tich_ket_qua_npm_audit(noi_dung_stdout, tep_tuong_doi)
        # Kiểm tra trường hợp npm trả JSON lỗi mạng (ví dụ {"error": {"code": "ENOTFOUND", ...}})
        if not du_lieu_loi:
            try:
                parsed = json.loads(noi_dung_stdout)
                if isinstance(parsed, dict) and isinstance(parsed.get("error"), dict):
                    thong_tin_loi = parsed["error"].get("summary") or parsed["error"].get("code") or noi_dung_stderr
                    return [], _thong_bao_loi_audit("npm audit", str(thong_tin_loi))
            except json.JSONDecodeError:
                pass
        return du_lieu_loi, None
    except subprocess.TimeoutExpired:
        return [], "Quá thời gian kết nối cơ sở dữ liệu npm advisory."
    except (OSError, json.JSONDecodeError) as loi:
        return [], f"Lỗi khi chạy npm audit: {loi}"


def kiem_tra_lo_hong_thu_vien(
    target_path: str | Path,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    """Kiểm tra lỗ hổng CVE trong requirements.txt (pip-audit) và package-lock.json (npm audit).

    Args:
        target_path: Thư mục dự án hoặc đường dẫn tới tệp khai báo phụ thuộc.
        timeout_seconds: Thời gian chờ tối đa cho mỗi công cụ kiểm tra (mặc định 60s).

    Returns:
        dict kết quả quét theo định dạng chuẩn:
        {
            "status": "ok" | "warning" | "error",
            "total_issues": int,
            "issues": list[dict],
            "message": str (tùy chọn)
        }
    """
    tep_req, tep_lock, tep_pkg, thu_muc_goc = _tim_cac_tep_phu_thuoc(target_path)
    if not tep_req.exists() and not tep_lock.exists():
        thong_bao = (
            "Tìm thấy package.json nhưng thiếu package-lock.json; bỏ qua npm audit."
            if tep_pkg.exists()
            else "Không tìm thấy requirements.txt hoặc package-lock.json, bỏ qua kiểm tra CVE phụ thuộc"
        )
        return {"status": "ok", "message": thong_bao, "total_issues": 0, "issues": []}

    tat_ca_loi: list[dict[str, Any]] = []
    canh_bao: list[str] = []
    cac_buoc = [
        (tep_req, _chay_pip_audit),
        (tep_lock, _chay_npm_audit),
    ]
    for tep_kiem_tra, ham_chay in cac_buoc:
        if tep_kiem_tra.exists():
            loi_moi, thong_bao_canh_bao = ham_chay(tep_kiem_tra, thu_muc_goc, timeout_seconds)
            tat_ca_loi.extend(loi_moi)
            if thong_bao_canh_bao:
                canh_bao.append(thong_bao_canh_bao)

    ket_qua: dict[str, Any] = {
        "status": "warning" if (canh_bao and not tat_ca_loi) else "ok",
        "total_issues": len(tat_ca_loi),
        "issues": tat_ca_loi,
    }
    if canh_bao:
        ket_qua["message"] = " | ".join(canh_bao)
    return ket_qua
