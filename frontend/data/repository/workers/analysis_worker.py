"""Luồng chạy ngầm thực thi kiểm định mã nguồn toàn diện (AnalysisWorker) kế thừa QThread."""

import concurrent.futures
from typing import Any

from PyQt6.QtCore import QObject, QThread, pyqtSignal  # pylint: disable=no-name-in-module

from frontend.data.api import api_service

_CAC_GIAI_DOAN = (
    (15, "Đang nạp cấu trúc thư mục và tệp tin mã nguồn..."),
    (35, "Đang quét lỗ hổng an toàn bảo mật (Bandit)..."),
    (55, "Đang kiểm định độ phức tạp tính toán và bảo trì..."),
    (75, "Đang kiểm tra thư viện phụ thuộc và phát hiện mã độc AST..."),
    (88, "AI đang chủ động thẩm định chất lượng và lộ trình khắc phục..."),
    (96, "Đang lưu trữ cơ sở dữ liệu và hoàn tất báo cáo kiểm định..."),
)


class AnalysisWorker(QThread):
    """
    Luồng phụ trách khởi chạy và theo dõi tiến trình phân tích dự án (analysis.run).

    - Cung cấp thanh tiến trình động kèm thông điệp từng giai đoạn kiểm định.
    - Hỗ trợ dừng / hủy tiến trình theo yêu cầu của người dùng (cancel).
    """

    started = pyqtSignal()
    progress = pyqtSignal(str, int)
    finished = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, project_id: int, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.project_id = int(project_id)
        self.is_cancelled = False

    def cancel(self) -> None:
        """Đánh dấu cờ yêu cầu dừng / hủy tiến trình phân tích."""
        self.is_cancelled = True

    def run(self) -> None:
        """Thực thi gọi phân tích và điều phối thanh tiến trình liên tục."""
        self.started.emit()
        self.progress.emit("Khởi tạo kết nối tới máy chủ phân tích...", 5)

        if self.is_cancelled:
            self._xu_ly_huy_bo()
            return

        bo_thuc_thi = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        try:
            tac_vu_tuong_lai = bo_thuc_thi.submit(
                api_service.chay_phan_tich_ma_nguon, self.project_id
            )
            chi_so_giai_doan = 0
            so_nhip_giai_doan = 0
            so_nhip_moi_giai_doan = 12  # ~3.6s mỗi giai đoạn giúp thanh tiến trình tiến triển tự nhiên

            while not tac_vu_tuong_lai.done():
                if self.is_cancelled:
                    tac_vu_tuong_lai.cancel()
                    self._xu_ly_huy_bo()
                    return

                if chi_so_giai_doan < len(_CAC_GIAI_DOAN):
                    phan_tram, thong_diep = _CAC_GIAI_DOAN[chi_so_giai_doan]
                    self.progress.emit(thong_diep, phan_tram)
                    so_nhip_giai_doan += 1
                    if so_nhip_giai_doan >= so_nhip_moi_giai_doan:
                        chi_so_giai_doan += 1
                        so_nhip_giai_doan = 0

                try:
                    ket_qua = tac_vu_tuong_lai.result(timeout=0.3)
                    self._phan_phoi_ket_qua(ket_qua)
                    return
                except concurrent.futures.TimeoutError:
                    continue
                except Exception as ngoai_le:  # pylint: disable=broad-exception-caught
                    self.failed.emit(f"Sự cố luồng thực thi: {ngoai_le}")
                    return

            try:
                ket_qua = tac_vu_tuong_lai.result()
                self._phan_phoi_ket_qua(ket_qua)
            except Exception as ngoai_le:  # pylint: disable=broad-exception-caught
                self.failed.emit(f"Sự cố luồng thực thi: {ngoai_le}")
        finally:
            bo_thuc_thi.shutdown(wait=False, cancel_futures=True)

    def _xu_ly_huy_bo(self) -> None:
        """Thông báo trạng thái khi người dùng chủ động hủy."""
        self.progress.emit("Tiến trình phân tích đã bị hủy.", 0)

    def _phan_phoi_ket_qua(self, ket_qua: dict[str, Any]) -> None:
        """Phân phối kết quả thành công hoặc lỗi về giao diện."""
        if self.is_cancelled:
            self._xu_ly_huy_bo()
            return

        if isinstance(ket_qua, dict) and ket_qua.get("status") == "ok":
            self.progress.emit("Hoàn thành phân tích mã nguồn thành công!", 100)
            self.finished.emit(ket_qua)
        elif isinstance(ket_qua, dict) and ket_qua.get("status") == "error":
            thong_bao_loi = str(ket_qua.get("message") or "Lỗi phân tích dự án từ máy chủ")
            self.failed.emit(thong_bao_loi)
        else:
            du_lieu_ket_qua = (
                ket_qua if isinstance(ket_qua, dict) else {"status": "ok", "data": ket_qua}
            )
            self.finished.emit(du_lieu_ket_qua)
