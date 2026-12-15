"""Bộ quy tắc gợi ý phân tích và mẫu mã sửa lỗi theo từng công cụ kiểm định."""

from __future__ import annotations

import re
from typing import Any

_BANDIT_RULES: dict[str, tuple[str, str]] = {
    "B608": (
        "Truy vấn cơ sở dữ liệu có dấu hiệu ghép hoặc nội suy chuỗi trực tiếp (Bandit B608), "
        "tiềm ẩn lỗ hổng SQL Injection cho phép kẻ tấn công đọc hoặc thay đổi dữ liệu trái phép.",
        "# Khuyến nghị: Sử dụng câu lệnh SQL tham số hóa (Parameterized Query)\n"
        "cursor.execute('SELECT * FROM users WHERE username = %s', (username,))",
    ),
    "B324": (
        "Thuật toán băm yếu (MD5/SHA1) không còn an toàn trước tấn công đụng độ và dò tìm mật khẩu (Bandit B324).",
        "# Khuyến nghị: Dùng hashlib.sha256 cho kiểm tra toàn vẹn hoặc bcrypt cho mật khẩu\n"
        "import hashlib\n"
        "digest = hashlib.sha256(data.encode('utf-8')).hexdigest()",
    ),
    "B303": (
        "Sử dụng hàm băm mật mã không an toàn (MD5/SHA1 - Bandit B303), dễ bị bẻ khóa hoặc giả mạo chữ ký.",
        "# Khuyến nghị: Thay thế bằng SHA-256/SHA-512 hoặc bcrypt/argon2 cho mật khẩu\n"
        "import bcrypt\n"
        "hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())",
    ),
    "B201": (
        "Ứng dụng web Flask đang bật chế độ debug=True (Bandit B201), có thể làm lộ công cụ thực thi mã Werkzeug "
        "và thông tin nhạy cảm trên môi trường triển khai.",
        "# Khuyến nghị: Tắt debug trên production và điều khiển qua biến môi trường\n"
        "import os\n"
        "is_debug = os.getenv('FLASK_DEBUG', 'false').lower() == 'true'\n"
        "app.run(host='127.0.0.1', port=5000, debug=is_debug)",
    ),
    "B104": (
        "Dịch vụ mạng lắng nghe trên tất cả giao diện 0.0.0.0 (Bandit B104), làm tăng bề mặt tấn công từ bên ngoài.",
        "# Khuyến nghị: Chỉ bind trên loopback 127.0.0.1 khi chạy cục bộ hoặc đứng sau reverse proxy\n"
        "import os\n"
        "host = os.getenv('APP_HOST', '127.0.0.1')\n"
        "server.bind((host, 8000))",
    ),
    "B105": (
        "Phát hiện chuỗi mật khẩu/khóa bí mật gán cứng trong biến mã nguồn (Bandit B105), "
        "có nguy cơ lộ thông tin xác thực qua kho lưu trữ Git.",
        "# Khuyến nghị: Đọc thông tin xác thực từ biến môi trường (.env)\n"
        "import os\n"
        "db_password = os.environ['DB_PASSWORD']",
    ),
    "B106": (
        "Phát hiện mật khẩu gán cứng truyền trực tiếp vào đối số hàm (Bandit B106).",
        "# Khuyến nghị: Nạp bí mật từ biến môi trường hoặc trình quản lý secrets\n"
        "import os\n"
        "connect(user='app_user', password=os.getenv('APP_DB_PASSWORD', ''))",
    ),
    "B107": (
        "Phát hiện giá trị mặc định của tham số hàm là mật khẩu gán cứng (Bandit B107).",
        "# Khuyến nghị: Đặt mặc định là None và bắt buộc cấu hình qua biến môi trường\n"
        "import os\n"
        "def ket_noi(password: str | None = None) -> None:\n"
        "    secret = password or os.environ['SERVICE_PASSWORD']",
    ),
    "B108": (
        "Sử dụng đường dẫn tệp tạm cố định trong /tmp (Bandit B108), dễ bị tấn công race condition hoặc symlink.",
        "# Khuyến nghị: Sử dụng module tempfile để tạo tệp/thư mục tạm an toàn\n"
        "import tempfile\n"
        "with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=True) as tmp:\n"
        "    tmp.write(content)",
    ),
    "B110": (
        "Khối try/except/pass nuốt trọn ngoại lệ mà không ghi log hoặc xử lý (Bandit B110), "
        "dễ che giấu lỗi bảo mật và sự cố vận hành.",
        "# Khuyến nghị: Bắt đúng loại ngoại lệ cụ thể và ghi log đầy đủ\n"
        "try:\n"
        "    thuc_hien_tac_vu()\n"
        "except (ValueError, OSError) as exc:\n"
        "    logger.warning('Xử lý tác vụ thất bại: %s', exc)",
    ),
    "B112": (
        "Khối try/except/continue bỏ qua ngoại lệ trong vòng lặp (Bandit B112) khiến lỗi bị ẩn giấu.",
        "# Khuyến nghị: Ghi nhận cảnh báo khi bỏ qua phần tử lỗi trong vòng lặp\n"
        "try:\n"
        "    xu_ly_muc(item)\n"
        "except ValueError as exc:\n"
        "    logger.warning('Bỏ qua mục không hợp lệ: %s', exc)\n"
        "    continue",
    ),
    "B301": (
        "Giải tuần tự hóa dữ liệu bằng pickle (Bandit B301) có thể dẫn đến thực thi mã tùy ý (RCE) "
        "nếu dữ liệu đầu vào không đáng tin cậy.",
        "# Khuyến nghị: Thay thế pickle bằng định dạng JSON an toàn\n"
        "import json\n"
        "data = json.loads(raw_payload)",
    ),
    "B302": (
        "Sử dụng marshal để giải tuần tự hóa dữ liệu (Bandit B302) tiềm ẩn rủi ro thực thi mã và mất an toàn.",
        "# Khuyến nghị: Dùng json thay cho marshal khi trao đổi dữ liệu\n"
        "import json\n"
        "data = json.loads(raw_payload)",
    ),
    "B403": (
        "Import module pickle/cPickle không an toàn khi xử lý dữ liệu từ nguồn ngoài (Bandit B403).",
        "# Khuyến nghị: Chuyển sang sử dụng json cho tuần tự hóa dữ liệu\n"
        "import json\n"
        "payload_text = json.dumps(data, ensure_ascii=False)",
    ),
    "B310": (
        "Mở URL bằng urllib/urlopen mà chưa kiểm tra scheme hợp lệ (Bandit B310), "
        "có thể bị lợi dụng đọc tệp nội bộ qua scheme file:// hoặc ftp://.",
        "# Khuyến nghị: Kiểm tra chặt scheme http/https trước khi mở URL\n"
        "from urllib.parse import urlparse\n"
        "from urllib.request import urlopen\n"
        "parsed = urlparse(url)\n"
        "if parsed.scheme not in ('http', 'https') or not parsed.netloc:\n"
        "    raise ValueError('URL không hợp lệ')\n"
        "with urlopen(url, timeout=10) as resp:  # nosec B310\n"
        "    content = resp.read()",
    ),
    "B311": (
        "Bộ sinh số giả ngẫu nhiên chuẩn (random) không đủ an toàn cho mục đích bảo mật/mật mã (Bandit B311).",
        "# Khuyến nghị: Sử dụng module secrets cho token, mật khẩu hoặc OTP\n"
        "import secrets\n"
        "token = secrets.token_urlsafe(32)",
    ),
    "B404": (
        "Import module subprocess (Bandit B404); cần đảm bảo mọi lời gọi tiến trình đều tắt shell "
        "và kiểm soát chặt tham số đầu vào.",
        "# Khuyến nghị: Chỉ truyền danh sách tham số cố định với shell=False\n"
        "import subprocess\n"
        "subprocess.run(['python', '--version'], check=True, shell=False)",
    ),
    "B602": (
        "Gọi subprocess với shell=True (Bandit B602) cho phép kẻ tấn công chèn thêm lệnh hệ điều hành.",
        "# Khuyến nghị: Tắt shell=False và truyền danh sách đối số tách rời\n"
        "import subprocess\n"
        "subprocess.run(['ls', '-la', target_dir], check=True, shell=False)",
    ),
    "B603": (
        "Lời gọi subprocess chưa qua xác thực đầu vào (Bandit B603); nếu tham số do người dùng kiểm soát "
        "có thể phát sinh lỗi thực thi lệnh ngoài ý muốn.",
        "# Khuyến nghị: Kiểm tra whitelist đối số, đặt shell=False và timeout rõ ràng\n"
        "import shutil, subprocess\n"
        "exe = shutil.which('git') or 'git'\n"
        "subprocess.run([exe, 'status'], check=True, shell=False, timeout=15)",
    ),
    "B605": (
        "Khởi chạy lệnh qua shell (os.system/os.popen - Bandit B605) dễ bị tấn công Command Injection.",
        "# Khuyến nghị: Thay os.system/os.popen bằng subprocess.run với shell=False\n"
        "import subprocess\n"
        "subprocess.run(['echo', safe_message], check=True, shell=False)",
    ),
    "B607": (
        "Thực thi tệp lệnh bằng đường dẫn tương đối/một phần (Bandit B607) có nguy cơ bị đánh tráo PATH.",
        "# Khuyến nghị: Xác định đường dẫn đầy đủ qua shutil.which() và dùng shell=False\n"
        "import shutil, subprocess\n"
        "tool_path = shutil.which('my_tool')\n"
        "if not tool_path:\n"
        "    raise FileNotFoundError('Không tìm thấy công cụ hợp lệ')\n"
        "subprocess.run([tool_path, '--check'], check=True, shell=False)",
    ),
    "B501": (
        "Vô hiệu hóa xác thực chứng chỉ SSL/TLS (verify=False - Bandit B501), "
        "khiến kết nối dễ bị nghe lén và giả mạo (MITM).",
        "# Khuyến nghị: Luôn bật xác thực chứng chỉ SSL (verify=True)\n"
        "import requests\n"
        "resp = requests.get(api_url, timeout=10, verify=True)",
    ),
    "B506": (
        "Sử dụng yaml.load() không an toàn (Bandit B506) có thể thực thi đối tượng Python tùy ý từ YAML độc hại.",
        "# Khuyến nghị: Luôn dùng yaml.safe_load() để phân tích dữ liệu YAML\n"
        "import yaml\n"
        "config = yaml.safe_load(yaml_text)",
    ),
    "B102": (
        "Sử dụng exec() để thực thi chuỗi mã động (Bandit B102), tiềm ẩn nguy cơ RCE nghiêm trọng.",
        "# Khuyến nghị: Loại bỏ exec(); dùng bảng ánh xạ hàm (dispatch dict) thay thế\n"
        "HANDLERS = {'sum': sum, 'max': max}\n"
        "ket_qua = HANDLERS[action](values)",
    ),
    "B307": (
        "Sử dụng eval() để đánh giá biểu thức chuỗi (Bandit B307), có thể dẫn đến thực thi mã tùy ý (RCE).",
        "# Khuyến nghị: Thay eval() bằng ast.literal_eval() hoặc json.loads()\n"
        "import ast\n"
        "safe_value = ast.literal_eval(user_input_string)",
    ),
    "B101": (
        "Sử dụng câu lệnh assert trong mã vận hành (Bandit B101); "
        "assert sẽ bị bỏ qua khi chạy Python với cờ tối ưu -O.",
        "# Khuyến nghị: Dùng kiểm tra điều kiện tường minh và ném ngoại lệ phù hợp\n"
        "if not is_valid:\n"
        "    raise ValueError('Dữ liệu đầu vào không hợp lệ')",
    ),
    "B113": (
        "Gửi yêu cầu HTTP không thiết lập timeout (Bandit B113), có thể làm treo luồng xử lý vô thời hạn.",
        "# Khuyến nghị: Luôn truyền tham số timeout cho mọi yêu cầu mạng\n"
        "import requests\n"
        "resp = requests.get(url, timeout=10)",
    ),
}

