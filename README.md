# Hệ Thống Đánh Giá Chất Lượng Mã Nguồn Python

Ứng dụng Desktop phân tích chất lượng & bảo mật mã nguồn Python, gồm **3 phần chạy tách biệt**:

- **Frontend (`frontend/`)**: Giao diện Desktop **PyQt6** (mô hình MVVM).
- **Backend (`backend/`)**: Máy chủ **TCP Socket** cổng `8000`, chạy 7 bộ quét, tính điểm và lưu **MySQL**.
- **DeepSeek AI Proxy (`backend/deepseek/`)**: Proxy **FastAPI** cổng `8001` hỗ trợ phân tích & gợi ý sửa lỗi (tùy chọn).

```text
[ Frontend PyQt6 ]  <-- TCP JSON (4-byte header, :8000) -->  [ Backend Server ]  <-->  [ MySQL ]
                                                                     |
                                                    (HTTP :8001)     v
                                                            [ DeepSeek Proxy ]
```

---

## 1. Cách cài đặt & khởi chạy

Cài thư viện (Python 3.10+):
```bash
pip install -r requirements.txt
```

Chạy hệ thống bằng 3 cửa sổ terminal:
```bash
# Terminal 1: Backend Server (cổng 8000)
python backend/run_server.py

# Terminal 2: (Tùy chọn) DeepSeek AI Proxy (cổng 8001)
python backend/deepseek/main.py

# Terminal 3: Giao diện Desktop
python frontend/run_client.py
```

Kiểm tra chất lượng code (Pylint 10/10, Bandit 0 lỗi):
```bash
python -m compileall -q backend frontend
python -m pylint backend frontend
python -m bandit -r backend frontend -c .bandit
```

---

## 2. Hướng dẫn đọc code từng bước (Dễ hiểu nhất)

> **Mẹo đọc**: Đừng mở từng file theo thứ tự A–Z trong thư mục. Hãy đọc đúng **12 bước** dưới đây (giữ `Ctrl + Click` vào tên hàm trong VS Code để nhảy theo luồng chạy). Tạm bỏ qua các file vẽ giao diện/CSS.

### Phần A — Đọc Backend (`backend/`)

**Bước 1. Cấu trúc dữ liệu MySQL**
- Mở [schema.sql](backend/data/database/schema.sql) — chỉ cần nhớ 4 bảng:
  - `projects`: lưu tên, đường dẫn GitHub/thư mục dự án.
  - `analysis_sessions`: lưu điểm tổng, xếp loại (`A–F`) và cột `summary` (JSON).
  - `issues`: lưu từng lỗi (tệp, dòng, mức độ, code snippet, giải thích AI).
  - `scoring_config`: lưu trọng số 6 tiêu chí (tổng = `1.00`).

**Bước 2. Cách Backend khởi động**
- Mở [run_server.py](backend/run_server.py) $\rightarrow$ xem hàm `main()`:
  1. Gọi `chay_cap_nhat_csdl()` ([migrations.py](backend/data/database/migrations.py)) để tự cập nhật bảng MySQL.
  2. Chạy `SocketServer.start()` lắng nghe kết nối trên cổng `8000`.

**Bước 3. Cách Backend nhận & trả gói tin TCP**
- Mở [protocol.py](backend/network/protocol.py): xem `gui_goi_tin_json()` và `nhan_goi_tin_json()`. Mỗi gói tin luôn gắn **4 byte độ dài ở đầu** (`struct.pack(">I", len)`) để không bị cắt hay dính gói tin TCP.
- Mở [socket_server.py](backend/network/socket_server.py): mỗi client kết nối tạo 1 `threading.Thread` chạy `xu_ly_ket_noi_client()`.
- Mở [router.py](backend/network/router.py): xem bảng `ACTION_ROUTES` (17 lệnh như `"project.list"`, `"analysis.run"`, `"issue.list"`, `"ai.explain_issue"`) và hàm `dieu_phoi_yeu_cau()`.

**Bước 4. Tầng nhận lệnh & Truy vấn SQL**
- Mở 1 file mẫu [analysis_handler.py](backend/handlers/analysis_handler.py) (hoặc [project_handler.py](backend/handlers/project_handler.py)) để thấy Handler chỉ kiểm tra tham số rồi gọi Service/Repository.
- Mở [connection.py](backend/data/database/connection.py) (`lay_ket_noi_mysql` dùng `@contextmanager`) và [base_repository.py](backend/data/repository/base_repository.py) (5 hàm SQL tham số hóa `%s` chống SQL Injection).

