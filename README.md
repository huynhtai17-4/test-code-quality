# Hệ Thống Phân Tích & Đánh Giá Chất Lượng Mã Nguồn Mở (Code Quality Analyzer)

Hệ thống phân tích và chấm điểm chất lượng mã nguồn Python toàn diện gồm **Backend TCP Socket Server đa luồng**, **Frontend Desktop Client PyQt6**, và **DeepSeek AI Proxy (`backend/deepseek/`)**.

---

## Tính năng chính

- **Cơ sở dữ liệu MySQL & Tự động Migration**: Sử dụng MySQL với `MySQLConnectionPool` và bộ migration tự động chuẩn hóa lược đồ CSDL khi khởi chạy.
- **6 Trục Tiêu Chí Đánh Giá (Tổng trọng số = 1.00)**:
  1. *Độ phức tạp & Bảo trì* (`complexity` — 20%): Radon Cyclomatic Complexity & Maintainability Index.
  2. *An toàn bảo mật* (`security` — 20%): Bandit AST Security Scanner.
  3. *Quy chuẩn mã nguồn* (`pylint` — 15%): Pylint & Flake8 PEP 8 Linter.
  4. *Sức khỏe kho lưu trữ & Git* (`health` — 15%): Tần suất commit, tác giả, kiểm thử và tài liệu.
  5. *Thư viện & Lỗ hổng phụ thuộc* (`dependency` — 15%): `pip-audit` & cơ sở dữ liệu lỗ hổng CVE.
  6. *Phát hiện mã độc & Hành vi bất thường* (`malware` — 15%): Malware AST Scanner phát hiện thực thi động nguy hiểm, reverse shell & phân tích Shannon Entropy.
- **Tích hợp AI DeepSeek (`backend/deepseek/main.py`)**:
  - Máy chủ HTTP Proxy FastAPI cục bộ chạy trên cổng `8001` (`/chat`, `/health`) đọc phản hồi trực tiếp theo luồng SSE.
  - Hỗ trợ phân tích chuyên sâu từng lỗi, giải thích nguyên nhân và gợi ý bản vá mã nguồn; có thể tùy chỉnh AI endpoint & model trực tiếp từ màn hình Cài đặt.
- **Giao diện Desktop PyQt6 Kỹ thuật**:
  - 5 màn hình chính: Dự án, Phân tích, Lỗi phát hiện, Lịch sử quét, Cài đặt hệ thống.
  - Bộ Stepper điều chỉnh trọng số cho đủ 6 tiêu chí, cập nhật cấu hình máy chủ/AI trực tiếp trong phiên chạy.
  - Biểu đồ xu hướng và phân bổ chất lượng Matplotlib tối giản cùng xuất báo cáo HTML.
- **Giao thức mạng TCP nhị phân (`backend/network/protocol.py`, `frontend/data/api/protocol.py`)**:
  - Framing 4-byte big-endian tiền tố độ dài chống phân mảnh/cắt dính gói tin TCP, hỗ trợ tuần tự hóa JSON chuẩn (`Decimal`, `datetime`) giữa Backend và Frontend.

---

## Cấu trúc thư mục