_MALWARE_RULES: dict[str, tuple[str, str]] = {
    "MAL_DYN_NET_EXEC": (
        "Phát hiện hành vi tải dữ liệu từ mạng rồi đưa thẳng vào eval()/exec() (MAL_DYN_NET_EXEC). "
        "Đây là mẫu dropper/RCE cực kỳ nguy hiểm.",
        "# Khuyến nghị: Xóa bỏ việc tải và thực thi mã từ xa; chỉ nhận dữ liệu JSON đã xác thực\n"
        "import json\n"
        "data = json.loads(response_text)",
    ),
    "MAL_DYN_EVAL": (
        "Phát hiện gọi hàm thực thi biểu thức động eval() (MAL_DYN_EVAL), dễ bị khai thác RCE.",
        "# Khuyến nghị: Thay thế eval() bằng ast.literal_eval() cho kiểu dữ liệu cơ bản\n"
        "import ast\n"
        "safe_result = ast.literal_eval(raw_expr)",
    ),
    "MAL_DYN_EXEC": (
        "Phát hiện gọi hàm thực thi mã động exec() (MAL_DYN_EXEC), tiềm ẩn nguy cơ chèn mã độc.",
        "# Khuyến nghị: Loại bỏ exec() và tái cấu trúc thành các hàm hoặc bảng ánh xạ cố định\n"
        "ACTIONS = {'start': start_job, 'stop': stop_job}\n"
        "ACTIONS[command_name]()",
    ),
    "MAL_DYN_COMPILE": (
        "Phát hiện biên dịch chuỗi mã nguồn động tại runtime qua compile() (MAL_DYN_COMPILE).",
        "# Khuyến nghị: Không biên dịch chuỗi mã lúc chạy; định nghĩa logic trực tiếp trong module\n"
        "def thuc_thi_an_toan(payload: dict) -> dict:\n"
        "    return {'status': 'ok', 'data': payload}",
    ),
    "MAL_DYN_IMPORT": (
        "Phát hiện nạp module động bằng __import__() hoặc importlib.import_module() (MAL_DYN_IMPORT), "
        "có thể bị lợi dụng để nạp mã độc ẩn danh.",
        "# Khuyến nghị: Dùng import tường minh hoặc giới hạn qua danh sách module cho phép (allowlist)\n"
        "ALLOWED_PLUGINS = {'json': json}\n"
        "module = ALLOWED_PLUGINS.get(plugin_name)",
    ),
    "MAL_DYN_GETATTR": (
        "Phát hiện dùng getattr() để truy xuất gián tiếp hàm nguy hiểm như eval/exec/compile/__import__ "
        "(MAL_DYN_GETATTR) nhằm né tránh bộ kiểm tra tĩnh.",
        "# Khuyến nghị: Xóa bỏ lời gọi getattr() tới hàm thực thi động; gọi hàm an toàn trực tiếp\n"
        "import ast\n"
        "parsed_data = ast.literal_eval(input_text)",
    ),
    "MAL_REV_SHELL": (
        "Phát hiện tổ hợp kết nối socket kết hợp với tiến trình shell/dup2/pty (MAL_REV_SHELL). "
        "Đây là dấu hiệu đặc trưng của Reverse Shell / Backdoor.",
        "# Khuyến nghị: Gỡ bỏ ngay đoạn mã kết nối socket điều khiển shell trái phép và kiểm tra toàn bộ máy chủ\n"
        "raise PermissionError('Hành vi mở shell điều khiển từ xa bị cấm')",
    ),
    "MAL_BACKDOOR_PTY": (
        "Phát hiện mở shell tương tác hệ điều hành qua pty.spawn() (MAL_BACKDOOR_PTY), "
        "thường dùng trong backdoor chiếm quyền điều khiển.",
        "# Khuyến nghị: Xóa bỏ pty.spawn() khỏi mã nguồn ứng dụng\n"
        "raise PermissionError('Không được phép mở shell tương tác trực tiếp')",
    ),
    "MAL_OBF_EXEC_CHAIN": (
        "Phát hiện chuỗi giải mã/giải nén (base64/zlib/gzip/lzma/codecs) lồng trực tiếp vào eval/exec/compile "
        "(MAL_OBF_EXEC_CHAIN) — kỹ thuật che giấu payload mã độc điển hình.",
        "# Khuyến nghị: Giải mã riêng để kiểm tra nội dung thực tế, sau đó xóa bỏ hoàn toàn chuỗi thực thi ẩn\n"
        "raise SecurityError('Nghiêm cấm giải mã và thực thi payload ẩn tại runtime')",
    ),
    "MAL_OBF_MARSHAL": (
        "Phát hiện nạp bytecode Python tuần tự hóa qua marshal.loads() (MAL_OBF_MARSHAL) để che giấu mã độc.",
        "# Khuyến nghị: Không dùng marshal.loads() cho cấu hình hoặc logic; thay bằng JSON thuần\n"
        "import json\n"
        "config = json.loads(config_text)",
    ),
    "MAL_SYS_SYSTEM": (
        "Phát hiện thực thi lệnh hệ điều hành trực tiếp qua os.system() hoặc os.popen() (MAL_SYS_SYSTEM).",
        "# Khuyến nghị: Chuyển sang subprocess.run với danh sách tham số và shell=False\n"
        "import subprocess\n"
        "subprocess.run(['command', 'arg1'], check=True, shell=False)",
    ),
    "MAL_SYS_SHELL_TRUE": (
        "Phát hiện gọi subprocess với shell=True (MAL_SYS_SHELL_TRUE), tiềm ẩn lỗ hổng Command Injection.",
        "# Khuyến nghị: Đặt shell=False và truyền tham số dạng list\n"
        "import subprocess\n"
        "subprocess.run(['command', 'arg1', 'arg2'], check=True, shell=False)",
    ),
    "MAL_SYS_CTYPES": (
        "Phát hiện nạp thư viện liên kết động hoặc API cấp thấp qua ctypes (MAL_SYS_CTYPES), "
        "cần kiểm tra để đảm bảo không nạp DLL/shellcode trái phép.",
        "# Khuyến nghị: Chỉ gọi API hệ thống qua thư viện chuẩn Python nếu có thể; xác minh nguồn gốc DLL\n"
        "import platform\n"
        "system_name = platform.system()",
    ),
    "MAL_DESER_PICKLE": (
        "Phát hiện giải tuần tự hóa bằng pickle/cPickle (MAL_DESER_PICKLE), có thể kích hoạt mã độc khi unpickle.",
        "# Khuyến nghị: Thay thế pickle bằng json.loads() cho dữ liệu trao đổi\n"
        "import json\n"
        "obj = json.loads(raw_json_str)",
    ),
    "MAL_DESER_YAML": (
        "Phát hiện nạp YAML thiếu SafeLoader (MAL_DESER_YAML), cho phép khởi tạo đối tượng Python nguy hiểm.",
        "# Khuyến nghị: Sử dụng yaml.safe_load() hoặc truyền Loader=yaml.SafeLoader\n"
        "import yaml\n"
        "data = yaml.safe_load(yaml_content)",
    ),
    "MAL_ENTROPY_HIGH": (
        "Phát hiện chuỗi ASCII dài có độ hỗn loạn Shannon Entropy cao (MAL_ENTROPY_HIGH), "
        "nghi vấn khóa bí mật hardcode hoặc chuỗi payload mã hóa.",
        "# Khuyến nghị: Nếu là API key/secret, chuyển sang biến môi trường; nếu là payload lạ, hãy xóa bỏ\n"
        "import os\n"
        "api_secret = os.getenv('APP_API_SECRET', '')",
    ),
    "MAL_SUSPICIOUS_FILE": (
        "Phát hiện tệp nhị phân thực thi hoặc script hệ thống lạ (.exe, .dll, .so, .bat, .sh, .ps1) "
        "nằm trong mã nguồn dự án (MAL_SUSPICIOUS_FILE).",
        "# Khuyến nghị: Xóa bỏ tệp nhị phân/script lạ khỏi repo và kiểm tra lịch sử commit + mã băm SHA-256\n"
        "# git rm --cached path/to/suspicious_file",
    ),
    "MAL_PY_SECRET_KEY": (
        "Phát hiện khóa API hoặc khóa bí mật gán cứng trong mã nguồn hoặc chú thích (MAL_PY_SECRET_KEY). "
        "Kẻ tấn công có thể khai thác trực tiếp nếu mã nguồn được đẩy lên Git.",
        "# Khuyến nghị: Thu hồi khóa cũ ngay, xóa khỏi mã nguồn/comment và nạp từ biến môi trường\n"
        "import os\n"
        "api_key = os.environ['OPENAI_API_KEY']",
    ),
    "MAL_PY_DB_URI_SECRET": (
        "Chuỗi kết nối cơ sở dữ liệu chứa tài khoản và mật khẩu gán cứng trực tiếp (MAL_PY_DB_URI_SECRET), "
        "tiềm ẩn nguy cơ lộ quyền truy cập CSDL sản xuất.",
        "# Khuyến nghị: Đọc URI kết nối cơ sở dữ liệu từ biến môi trường (.env)\n"
        "import os\n"
        "app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']",
    ),
    "MAL_PY_PLAINTEXT_PASSWORD": (
        "Mật khẩu người dùng đang được lưu hoặc so sánh trực tiếp ở dạng văn bản thuần (MAL_PY_PLAINTEXT_PASSWORD), "
        "dẫn tới lộ toàn bộ mật khẩu nếu CSDL bị rò rỉ.",
        "# Khuyến nghị: Luôn băm mật khẩu bằng Werkzeug Security hoặc bcrypt/argon2\n"
        "from werkzeug.security import generate_password_hash, check_password_hash\n"
        "hashed = generate_password_hash(form.password.data)\n"
        "is_valid = check_password_hash(user.password, form.password.data)",
    ),
}