**Bước 5. Bộ não quét mã nguồn & Chấm điểm**
- Mở [analysis_service.py](backend/services/analysis_service.py) $\rightarrow$ đọc hàm `chay_phan_tich_du_an()` và `_thuc_hien_quet_va_tong_hop()`:
  1. **Nạp code** ([source_loader.py](backend/analyzer/source_loader.py)): `chuan_bi_ma_nguon()` — nhận thư mục cục bộ, giải nén ZIP (chống Zip Slip bằng `is_relative_to`) hoặc `git clone --depth 1`.
  2. **Chạy 7 bộ quét** trong [scanners/](backend/analyzer/scanners/):
     - `metrics_radon.py` (đo độ phức tạp CC, bảo trì MI, số dòng LOC)
     - `security_bandit.py` (lỗ hổng bảo mật Python)
     - `lint_pylint.py` & `lint_flake8.py` (quy chuẩn code PEP 8)
     - `dependency_audit.py` (`pip-audit` quét CVE thư viện)
     - `project_health.py` (kiểm tra README, tests, Git log)
     - `malware_ast.py` + `malware_utils.py`: **Phần tự viết quan trọng nhất** — lớp `MalwareASTVisitor` duyệt cây AST bắt `eval/exec`, Reverse Shell, Obfuscation, `os.system` và tính Shannon Entropy bằng NumPy.
  3. **Tổng hợp** ([aggregator.py](backend/analyzer/aggregator.py)): `tong_hop_ket_qua_phan_tich()` dùng Pandas gom lỗi theo từng tệp tin.
  4. **Tính điểm** ([scoring.py](backend/analyzer/scoring.py)): `tinh_diem_tong_ket()` dùng NumPy nhân điểm 6 tiêu chí với trọng số rồi xếp loại (`A–F`).
  5. **Lưu MySQL** ([analysis_persistence.py](backend/services/analysis_persistence.py)): `luu_ket_qua_phan_tich()`.

**Bước 6. Tầng DeepSeek AI**
- Mở [ai_service.py](backend/services/ai_service.py): xem `danh_gia_ai_toan_phien()` (chỉ gửi tóm tắt phiên sang AI, không gửi cả source) và `giai_thich_mot_loi_bang_ai()`. Nếu cổng `8001` tắt thì tự fallback sang [ai_heuristics.py](backend/services/ai_heuristics.py).
- Mở [backend/deepseek/main.py](backend/deepseek/main.py): xem FastAPI nhận `/chat` rồi gọi `gui_tin_nhan_deepseek()` ([client.py](backend/deepseek/client.py)).

---

### Phần B — Đọc Frontend (`frontend/`)

**Bước 7. Điểm khởi chạy giao diện**
- Mở [run_client.py](frontend/run_client.py) $\rightarrow$ xem `main()`: nạp font, nạp theme QSS ([style.qss](frontend/ui/theme/style.qss)), nạp style biểu đồ rồi mở `MainWindow`.

**Bước 8. Cách Frontend gửi lệnh sang Backend**
- Mở [socket_client.py](frontend/data/api/socket_client.py) (`gui_yeu_cau_socket`) và [api_service.py](frontend/data/api/api_service.py) (chứa 18 hàm gọi API tương ứng 17 route ở Backend).

**Bước 9. Cách chống đơ giao diện bằng QThread & ViewModel**
- Mở [request_worker.py](frontend/data/repository/workers/request_worker.py) và [analysis_worker.py](frontend/data/repository/workers/analysis_worker.py): chạy hàm gọi mạng ở luồng phụ, xong thì phát `pyqtSignal` về UI.
- Mở [base_viewmodel.py](frontend/viewmodel/base_viewmodel.py) và [analysis_viewmodel.py](frontend/viewmodel/analysis_viewmodel.py): ViewModel chỉ làm cầu nối giữa màn hình (`Screen`) và `Worker`/`Repository`.

**Bước 10. Cửa sổ chính & Điều hướng 5 màn hình**
- Mở [main_window.py](frontend/ui/navigation/main_window.py): xem `_connect_signals()` (nối tín hiệu giữa 5 màn hình) và `chuyen_man_hinh(index)` (đổi tab và tự nạp dữ liệu cho tab Lỗi / Lịch sử).

**Bước 11. Đọc 5 màn hình chính & 3 biểu đồ**
- **Dự án**: [projects_screen.py](frontend/ui/screens/projects/projects_screen.py) + [project_table_model.py](frontend/ui/table_models/project_table_model.py).
- **Phân tích**: [analysis_screen.py](frontend/ui/screens/analysis/analysis_screen.py) (hàm `nap_du_lieu_phien()` đổ điểm vào 3 tab) + [chart_canvas.py](frontend/ui/components/chart_canvas.py) (vẽ Radar 6 tiêu chí, Donut mức độ lỗi, Bar Top 5 file).
- **Lỗi phát hiện**: [issues_screen.py](frontend/ui/screens/issues/issues_screen.py) + [issue_filter_model.py](frontend/ui/table_models/issue_filter_model.py) (`filterAcceptsRow()` lọc nhanh trên RAM) + [issue_ai_box.py](frontend/ui/screens/issues/issue_ai_box.py).
- **Lịch sử quét**: [history_screen.py](frontend/ui/screens/history/history_screen.py) + [history_trend_canvas.py](frontend/ui/screens/history/history_trend_canvas.py) + [comparison_dialog.py](frontend/ui/components/dialogs/comparison_dialog.py).
- **Cài đặt**: [settings_screen.py](frontend/ui/screens/settings/settings_screen.py) (kiểm tra tổng 6 trọng số = `1.00`).