```text
├── backend/
│   ├── data/
│   │   ├── model/             # Data Model thuần (Dataclass DTO: Project, AnalysisSession, Issue, ScoringConfig)
│   │   ├── database/          # MySQL Connection Pool, schema.sql & migrations
│   │   └── repository/        # base_repository & 4 Repositories (project, session, issue, config)
│   ├── analyzer/              # source_loader, aggregator, scoring & scanners/ (7 bộ quét tĩnh)
│   ├── deepseek/
│   │   ├── main.py            # DeepSeek AI Proxy Server (FastAPI, cổng 8001)
│   │   ├── client.py          # DeepSeek SSE streaming client
│   │   ├── pow_solver.py      # Bộ giải Proof-of-Work DeepSeekHashV1
│   │   ├── session.py         # Quản lý phiên hội thoại DeepSeek
│   │   ├── config.py          # Nạp cấu hình & headers/cookies
│   │   ├── config.example.json # Tệp cấu hình mẫu (config.json thực được bỏ qua bởi .gitignore)
│   │   ├── ask.py             # Công cụ CLI hỏi nhanh DeepSeek
│   │   └── test_run.py        # Kịch bản kiểm tra nhanh DeepSeek Client
│   ├── handlers/              # Bộ xử lý yêu cầu theo từng nhóm route
│   ├── network/               # TCP Socket Server đa luồng, Router & giao thức Framing
│   ├── services/              # Nghiệp vụ chấm điểm 6 tiêu chí, lưu trữ phiên quét & AI service
│   ├── config.py              # Cấu hình Backend Server & CSDL
│   ├── requirements.txt       # Danh sách thư viện phụ thuộc Backend
│   └── run_server.py          # Điểm khởi chạy Backend TCP Server
│
├── frontend/                  # Kiến trúc MVVM (Data / ViewModel / UI)
│   ├── assets/                # Phông chữ Geist Mono & biểu tượng giao diện (icons/)
│   ├── data/
│   │   ├── api/               # TCP Socket Client động, giao thức Framing & API Service
│   │   ├── model/             # Data Model thuần (Dataclass DTO: Project, AnalysisSession, Issue, FileSummary, ScoringConfig)
│   │   └── repository/        # 5 Repositories & workers/ (QThread bất đồng bộ)
│   ├── viewmodel/             # BaseViewModel & 5 ViewModels điều phối trạng thái UI
│   ├── ui/
│   │   ├── theme/             # Bảng màu, QSS, định dạng phông chữ & kiểu biểu đồ
│   │   ├── navigation/        # Cửa sổ chính MainWindow & thanh điều hướng
│   │   ├── table_models/      # Qt TableModel & ProxyModel cho bảng PyQt6
│   │   ├── components/        # Thành phần UI dùng chung, biểu đồ & dialogs/
│   │   └── screens/           # 5 màn hình (projects, analysis, issues, history, settings)
│   ├── reports/               # Mẫu HTML & bộ sinh báo cáo phân tích
│   ├── utils/                 # Tiện ích tính điểm và định dạng trích đoạn mã nguồn
│   ├── config.py              # Cấu hình động Host/Port Backend & AI Endpoint/Model
│   └── run_client.py          # Điểm khởi chạy Desktop GUI
│
├── shared/                    # Giao thức mạng TCP Framing dùng chung (protocol.py)
├── .bandit                   # Cấu hình kiểm tra bảo mật Bandit
├── .pylintrc                  # Cấu hình chất lượng mã nguồn Pylint
├── .gitignore                 # Bộ lọc tệp tạm, môi trường, backend/.env & backend/deepseek/config.json
├── requirements.txt           # Danh sách đầy đủ thư viện phụ thuộc (Backend, AI Proxy, Frontend)
└── README.md
```

---

## Hướng dẫn cài đặt & Khởi chạy

### 1. Cài đặt môi trường

Khuyến nghị sử dụng **Python 3.10+**:

```bash
pip install -r requirements.txt
```

### 2. Khởi động Backend TCP Server

```bash
python backend/run_server.py
```

*Server mặc định lắng nghe tại `127.0.0.1:8000`, kết nối tới MySQL theo cấu hình `backend/.env` (chạy `backend/data/database/schema.sql` nếu tạo DB mới) và tự động migration lược đồ.*

### 3. (Tùy chọn) Khởi động DeepSeek AI Proxy Server

Sao chép `backend/deepseek/config.example.json` thành `backend/deepseek/config.json`, điền thông tin xác thực của bạn (tệp này đã được bỏ qua trong `.gitignore`), sau đó chạy:

```bash
python backend/deepseek/main.py
```

*Proxy lắng nghe tại `http://127.0.0.1:8001` với endpoint `/chat` và `/health`.*

### 4. Khởi động Desktop Client GUI

```bash
python frontend/run_client.py
```

---

## Kiểm tra cú pháp & Chất lượng mã nguồn

```bash
python -m compileall -q backend frontend shared
python -m pylint backend frontend shared
python -m bandit -r backend frontend shared -c .bandit
```