_LINT_RULE_SPECS: list[tuple[tuple[str, ...], str, str]] = [
    (
        ("W0212",),
        "Truy cập trực tiếp thành viên nội bộ (protected/private có tiền tố '_') từ bên ngoài lớp "
        "({tool} {code}). Điều này phá vỡ tính đóng gói và dễ gãy khi lớp thay đổi nội bộ.",
        "# Khuyến nghị: Cung cấp phương thức công khai hoặc @property trên lớp sở hữu\n"
        "class DichVu:\n"
        "    def __init__(self) -> None:\n"
        "        self._trang_thai = 'ready'\n\n"
        "    @property\n"
        "    def trang_thai(self) -> str:\n"
        "        return self._trang_thai",
    ),
    (
        ("W0611", "F401"),
        "Khai báo import không được sử dụng trong module ({tool} {code}), "
        "làm tăng thời gian nạp và gây nhiễu mã nguồn.",
        "# Khuyến nghị: Xóa dòng import dư thừa hoặc khai báo __all__ nếu cố ý re-export",
    ),
    (
        ("W0612", "F841", "W0613"),
        "Tồn tại biến cục bộ hoặc tham số không được sử dụng ({tool} {code}), "
        "có thể là dấu hiệu logic chưa hoàn thiện hoặc mã thừa.",
        "# Khuyến nghị: Xóa biến thừa hoặc đổi tên thành '_' nếu cố ý bỏ qua giá trị\n"
        "gia_tri, _ = lay_cap_du_lieu()",
    ),
    (
        ("W0718", "W0702", "E722", "B001"),
        "Bắt ngoại lệ quá rộng hoặc bare except ({tool} {code}) có thể che khuất lỗi nghiêm trọng "
        "như KeyboardInterrupt hoặc lỗi lập trình.",
        "# Khuyến nghị: Chỉ bắt đúng lớp ngoại lệ dự kiến và ghi log\n"
        "try:\n"
        "    ket_qua = xu_ly_du_lieu(dau_vao)\n"
        "except (ValueError, KeyError) as exc:\n"
        "    logger.warning('Dữ liệu không hợp lệ: %s', exc)",
    ),
    (
        ("E0602", "F821", "E0401", "E1101"),
        "Lỗi tham chiếu biểu tượng, thuộc tính hoặc import không hợp lệ ({tool} {code}): "
        "{msg}. Cần xử lý ngay để tránh lỗi runtime NameError/AttributeError/ImportError.",
        "# Khuyến nghị: Kiểm tra chính tả tên biến/thuộc tính, phạm vi khai báo và câu lệnh import",
    ),
    (
        ("W0102",),
        "Sử dụng đối tượng có thể thay đổi (list/dict) làm giá trị mặc định của tham số hàm ({code}), "
        "gây rò rỉ trạng thái giữa các lần gọi hàm.",
        "# Khuyến nghị: Đặt mặc định là None và khởi tạo mới bên trong hàm\n"
        "def them_muc(muc: str, danh_sach: list[str] | None = None) -> list[str]:\n"
        "    ket_qua = list(danh_sach) if danh_sach is not None else []\n"
        "    ket_qua.append(muc)\n"
        "    return ket_qua",
    ),
    (
        ("W1514",),
        "Mở tệp văn bản không chỉ định encoding ({code}), dễ gây lỗi UnicodeDecodeError trên Windows.",
        "# Khuyến nghị: Luôn chỉ định encoding='utf-8' khi mở tệp văn bản\n"
        "with open(file_path, 'r', encoding='utf-8') as f:\n"
        "    noi_dung = f.read()",
    ),
    (
        ("C0301", "E501", "E302", "E303", "W291", "W292", "W293"),
        "Vi phạm định dạng PEP 8 về độ dài dòng hoặc khoảng trắng ({tool} {code}): {msg}",
        "# Khuyến nghị: Ngắt dòng bằng dấu ngoặc () hoặc định dạng tự động theo chuẩn PEP 8\n"
        "# python -m black <file.py>",
    ),
    (
        ("C0114", "C0115", "C0116", "C0103"),
        "Vi phạm quy ước đặt tên hoặc thiếu docstring tài liệu ({tool} {code}): {msg}",
        "# Khuyến nghị: Bổ sung docstring ngắn gọn và đặt tên theo chuẩn snake_case / PascalCase\n"
        "def tinh_tong(a: int, b: int) -> int:\n"
        "    \"\"\"Tính tổng hai số nguyên.\"\"\"\n"
        "    return a + b",
    ),
    (
        ("R0912", "R0913", "R0914", "R0915", "R0801", "C901"),
        "Cảnh báo cấu trúc/độ phức tạp hàm ({tool} {code}): {msg}. "
        "Hàm quá dài, nhiều tham số hoặc trùng lặp logic làm giảm khả năng bảo trì.",
        "# Khuyến nghị: Tách thành các hàm hỗ trợ nhỏ hơn hoặc gom tham số vào dataclass\n"
        "from dataclasses import dataclass\n\n"
        "@dataclass\n"
        "class TuyChonXuLy:\n"
        "    timeout: int = 30\n"
        "    strict: bool = True",
    ),
]
_LINT_RULE_MAP: dict[str, tuple[str, str]] = {
    ma: (mau_phan_tich, ban_va)
    for cac_ma, mau_phan_tich, ban_va in _LINT_RULE_SPECS
    for ma in cac_ma
}
_LINT_GROUP_DESC: dict[str, str] = {
    "E": "lỗi cú pháp/ngữ nghĩa có thể gây hỏng chương trình khi chạy",
    "F": "lỗi cú pháp/ngữ nghĩa có thể gây hỏng chương trình khi chạy",
    "W": "cảnh báo chất lượng hoặc hành vi dễ phát sinh lỗi tiềm ẩn",
    "R": "gợi ý tái cấu trúc nhằm giảm độ phức tạp và trùng lặp",
}
_BANDIT_XML_CODES = frozenset({
    "B314", "B315", "B316", "B317", "B318", "B319", "B320",
    "B405", "B406", "B407", "B408", "B409", "B410",
})
_MULTI_LANG_RULES: dict[str, tuple[str, str]] = {
    "ML_SEC_EVAL": (
        "Phát hiện lời gọi thực thi mã động (eval / new Function / chuỗi truyền vào timer) trong mã nguồn "
        "đa ngôn ngữ ({code}), tiềm ẩn lỗ hổng thực thi mã tùy ý (RCE/Code Injection).",
        "// Khuyến nghị: Loại bỏ eval(), dùng JSON.parse() hoặc bảng ánh xạ hàm an toàn\n"
        "const data = JSON.parse(rawPayload);\n"
        "const handlers = { sum: (a, b) => a + b };\n"
        "const result = handlers[action]?.(x, y);",
    ),
    "ML_SEC_XSS_DOM": (
        "Phát hiện gán hoặc chèn HTML trực tiếp vào DOM (innerHTML, outerHTML, document.write, "
        "dangerouslySetInnerHTML, v-html - {code}), dễ bị tấn công Cross-Site Scripting (XSS).",
        "// Khuyến nghị: Dùng textContent cho văn bản thuần hoặc làm sạch bằng DOMPurify trước khi render HTML\n"
        "element.textContent = userInput;\n"
        "// Hoặc: element.innerHTML = DOMPurify.sanitize(userHtml);",
    ),
    "ML_SEC_SQLI": (
        "Truy vấn SQL có dấu hiệu ghép hoặc nội suy chuỗi trực tiếp từ biến đầu vào ({code}), "
        "tiềm ẩn lỗ hổng SQL Injection nghiêm trọng.",
        "// Khuyến nghị: Luôn dùng câu lệnh tham số hóa (Parameterized Query / Prepared Statement)\n"
        "const rows = await db.query('SELECT id, username FROM users WHERE email = ?', [email]);",
    ),
    "ML_SEC_CMD_EXEC": (
        "Phát hiện lời gọi thực thi lệnh hệ điều hành qua shell hoặc hàm exec/system ({code}), "
        "dễ bị khai thác Command Injection nếu tham số chưa được kiểm soát.",
        "// Khuyến nghị: Dùng execFile/spawn với mảng tham số cố định và tắt shell (shell: false)\n"
        "import { execFile } from 'node:child_process';\n"
        "execFile('git', ['status'], { shell: false }, (err, stdout) => { /* ... */ });",
    ),
    "ML_SEC_SECRET": (
        "Phát hiện khóa bí mật, API key, token hoặc mật khẩu gán cứng trong mã nguồn ({code}), "
        "dễ bị lộ thông tin nhạy cảm qua kho lưu trữ mã nguồn.",
        "// Khuyến nghị: Nạp khóa bí mật từ biến môi trường (.env) hoặc dịch vụ quản lý secrets\n"
        "const apiSecret = process.env.APP_API_SECRET ?? '';",
    ),
    "ML_SEC_UNSAFE_C": (
        "Sử dụng hàm thao tác chuỗi/bộ nhớ không kiểm tra kích thước đệm trong C/C++ "
        "(strcpy, strcat, sprintf, gets - {code}), gây nguy cơ tràn bộ đệm (Buffer Overflow).",
        "// Khuyến nghị: Thay bằng hàm có giới hạn độ dài bộ đệm như snprintf/strncpy/fgets\n"
        "snprintf(buffer, sizeof(buffer), \"%s\", user_input);",
    ),
    "ML_SEC_PHP_INPUT": (
        "Sử dụng trực tiếp dữ liệu đầu vào PHP ($_GET, $_POST, $_REQUEST, $_COOKIE - {code}) "
        "chưa qua lọc/escape, dễ dẫn đến XSS, SQL Injection hoặc Local File Inclusion.",
        "// Khuyến nghị: Lọc đầu vào bằng filter_input() và thoát ký tự HTML trước khi xuất\n"
        "$username = filter_input(INPUT_POST, 'username', FILTER_SANITIZE_SPECIAL_CHARS);\n"
        "echo htmlspecialchars($username ?? '', ENT_QUOTES, 'UTF-8');",
    ),
    "ML_CC_HIGH": (
        "Hàm/khối lệnh đa ngôn ngữ có độ phức tạp Cyclomatic Complexity cao ({code}): {msg}. "
        "Nhiều nhánh rẽ lồng nhau làm giảm khả năng đọc hiểu, bảo trì và kiểm thử đơn vị.",
        "// Khuyến nghị: Tách nhánh xử lý thành các hàm nhỏ đơn nhiệm và dùng early return\n"
        "function processOrder(order) {\n"
        "  if (!isValidOrder(order)) return null;\n"
        "  return persistOrder(normalizeOrder(order));\n"
        "}",
    ),
    "ML_STYLE_LONG_LINE": (
        "Dòng mã nguồn vượt quá độ dài khuyến nghị ({code}): {msg}.",
        "// Khuyến nghị: Ngắt dòng theo đối số/biểu thức hoặc chạy bộ định dạng tự động (Prettier / clang-format)",
    ),
    "ML_STYLE_LONG_FILE": (
        "Tệp mã nguồn có kích thước/số dòng lớn ({code}): {msg}, cần chia tách theo trách nhiệm.",
        "// Khuyến nghị: Tách logic thành các module/component nhỏ hơn theo từng chức năng riêng biệt",
    ),
    "ML_STYLE_DEBUG": (
        "Còn sót câu lệnh ghi log gỡ lỗi hoặc điểm dừng trong mã nguồn ({code}): {msg}.",
        "// Khuyến nghị: Gỡ bỏ lệnh debug (console.log/debugger/var_dump) hoặc thay bằng logger có cấu hình level",
    ),
}