**Bước 12. Xuất báo cáo HTML**
- Mở [report_generator.py](frontend/reports/report_generator.py): ghép điểm, bảng lỗi và ảnh biểu đồ Base64 vào [report_template.html](frontend/reports/report_template.html).

---

## 3. Tóm tắt 3 luồng chạy chính (nhớ để trả lời vấn đáp)

**1. Bấm nút `Bắt đầu phân tích`**
1. `AnalysisView.bat_dau_phan_tich()` $\rightarrow$ `AnalysisViewModel` $\rightarrow$ bật `AnalysisWorker(QThread)`.
2. `SocketClient` gửi `{"action": "analysis.run"}` qua cổng `8000`.
3. `router.dieu_phoi_yeu_cau()` $\rightarrow$ `analysis_service.chay_phan_tich_du_an()` chạy 7 bộ quét $\rightarrow$ `scoring.py` tính điểm $\rightarrow$ gọi DeepSeek (hoặc fallback) $\rightarrow$ lưu MySQL.
4. Trả JSON về $\rightarrow$ `AnalysisView.nap_du_lieu_phien()` cập nhật điểm, bảng file và 3 biểu đồ.

**2. Bấm `Phân tích bằng AI` ở màn hình Lỗi**
1. `IssuesView` $\rightarrow$ `IssueViewModel.yeu_cau_ai_giai_thich_loi()` bật `RequestWorker`.
2. Gửi `{"action": "ai.explain_issue"}` $\rightarrow$ `giai_thich_mot_loi_bang_ai()` gọi cổng `8001/chat`.
3. Lưu `ai_analysis`, `ai_triage`, `ai_patch` vào bảng `issues` rồi cập nhật lại ô chi tiết trên UI.

**3. Đổi trọng số và bấm `Lưu thay đổi` ở Cài đặt**
1. `SettingsView` kiểm tra tổng 6 stepper bằng `1.00`.
2. `SettingsViewModel.luu_toan_bo_cai_dat()` gửi `config.update` (lưu vào bảng `scoring_config`) và `ai.config` sang Backend.

---

## 4. Công thức tính điểm (tóm gọn)

- **Trừ lùi bảo mật** (cho Bandit, Pip-audit, Malware AST):
  `Điểm = max(0, 100 - (10*Critical + 5*High + 2*Medium + 0.5*Low))`
- **Điểm tổng kết**: Tích vô hướng 6 tiêu chí với trọng số (mặc định: `complexity 0.20`, `security 0.20`, `pylint 0.15`, `health 0.15`, `dependency 0.15`, `malware 0.15`).
- **Xếp loại**: **A** ($\ge 90$), **B** ($75–89.9$), **C** ($60–74.9$), **D** ($40–59.9$), **F** ($< 40$).

---

## 5. Câu hỏi vấn đáp thầy hay hỏi nhất

- **Vì sao dùng `QThread` (`RequestWorker`)?**
  Để chạy mạng/quét mã nguồn ở luồng phụ, tránh khóa Main Thread làm đơ cửa sổ PyQt6; kết quả trả về UI qua `pyqtSignal`.
- **Vì sao gói tin TCP phải có 4 byte độ dài ở đầu (`protocol.py`)?**
  Vì TCP truyền byte liên tục, gói JSON lớn dễ bị cắt hoặc dính gói. Đọc 4 byte đầu giúp `nhan_du_so_byte()` biết chính xác cần nhận bao nhiêu byte.
- **Vì sao phát hiện mã độc dùng `ast` thay vì tìm chuỗi (`regex`)?**
  `regex` dễ báo nhầm trong comment/chuỗi. `ast.NodeVisitor` phân tích đúng cây cú pháp Python (bắt chính xác hàm gọi `eval`, `shell=True`, biến gán từ mạng).
- **Vì sao dùng `pandas` và `numpy`?**
  `numpy` tính Shannon Entropy và nhân vector điểm–trọng số; `pandas` gom nhóm thống kê lỗi theo từng file (`groupby`, `crosstab`).
- **Vì sao dùng `@contextmanager` khi kết nối MySQL?**
  Đảm bảo dù query thành công hay lỗi vẫn tự động đóng kết nối MySQL (`conn.close()`) trong `finally`, tránh rò rỉ kết nối.
- **Hệ thống tự chống lỗi bảo mật bằng cách nào?**
  Chống Zip Slip (`is_relative_to`), chạy lệnh hệ thống với `shell=False`, SQL tham số hóa `%s` 100% và đạt `pylint 10.00/10`, `bandit 0 lỗi`.
