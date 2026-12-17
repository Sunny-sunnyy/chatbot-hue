"""Link chia sẻ lịch trình nén không trạng thái (`#s=...`) và tạo mã QR PNG (`0 USD` — Nhịp 3 F2)."""
from __future__ import annotations

import base64
import io
import json
import os
import zlib
from urllib.parse import urlsplit

import segno

PUBLIC_BASE_URL_ENV = "HUE_PUBLIC_BASE_URL"
MAX_DECOMPRESSED_BYTES = 65_536
_DEFAULT_BASE_URL = "https://hue-rag.local/"


def public_base_url(fallback: str | None = None) -> str:
    """Ưu tiên `HUE_PUBLIC_BASE_URL` hợp lệ (`http`/`https`) nếu được đặt (tránh tin `Host` header khi dựng URL QR)."""
    configured = os.getenv(PUBLIC_BASE_URL_ENV, "").strip()
    if configured:
        parsed = urlsplit(configured)
        if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
            return configured
    return (fallback or "").strip() or _DEFAULT_BASE_URL


def compact_itinerary_payload(lich: dict) -> dict:
    """Rút gọn lịch trình thành cấu trúc tối giản để nén `< 350` ký tự URL."""
    ts = lich.get("tham_so") or {}
    ngay_list = []
    for ng in lich.get("ngay") or ():
        mucs = []
        for m in ng.get("muc") or ():
            if m.get("loai") in ("tham_quan", "hoat_dong_toi") and m.get("ten"):
                mucs.append([m.get("buoi") or "", m.get("gio") or "", m["ten"]])
        ngay_list.append({"n": ng.get("ngay"), "m": mucs})
    out: dict = {"v": 1, "n": len(ngay_list), "g": ngay_list}
    if ts.get("kieu_di"):
        out["kd"] = ts["kieu_di"]
    if ts.get("ngay_di"):
        out["nd"] = ts["ngay_di"]
    return out


def encode_share_token(lich: dict) -> str:
    """Nén lịch trình bằng zlib (khớp `CompressionStream('deflate')` của trình duyệt) ⇒ base64url không padding."""
    raw = json.dumps(compact_itinerary_payload(lich), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compressed = zlib.compress(raw, level=9)
    return base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")


def decode_share_token(token: str) -> dict | None:
    """Giải mã token `#s=...` an toàn; lỗi định dạng trả `None`."""
    if not isinstance(token, str) or not token.strip() or len(token) > 4096:
        return None
    s = token.strip()
    pad = "=" * (-len(s) % 4)
    try:
        decompressor = zlib.decompressobj()
        raw = decompressor.decompress(base64.urlsafe_b64decode(s + pad), MAX_DECOMPRESSED_BYTES + 1)
        if (
            len(raw) > MAX_DECOMPRESSED_BYTES
            or decompressor.unconsumed_tail
            or decompressor.unused_data
            or not decompressor.eof
        ):
            return None
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, zlib.error, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or data.get("v") != 1 or not isinstance(data.get("g"), list):
        return None
    return data


def share_url_for_itinerary(lich: dict, base_url: str | None = None) -> str:
    """Tạo URL đầy đủ kèm `#s=<token>` để nhúng vào mã QR trên bìa `.pptx` / `.docx`."""
    root = (base_url or _DEFAULT_BASE_URL).strip()
    if not root.endswith("/"):
        root += "/"
    return f"{root}#s={encode_share_token(lich)}"


def make_qr_png(url: str, *, scale: int = 4, border: int = 2) -> io.BytesIO:
    """Sinh ảnh PNG mã QR trong RAM bằng `segno` (`0` tệp tạm, `< 10ms`)."""
    qr = segno.make(url, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, border=border, dark="#18181B", light="#FFFFFF")
    buf.seek(0)
    return buf