def _ket_qua_du_phong(phan_tich: str, ban_va: str, triage: str = "confirmed_risk") -> dict[str, str]:
    """Đóng gói cấu trúc phản hồi gợi ý chuẩn."""
    return {"analysis": phan_tich, "triage": triage, "fixed_code": ban_va}


def _goi_y_radon(ma_loi: str, thong_bao_goc: str) -> dict[str, str]:
    """Sinh gợi ý chuyên biệt cho các cảnh báo từ Radon (CC, MI, Parse/Read Error)."""
    if ma_loi.startswith("RADON_CC"):
        khop_ten = re.search(r"'([^']+)'", thong_bao_goc)
        khop_cc = re.search(r"CC\s*=\s*(\d+)", thong_bao_goc)
        khop_hang = re.search(r"Hạng\s+([A-F])", thong_bao_goc)
        ten_khoi = khop_ten.group(1) if khop_ten else "hàm/lớp mục tiêu"
        chi_so_cc = khop_cc.group(1) if khop_cc else "cao"
        hang_cc = f" (Hạng {khop_hang.group(1)})" if khop_hang else ""

        phan_tich = (
            f"Khối mã '{ten_khoi}' có độ phức tạp Cyclomatic Complexity cao (CC = {chi_so_cc}{hang_cc}). "
            "Quá nhiều nhánh rẽ lồng nhau khiến luồng thực thi khó đọc, dễ phát sinh lỗi logic khi sửa đổi "
            "và rất khó viết unit test bao phủ hết các trường hợp."
        )
        ban_va = (
            f"# Khuyến nghị: Tách '{ten_khoi}' thành các hàm nhỏ đơn nhiệm và dùng early return\n"
            "def _kiem_tra_hop_le(payload: dict) -> None:\n"
            "    if not payload:\n"
            "        raise ValueError('Thiếu dữ liệu đầu vào')\n\n"
            "def _chuan_hoa_du_lieu(payload: dict) -> dict:\n"
            "    return {k: v for k, v in payload.items() if v is not None}\n\n"
            "def xu_ly_chinh(payload: dict) -> dict:\n"
            "    _kiem_tra_hop_le(payload)\n"
            "    du_lieu_sach = _chuan_hoa_du_lieu(payload)\n"
            "    return luu_ket_qua(du_lieu_sach)"
        )
        return _ket_qua_du_phong(phan_tich, ban_va)

    if ma_loi.startswith("RADON_MI"):
        khop_mi = re.search(r"MI\s*=\s*([0-9.]+)", thong_bao_goc)
        chi_so_mi = khop_mi.group(1) if khop_mi else "thấp"
        phan_tich = (
            f"Chỉ số bảo trì Maintainability Index của tệp đang ở mức thấp (MI = {chi_so_mi}). "
            "Nguyên nhân thường do tệp quá dài, mật độ biểu thức phức tạp cao, trùng lặp mã hoặc thiếu tài liệu hàm."
        )
        ban_va = (
            "# Khuyến nghị: Chia nhỏ module theo trách nhiệm, loại bỏ mã trùng lặp và bổ sung docstring\n"
            "def buoc_mot(data: list[str]) -> list[str]:\n"
            "    \"\"\"Làm sạch danh sách đầu vào trước khi xử lý.\"\"\"\n"
            "    return [item.strip() for item in data if item.strip()]"
        )
        return _ket_qua_du_phong(phan_tich, ban_va)

    if ma_loi == "RADON_PARSE_ERR":
        phan_tich = (
            "Radon không thể phân tích cú pháp tệp Python (RADON_PARSE_ERR), "
            "thường do lỗi thụt lề, thiếu dấu đóng ngoặc/hai chấm hoặc cú pháp không tương thích phiên bản Python."
        )
        ban_va = (
            "# Khuyến nghị: Kiểm tra nhanh lỗi cú pháp bằng trình biên dịch Python\n"
            "# python -m py_compile path/to/file.py"
        )
        return _ket_qua_du_phong(phan_tich, ban_va)

    if ma_loi == "RADON_READ_ERR":
        phan_tich = (
            "Không thể đọc nội dung tệp khi đo chỉ số Radon (RADON_READ_ERR), "
            "có thể do sai bảng mã ký tự hoặc thiếu quyền truy cập tệp."
        )
        ban_va = (
            "# Khuyến nghị: Lưu tệp nguồn với bảng mã UTF-8 chuẩn và kiểm tra quyền đọc\n"
            "# -*- coding: utf-8 -*-"
        )
        return _ket_qua_du_phong(phan_tich, ban_va)

    return _ket_qua_du_phong(
        f"Cảnh báo độ phức tạp/bảo trì từ Radon ({ma_loi or 'RADON'}): {thong_bao_goc}",
        "# Khuyến nghị: Chia nhỏ hàm phức tạp thành các hàm đơn nhiệm và bổ sung unit test",
    )


