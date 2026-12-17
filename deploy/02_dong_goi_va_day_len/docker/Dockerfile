# Ảnh app trợ lý Huế (FastAPI + giao diện dựng sẵn + kho + bảng dữ liệu) cho MỘT máy Linux. Qdrant và Caddy là ảnh riêng (compose.yml).
# KHÔNG build thẳng từ thư mục repo: ngữ cảnh build là thư mục do `dung_ngu_canh.py` dựng (đúng file cần, từ đúng một commit) — chạy `dung_anh.sh`.
# ⚠ Ảnh mang 11 file bảng riêng tư lấy từ `data/` (kê ở /app/DANH_SACH.txt) ⇒ KHÔNG đẩy lên kho ảnh công khai; chuyển bằng ECR Private hoặc kho
#   ảnh riêng. Ảnh KHÔNG mang khoá nào: quyền gọi model và khoá tra web gắn vào lúc chạy (compose).

# --- 1. Giao diện: bản dựng tĩnh ---
FROM node:24-slim AS web
WORKDIR /w
COPY frontend/package.json frontend/package-lock.json frontend/.npmrc ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- 2. Cài đặt môi trường Python (.venv production ONNX, không mang torch/ml và không để lại nhị phân uv 56,8 MB trong ảnh cuối) ---
FROM python:3.13-slim AS pydeps
# cùng bản uv tạo ra uv.lock trên máy chủ dự án (`uv --version` 0.12.5, kiểm 23/11/2026)
COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy
# Phụ thuộc production theo uv.lock (đã tách torch/sentence-transformers/onnx sang nhóm `ml`). `--no-cache`: tránh giữ cache uv trong ảnh.
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-group ml --no-group evaluation --no-hashes --no-emit-project -o /tmp/req.txt \
 && ! grep -qE '^(torch|transformers|sentence-transformers|nvidia-|cuda-|triton|sympy)([=<>!~ ;]|$)' /tmp/req.txt \
 && uv venv /app/.venv && uv pip install --no-cache --python /app/.venv -r /tmp/req.txt \
 && rm -f /tmp/req.txt

# --- 3. Ảnh chạy thực tế (không mang uv, không nhân đôi layer chown trên model 497 MB) ---
FROM python:3.13-slim
WORKDIR /app
ENV HF_HOME=/app/hf TIKTOKEN_CACHE_DIR=/app/tiktoken PYTHONUNBUFFERED=1 PATH=/app/.venv/bin:$PATH

RUN groupadd -r -g 10001 hue && useradd -r -u 10001 -g hue -d /app -s /sbin/nologin hue

COPY --from=pydeps /app/.venv /app/.venv

# Bảng mã đếm token tải LÚC BUILD ⇒ lúc chạy không cần mạng tới internet.
# Model ONNX e5-small (~448 MiB FP32) KHÔNG nướng vào ảnh ECR (giữ ảnh < 1,0 GB); gắn chỉ-đọc lúc chạy vào /app/models/e5-small (compose.yml).
RUN mkdir -p /app/hf /app/tiktoken /app/models \
 && python -c "import tiktoken; tiktoken.get_encoding('o200k_base')" \
 && chmod -R a+rX /app/hf /app/tiktoken /app/models
ENV HF_HUB_OFFLINE=1

# Code + kho + bảng dữ liệu. Ngữ cảnh chỉ có đúng file cần (dung_ngu_canh.py) ⇒ chép cả thư mục, không kê từng file ở đây.
COPY backend/ /app/backend/
COPY knowledge-base-hue/ /app/knowledge-base-hue/
COPY data/ /app/data/
COPY DANH_SACH.txt lam_moi_khoa.py /app/
COPY --from=web /w/dist /app/frontend/dist
# Lúc khởi động code kiểm file ảnh của lịch có thật dưới `frontend/public/` (`llm/itinerary_v2/catalog.py`: `FRONTEND_PUBLIC`, `api/routes/export.py`: `IMAGE_ASSETS_DIR`); Vite đã
# chép `public/` vào `dist/` ⇒ trỏ public về dist. Thiếu dòng này: uvicorn thoát mã 3, không in lỗi (thử thật 15/11).
RUN ln -s dist /app/frontend/public

# Bó quyền hộp ứng dụng: không chạy bằng root; chỉ các thư mục ghi (logs, debug_trace, state) thuộc quyền user `hue` (10001).
RUN mkdir -p /app/backend/logs /app/data/debug_trace /app/state \
 && chmod -R a+rX /app/backend /app/knowledge-base-hue /app/data /app/frontend /app/DANH_SACH.txt /app/lam_moi_khoa.py \
 && chmod 700 /app/state \
 && chown -R hue:hue /app/backend/logs /app/data/debug_trace /app/state

USER hue
WORKDIR /app/backend
EXPOSE 8000
# MỘT tiến trình: kho cuộc trò chuyện (kèm ghi xuyên thấu SQLite WAL khi bật HUE_STATE_DB_PATH) và sổ đếm lượt chạy 1 worker ⇒ không `--workers` > 1.
# `--forwarded-allow-ips '172.16.0.0/12,127.0.0.1'`: chỉ tin proxy nội bộ Docker/loopback (Caddy) để tránh giả mạo `X-Forwarded-For` nếu cổng 8000 bị lộ.
# `--no-access-log`: nhật ký truy cập của uvicorn in địa chỉ IP người gọi ra log Docker; số đo từng lượt đã có ở log của app, không có IP.
# compose.yml chạy cùng lệnh này sau khi chờ Qdrant — sửa ở đây thì sửa cả ở đó.
CMD ["uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "172.16.0.0/12,127.0.0.1", "--no-access-log", "--limit-concurrency", "64", "--timeout-graceful-shutdown", "30", "--timeout-keep-alive", "75"]