def _trich_xuat_thong_tin_pip_audit(thong_bao_goc: str, issue: dict[str, Any]) -> tuple[str, str, str]:
    """Trích xuất tên gói, phiên bản đang cài và danh sách bản vá từ issue pip-audit."""
    ten_goi = str(issue.get("package") or "").strip()
    phien_ban = str(issue.get("installed_version") or "").strip()
    cac_ban_va = issue.get("fix_versions") or []
    chuoi_ban_va = ", ".join(str(v) for v in cac_ban_va) if isinstance(cac_ban_va, list) and cac_ban_va else ""

    if not ten_goi:
        khop_goi = re.search(r"([A-Za-z0-9_.\-]+)==([A-Za-z0-9_.\-+]+)", thong_bao_goc)
        if khop_goi:
            ten_goi, phien_ban = khop_goi.group(1), khop_goi.group(2)

    if not chuoi_ban_va:
        khop_va = re.search(r"Bản vá khuyến nghị:\s*(.+?)\.?$", thong_bao_goc)
        if khop_va:
            chuoi_ban_va = khop_va.group(1).strip()

    return ten_goi, phien_ban, chuoi_ban_va


def _goi_y_pip_audit(ma_loi: str, thong_bao_goc: str, issue: dict[str, Any]) -> dict[str, str]:
    """Sinh gợi ý nâng cấp thư viện phụ thuộc cho cảnh báo CVE/PYSEC từ pip-audit."""
    ten_goi, phien_ban_hien_tai, chuoi_ban_va = _trich_xuat_thong_tin_pip_audit(thong_bao_goc, issue)
    ma_hien_thi = ma_loi or str(issue.get("vuln_id") or "CVE")
    ten_hien_thi = (
        f"{ten_goi}=={phien_ban_hien_tai}" if ten_goi and phien_ban_hien_tai else (ten_goi or "thư viện")
    )
    co_ban_va = bool(chuoi_ban_va) and "chưa có bản vá" not in chuoi_ban_va.lower()

    if co_ban_va:
        phien_ban_muc_tieu = chuoi_ban_va.split(",")[0].strip()
        goi_can_cap_nhat = ten_goi or "<package>"
        return _ket_qua_du_phong(
            f"Thư viện phụ thuộc {ten_hien_thi} tồn tại lỗ hổng bảo mật đã công bố ({ma_hien_thi}). "
            f"Phiên bản đã vá khuyến nghị: {chuoi_ban_va}. Cần nâng cấp gói phụ thuộc để loại bỏ nguy cơ bị khai thác.",
            f"# Khuyến nghị: Nâng cấp gói và ghim phiên bản an toàn trong requirements.txt\n"
            f"# pip install --upgrade \"{goi_can_cap_nhat}>={phien_ban_muc_tieu}\"\n"
            f"{goi_can_cap_nhat}>={phien_ban_muc_tieu}",
        )

    return _ket_qua_du_phong(
        f"Thư viện phụ thuộc {ten_hien_thi} ghi nhận lỗ hổng {ma_hien_thi} nhưng chưa có bản vá chính thức. "
        "Cần rà soát mức độ ảnh hưởng, giới hạn đầu vào tin cậy hoặc cân nhắc thư viện thay thế an toàn.",
        "# Khuyến nghị: Kiểm tra lại bản vá mới nhất từ PyPA và cô lập bề mặt sử dụng gói\n"
        "# pip-audit -r requirements.txt",
    )


def _goi_y_project_health(tep: str, thong_bao_goc: str) -> dict[str, str]:
    """Sinh gợi ý bổ sung cấu trúc dự án chuẩn mực cho cảnh báo từ project_health."""
    tep_thuong = tep.lower()
    thong_bao_thuong = thong_bao_goc.lower()

    if "readme" in tep_thuong or "readme" in thong_bao_thuong:
        return _ket_qua_du_phong(
            "Dự án chưa có tệp README hướng dẫn sử dụng (README.md), "
            "khiến người phát triển và vận hành khó nắm bắt kiến trúc, cách cài đặt và quy trình chạy.",
            "# Tạo tệp README.md tại thư mục gốc dự án:\n"
            "# Tên Dự Án\n\n"
            "## Cài đặt\n"
            "pip install -r requirements.txt\n\n"
            "## Chạy ứng dụng & Kiểm thử\n"
            "pytest -q",
        )

    if "license" in tep_thuong or "giấy phép" in thong_bao_thuong:
        return _ket_qua_du_phong(
            "Dự án chưa có tệp LICENSE khai báo giấy phép sử dụng mã nguồn, "
            "gây mơ hồ về bản quyền và điều khoản phân phối phần mềm.",
            "# Khuyến nghị: Tạo tệp LICENSE tại thư mục gốc (ví dụ giấy phép MIT)\n"
            "# MIT License - Copyright (c) 2026 <Author>\n"
            "# Permission is hereby granted, free of charge, to any person obtaining a copy...",
        )

    if "test" in tep_thuong or "test" in thong_bao_thuong:
        return _ket_qua_du_phong(
            "Dự án thiếu thư mục kiểm thử tự động (tests/), làm tăng rủi ro lỗi hồi quy "
            "mỗi khi chỉnh sửa hoặc nâng cấp mã nguồn.",
            "# Khuyến nghị: Tạo thư mục tests/ và bổ sung bài kiểm thử cơ bản với pytest\n"
            "# tests/test_basic.py\n"
            "def test_smoke() -> None:\n"
            "    assert True",
        )

    return _ket_qua_du_phong(
        f"Thiếu thành phần cấu trúc chuẩn mực của dự án: {thong_bao_goc}",
        "# Khuyến nghị: Bổ sung đầy đủ README.md, LICENSE, .gitignore và thư mục tests/ ở thư mục gốc",
    )


def _goi_y_lint(cong_cu: str, ma_loi: str, thong_bao_goc: str) -> dict[str, str]:
    """Sinh gợi ý sửa lỗi chất lượng tĩnh và chuẩn PEP 8 cho Pylint và Flake8."""
    ten_cong_cu = cong_cu.upper()
    ma_chuan = "W0212" if (not ma_loi and "protected-access" in thong_bao_goc.lower()) else ma_loi

    if ma_chuan in _LINT_RULE_MAP:
        mau_phan_tich, ban_va = _LINT_RULE_MAP[ma_chuan]
        return _ket_qua_du_phong(
            mau_phan_tich.format(tool=ten_cong_cu, code=ma_chuan, msg=thong_bao_goc),
            ban_va,
        )

    mo_ta_nhom = _LINT_GROUP_DESC.get(ma_chuan[:1], "vi phạm quy chuẩn phong cách PEP 8")
    return _ket_qua_du_phong(
        f"Phát hiện {mo_ta_nhom} từ {ten_cong_cu} (Mã {ma_chuan or 'N/A'}): {thong_bao_goc}",
        f"# Khuyến nghị: Rà soát và xử lý trực tiếp theo thông báo {ma_chuan or ten_cong_cu} theo chuẩn PEP 8",
    )


def _goi_y_bandit(ma_loi: str, thong_bao_goc: str) -> dict[str, str]:
    """Sinh gợi ý khắc phục lỗ hổng bảo mật theo mã B-code của Bandit."""
    if ma_loi in _BANDIT_RULES:
        phan_tich, ban_va = _BANDIT_RULES[ma_loi]
        return _ket_qua_du_phong(phan_tich, ban_va)

    if ma_loi in _BANDIT_XML_CODES:
        return _ket_qua_du_phong(
            f"Phát hiện sử dụng bộ phân tích XML tiêu chuẩn dễ bị tấn công XXE/XML Bomb (Bandit {ma_loi}).",
            "# Khuyến nghị: Sử dụng thư viện defusedxml thay thế các module xml chuẩn\n"
            "import defusedxml.ElementTree as ET\n"
            "tree = ET.fromstring(xml_data)",
        )

    if ma_loi == "B701":
        return _ket_qua_du_phong(
            "Template Jinja2 tắt chế độ autoescape (Bandit B701), tiềm ẩn lỗ hổng Cross-Site Scripting (XSS).",
            "# Khuyến nghị: Bật autoescape=True khi khởi tạo Jinja2 Environment\n"
            "from jinja2 import Environment, select_autoescape\n"
            "env = Environment(autoescape=select_autoescape(['html', 'xml']))",
        )

    return _ket_qua_du_phong(
        f"Cảnh báo bảo mật từ Bandit (Mã kiểm thử: {ma_loi or 'N/A'}): {thong_bao_goc}",
        "# Khuyến nghị: Xác thực chặt dữ liệu đầu vào, tránh gọi hàm nguy hiểm và kiểm tra lại cấu hình an toàn",
    )


def _goi_y_malware_ast(ma_loi: str, thong_bao_goc: str, remediation_goc: str) -> dict[str, str]:
    """Sinh gợi ý xử lý cảnh báo mã độc tĩnh AST theo mã MAL_*."""
    if ma_loi in _MALWARE_RULES:
        phan_tich, ban_va = _MALWARE_RULES[ma_loi]
        return _ket_qua_du_phong(phan_tich, ban_va)

    if ma_loi.startswith("MAL_OBF_"):
        return _ket_qua_du_phong(
            f"Phát hiện hàm giải mã/giải nén dữ liệu nghi vấn che giấu mã độc ({ma_loi}): {thong_bao_goc}",
            "# Khuyến nghị: Giải mã dữ liệu kiểm tra thủ công để đảm bảo không ẩn chứa mã thực thi\n"
            "# Không truyền kết quả giải mã vào eval(), exec() hoặc marshal.loads()",
        )

    huong_dan = remediation_goc or "Kiểm tra thủ công đoạn mã bị gắn cờ và loại bỏ hành vi bất thường."
    return _ket_qua_du_phong(
        f"Cảnh báo hành vi nghi vấn mã độc từ Malware AST (Mã: {ma_loi or 'N/A'}): {thong_bao_goc}",
        f"# Khuyến nghị: {huong_dan}",
    )


def _goi_y_tu_khoa_tong_quat(
    cong_cu: str,
    ma_loi: str,
    thong_bao_goc: str,
    remediation_goc: str,
) -> dict[str, str]:
    """Fallback dựa trên ranh giới từ khóa chặt chỉ dành cho lỗi thủ công hoặc công cụ lạ."""
    van_ban = f"{ma_loi} {thong_bao_goc}".lower()

    if re.search(r"\b(eval|exec|ast\.literal_eval)\b", van_ban):
        return _ket_qua_du_phong(
            "Phát hiện hành vi gọi hàm thực thi mã động (eval/exec). "
            "Đây là lỗ hổng nghiêm trọng có thể dẫn đến thực thi mã từ xa (RCE).",
            "# Khuyến nghị: Thay thế hàm thực thi động bằng ast.literal_eval an toàn\n"
            "import ast\n"
            "safe_result = ast.literal_eval(user_input_string)",
        )

    if re.search(r"\bshell\s*=\s*true\b|\bos\.(system|popen)\b|\bsubprocess\b", van_ban):
        return _ket_qua_du_phong(
            "Lệnh hệ điều hành được gọi kèm shell=True hoặc qua hàm shell trực tiếp, "
            "tiềm ẩn nguy cơ chèn lệnh hệ thống (Command Injection).",
            "# Khuyến nghị: Sử dụng subprocess.run với danh sách tham số và shell=False\n"
            "import subprocess\n"
            "subprocess.run(['command', 'arg1', 'arg2'], check=True, shell=False)",
        )

    if re.search(r"\b(password|passwd|secret|api_key|token|entropy)\b", van_ban):
        return _ket_qua_du_phong(
            "Phát hiện dấu hiệu khóa bí mật, token hoặc mật khẩu trong mã nguồn. "
            "Cần tránh hardcode thông tin nhạy cảm trực tiếp.",
            "# Khuyến nghị: Đọc khóa bí mật từ biến môi trường thông qua tệp .env\n"
            "import os\n"
            "api_key = os.getenv('APP_SECRET_KEY', '')",
        )

    if re.search(
        r"\b(sql|sqli|cursor\.execute)\b|\b(select|insert|update|delete)\b.{0,40}\b(from|into|where|set)\b",
        van_ban,
    ):
        return _ket_qua_du_phong(
            "Truy vấn cơ sở dữ liệu có dấu hiệu định dạng chuỗi trực tiếp, "
            "tiềm ẩn nguy cơ SQL Injection nghiêm trọng.",
            "# Khuyến nghị: Sử dụng câu lệnh SQL tham số hóa (Parameterized Query)\n"
            "cursor.execute('SELECT * FROM users WHERE username = %s', (username,))",
        )

    nhan_cong_cu = cong_cu.upper() if cong_cu else "MANUAL"
    ban_va = (
        f"# Khuyến nghị: {remediation_goc}"
        if remediation_goc
        else "# Khuyến nghị: Rà soát đoạn mã liên quan, bổ sung kiểm tra đầu vào và kiểm thử đơn vị"
    )
    return _ket_qua_du_phong(
        f"Cảnh báo từ công cụ {nhan_cong_cu} (Mã kiểm thử: {ma_loi or 'N/A'}): {thong_bao_goc}",
        ban_va,
    )


def _goi_y_npm_audit(
    ma_loi: str,
    thong_bao_goc: str,
    remediation_goc: str,
    issue: dict[str, Any],
) -> dict[str, str]:
    """Sinh gợi ý nâng cấp thư viện phụ thuộc Node.js cho cảnh báo từ npm-audit."""
    ten_goi = str(issue.get("package") or "").strip()
    if not ten_goi:
        khop_goi = re.search(r"(?:gói|package)\s+([@A-Za-z0-9_./\-]+)", thong_bao_goc, re.IGNORECASE)
        if khop_goi:
            ten_goi = khop_goi.group(1).strip(" .,:;")

    ma_hien_thi = ma_loi or str(issue.get("vuln_id") or "NPM-AUDIT")
    ten_hien_thi = ten_goi or "phụ thuộc npm"
    huong_dan_them = f" {remediation_goc}" if remediation_goc else ""
    lenh_goi_y = f"npm install {ten_goi}@latest" if ten_goi else "npm audit fix"

    return _ket_qua_du_phong(
        f"Thư viện phụ thuộc Node.js ({ten_hien_thi}) ghi nhận lỗ hổng bảo mật ({ma_hien_thi}): "
        f"{thong_bao_goc}.{huong_dan_them}",
        f"# Khuyến nghị: Cập nhật gói phụ thuộc và đồng bộ package-lock.json\n"
        f"# {lenh_goi_y}\n"
        f"# npm audit fix",
    )


_MAU_CC_THEO_DUOI_TEP: dict[str, str] = {
    ".kt": (
        "// Khuyến nghị (Kotlin): Tách kiểm tra đầu vào bằng guard clause và tách hàm helper nhỏ\n"
        "fun xuLy(yeuCau: YeuCau?): KetQua? {\n"
        "    yeuCau ?: return null\n"
        "    return thucHienChinh(chuanHoa(yeuCau))\n"
        "}"
    ),
    ".java": (
        "// Khuyến nghị (Java): Áp dụng early return và tách từng bước xử lý thành method riêng\n"
        "public KetQua xuLy(YeuCau yeuCau) {\n"
        "    if (!hopLe(yeuCau)) return null;\n"
        "    return thucHienChinh(chuanHoa(yeuCau));\n"
        "}"
    ),
    ".php": (
        "// Khuyến nghị (PHP): Dùng guard clause và tách hàm đơn nhiệm\n"
        "function xuLy($yeuCau) {\n"
        "    if (!$yeuCau) return null;\n"
        "    return thucHienChinh($yeuCau);\n"
        "}"
    ),
}


def _lay_ban_va_cc_theo_tep(duong_dan_tep: str, ban_va_mac_dinh: str) -> str:
    """Chọn mẫu tái cấu trúc độ phức tạp phù hợp với đuôi tệp đang xem."""
    tep_thuong = duong_dan_tep.lower()
    for duoi_tep, mau in _MAU_CC_THEO_DUOI_TEP.items():
        if tep_thuong.endswith(duoi_tep):
            return mau
    return ban_va_mac_dinh


def _goi_y_multi_lang(
    ma_loi: str,
    thong_bao_goc: str,
    remediation_goc: str,
    duong_dan_tep: str = "",
) -> dict[str, str]:
    """Sinh gợi ý phân tích và bản vá theo bảng quy tắc cho bộ quét đa ngôn ngữ."""
    if ma_loi in _MULTI_LANG_RULES:
        mau_phan_tich, ban_va = _MULTI_LANG_RULES[ma_loi]
        if ma_loi == "ML_CC_HIGH" and duong_dan_tep:
            ban_va = _lay_ban_va_cc_theo_tep(duong_dan_tep, ban_va)
        return _ket_qua_du_phong(
            mau_phan_tich.format(code=ma_loi, msg=thong_bao_goc),
            ban_va,
        )

    if ma_loi.startswith("ML_SEC_"):
        huong_dan = remediation_goc or "Xác thực đầu vào chặt chẽ và tránh gọi API thực thi không an toàn."
        return _ket_qua_du_phong(
            f"Cảnh báo bảo mật đa ngôn ngữ ({ma_loi}): {thong_bao_goc}",
            f"// Khuyến nghị: {huong_dan}",
        )

    if ma_loi.startswith("ML_CC_"):
        return _ket_qua_du_phong(
            f"Cảnh báo độ phức tạp Cyclomatic Complexity đa ngôn ngữ ({ma_loi}): {thong_bao_goc}",
            "// Khuyến nghị: Chia nhỏ hàm phức tạp thành các hàm đơn nhiệm và áp dụng early return",
        )

    if ma_loi.startswith("ML_STYLE_"):
        huong_dan = remediation_goc or "Chuẩn hóa định dạng mã nguồn theo quy chuẩn của ngôn ngữ tương ứng."
        return _ket_qua_du_phong(
            f"Cảnh báo quy chuẩn mã nguồn đa ngôn ngữ ({ma_loi}): {thong_bao_goc}",
            f"// Khuyến nghị: {huong_dan}",
        )

    huong_dan = remediation_goc or "Rà soát và chuẩn hóa đoạn mã theo khuyến nghị của ngôn ngữ sử dụng."
    return _ket_qua_du_phong(
        f"Cảnh báo từ bộ quét đa ngôn ngữ ({ma_loi or 'MULTI_LANG'}): {thong_bao_goc}",
        f"// Khuyến nghị: {huong_dan}",
    )


def goi_y_sua_loi_du_phong(issue: dict[str, Any]) -> dict[str, str]:
    """Tạo phân tích và gợi ý bản vá heuristic nội bộ phân tuyến chính xác theo công cụ và mã lỗi."""
    cong_cu = str(issue.get("tool") or "").strip().lower()
    ma_loi = str(issue.get("rule_code") or issue.get("test_id") or "").strip().upper()
    thong_bao_goc = str(issue.get("message") or "").strip()
    remediation_goc = str(issue.get("remediation") or "").strip()
    duong_dan_tep = str(issue.get("file_path") or issue.get("file") or "").strip()

    bo_dinh_tuyen = {
        "radon": lambda: _goi_y_radon(ma_loi, thong_bao_goc),
        "pip-audit": lambda: _goi_y_pip_audit(ma_loi, thong_bao_goc, issue),
        "pip_audit": lambda: _goi_y_pip_audit(ma_loi, thong_bao_goc, issue),
        "npm-audit": lambda: _goi_y_npm_audit(ma_loi, thong_bao_goc, remediation_goc, issue),
        "npm_audit": lambda: _goi_y_npm_audit(ma_loi, thong_bao_goc, remediation_goc, issue),
        "multi_lang": lambda: _goi_y_multi_lang(ma_loi, thong_bao_goc, remediation_goc, duong_dan_tep),
        "multi-lang": lambda: _goi_y_multi_lang(ma_loi, thong_bao_goc, remediation_goc, duong_dan_tep),
        "project_health": lambda: _goi_y_project_health(duong_dan_tep, thong_bao_goc),
        "pylint": lambda: _goi_y_lint(cong_cu, ma_loi, thong_bao_goc),
        "flake8": lambda: _goi_y_lint(cong_cu, ma_loi, thong_bao_goc),
        "bandit": lambda: _goi_y_bandit(ma_loi, thong_bao_goc),
        "malware_ast": lambda: _goi_y_malware_ast(ma_loi, thong_bao_goc, remediation_goc),
    }
    trinh_xu_ly = bo_dinh_tuyen.get(cong_cu)
    if trinh_xu_ly is not None:
        return trinh_xu_ly()

    if ma_loi.startswith("ML_"):
        return _goi_y_multi_lang(ma_loi, thong_bao_goc, remediation_goc, duong_dan_tep)

    return _goi_y_tu_khoa_tong_quat(cong_cu, ma_loi, thong_bao_goc, remediation_goc)


__all__ = ["goi_y_sua_loi_du_phong"]
