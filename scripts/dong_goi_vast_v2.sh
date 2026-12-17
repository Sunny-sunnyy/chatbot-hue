#!/usr/bin/env bash
# Đóng gói bộ huấn luyện Vision/Reranker v2 (goi_may_thue_v2.tar) cho Vast.ai.
#
# Chỉ đóng đúng danh sách trắng (whitelist):
#   - anh/ (11.097 ảnh khớp chia.json)
#   - chia.json (khớp cứng sha1[:12] = 28909f738e06), lop.json, TIEU_CHI.md (nếu có)
#   - than/dinov3-vits16/, than/dinov3-vitb16/
#   - huan_luyen_v2.py, export_onnx_calibrate.py, distill_reranker_v2.py, chay_v2.sh
#   - exclude_kiem_clean.json (76 ảnh H40 ∪ I36)
#   - (tùy chọn --with-reranker-data): chunks_9540.jsonl (hoặc 269 bài knowledge-base-hue/ bỏ symlink vòng)
#     + qrels_R60.json + golden_full_corpus.jsonl (~4.5–8.2 MB)
#
# Tuyệt đối loại trừ & kiểm fail-closed:
#   .env*, *sealed*, blind_key_map*, dinov2-base, dinov2-small, siglip2-base-patch16-224,
#   *.pt, *.pth, *.ckpt, *.onnx, *.log, *.pem, *.key, *.csv, __pycache__, *.pyc, ra/, ra_v2/
#   (không phân biệt hoa/thường), mọi symlink ở tệp/thư mục gốc/con, hash chia.json,
#   thiếu --old-npz (trừ khi truyền --allow-missing-old-npz), và đối chiếu 78 ảnh đo cũ
#   (do/ trong vec/cu_dinov3s.npz) theo cả tên tệp lẫn SHA-256.
#
# Chạy từ cây chính hoặc bất kỳ worktree nào:
#   bash scripts/dong_goi_vast_v2.sh --dry-run
#   bash scripts/dong_goi_vast_v2.sh --dry-run --with-reranker-data
#   bash scripts/dong_goi_vast_v2.sh --out data/anh_huan_luyen_2026-11-24/goi_may_thue_v2.tar

set -euo pipefail

# Tìm gốc repo chính (kể cả khi chạy trong git worktree, vì data/ chỉ nằm ở cây chính).
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
if GIT_COMMON="$(git -C "$SCRIPT_DIR" rev-parse --git-common-dir 2>/dev/null)"; then
  if [[ "$GIT_COMMON" = /* ]]; then
    REPO_ROOT="$(cd "$GIT_COMMON/.." && pwd)"
  else
    REPO_ROOT="$(cd "$SCRIPT_DIR/$GIT_COMMON/.." && pwd)"
  fi
else
  REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
fi

DRY_RUN=0
LIST_ALL=0
ALLOW_MISSING_OLD_NPZ=0
WITH_RERANKER_DATA=0
GOI_DIR=""
OUT_TAR=""
OLD_NPZ=""
CHUNKS_JSONL=""
KB_ROOT=""
R60_PATH=""
GOLDEN_PATH=""

usage() {
  cat <<EOF
Cách dùng: bash $0 [tùy chọn]
  --dry-run                Chỉ kiểm toán, in danh sách + dung lượng, KHÔNG tạo tệp .tar.
  --list-all               In toàn bộ từng tệp (kể cả 11.097 ảnh trong anh/) khi --dry-run.
  --allow-missing-old-npz  Cho phép bỏ qua bước đối chiếu cu_dinov3s.npz khi tệp không tồn tại.
  --with-reranker-data     Gom thêm dữ liệu HueRerank-Mini (~4.5–8.2 MB: chunks_9540.jsonl hoặc
                           knowledge-base-hue/ bỏ symlink vòng + qrels_R60.json + golden_full_corpus.jsonl).
  --repo-root DIR          Gốc repo chứa data/ (mặc định tự dò: $REPO_ROOT).
  --goi-dir DIR            Thư mục goi_may_thue.
  --out FILE               Tệp .tar đầu ra (mặc định: <goi-dir>/../goi_may_thue_v2.tar).
  --old-npz FILE           Tệp cu_dinov3s.npz chứa đường dẫn ảnh đo cũ để chặn rò.
  --chunks-jsonl FILE      Tệp chunks_9540.jsonl (khi bật --with-reranker-data).
  --kb-root DIR            Thư mục knowledge-base-hue (fallback nếu thiếu chunks_9540.jsonl).
  --r60 FILE               Tệp qrels_R60.json (khi bật --with-reranker-data).
  --golden FILE            Tệp golden_full_corpus.jsonl (khi bật --with-reranker-data).
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1; shift ;;
    --list-all) LIST_ALL=1; shift ;;
    --allow-missing-old-npz) ALLOW_MISSING_OLD_NPZ=1; shift ;;
    --with-reranker-data) WITH_RERANKER_DATA=1; shift ;;
    --repo-root) REPO_ROOT="$2"; shift 2 ;;
    --goi-dir) GOI_DIR="$2"; shift 2 ;;
    --out) OUT_TAR="$2"; shift 2 ;;
    --old-npz) OLD_NPZ="$2"; shift 2 ;;
    --chunks-jsonl) CHUNKS_JSONL="$2"; shift 2 ;;
    --kb-root) KB_ROOT="$2"; shift 2 ;;
    --r60) R60_PATH="$2"; shift 2 ;;
    --golden) GOLDEN_PATH="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Tham số không hợp lệ: $1" >&2; usage >&2; exit 2 ;;
  esac
done

GOI_DIR="${GOI_DIR:-$REPO_ROOT/data/anh_huan_luyen_2026-11-24/goi_may_thue}"
[ -d "$GOI_DIR" ] || { echo "LỖI: Không tìm thấy thư mục goi_may_thue: $GOI_DIR" >&2; exit 1; }
if [ -L "$GOI_DIR" ]; then
  echo "LỖI: Thư mục goi_may_thue không được là symlink: $GOI_DIR" >&2
  exit 1
fi
GOI_DIR="$(cd "$GOI_DIR" && pwd -P)"

OUT_TAR="${OUT_TAR:-$(dirname "$GOI_DIR")/goi_may_thue_v2.tar}"
OLD_NPZ="${OLD_NPZ:-$(dirname "$GOI_DIR")/vec/cu_dinov3s.npz}"
CHUNKS_JSONL="${CHUNKS_JSONL:-$REPO_ROOT/data/viet_bao_cao_datn/thuc_nghiem_v3/results/chunks_9540.jsonl}"
KB_ROOT="${KB_ROOT:-$REPO_ROOT/knowledge-base-hue}"
R60_PATH="${R60_PATH:-$REPO_ROOT/data/thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/qrels_R60.json}"
GOLDEN_PATH="${GOLDEN_PATH:-$REPO_ROOT/knowledge-base-hue/evaluation/golden_full_corpus.jsonl}"

if [ -x "$REPO_ROOT/.venv/bin/python" ]; then
  PY="$REPO_ROOT/.venv/bin/python"
else
  PY="$(command -v python3)"
fi

MANIFEST_FILE="$(mktemp)"
RERANK_PAIRS="$(mktemp)"
RERANK_MANIFEST=""
RERANK_STAGE=""
TMP_TAR=""
cleanup() {
  rm -f "$MANIFEST_FILE" "$RERANK_PAIRS"
  if [ -n "${RERANK_MANIFEST:-}" ]; then rm -f "$RERANK_MANIFEST"; fi
  if [ -n "${TMP_TAR:-}" ]; then rm -f "$TMP_TAR"; fi
  if [ -n "${RERANK_STAGE:-}" ]; then rm -rf "$RERANK_STAGE"; fi
}
trap cleanup EXIT

"$PY" - "$GOI_DIR" "$OLD_NPZ" "$MANIFEST_FILE" "$RERANK_PAIRS" \
  "$LIST_ALL" "$ALLOW_MISSING_OLD_NPZ" "$WITH_RERANKER_DATA" \
  "$CHUNKS_JSONL" "$KB_ROOT" "$R60_PATH" "$GOLDEN_PATH" <<'PY'
import fnmatch
import hashlib
import json
import os
import sys
from pathlib import Path

goi = Path(sys.argv[1]).resolve()
old_npz = Path(sys.argv[2])
manifest_out = Path(sys.argv[3])
rerank_pairs_out = Path(sys.argv[4])
list_all = sys.argv[5] == "1"
allow_missing_old_npz = sys.argv[6] == "1"
with_reranker = sys.argv[7] == "1"
chunks_jsonl = Path(sys.argv[8])
kb_root = Path(sys.argv[9])
r60_path = Path(sys.argv[10])
golden_path = Path(sys.argv[11])

EXPECTED_CHIA_SHA1_12 = "28909f738e06"
ALLOWED_EXT = {".py", ".sh", ".json", ".jsonl", ".md", ".txt", ".jpg", ".jpeg", ".png", ".safetensors", ".model"}
FORBIDDEN_DIR_NAMES = {"__pycache__", "dinov2-base", "dinov2-small", "siglip2-base-patch16-224", "ra", "ra_v2", ".git"}
FORBIDDEN_PATTERNS = (
    ".env",
    ".env.*",
    "*.env",
    "*sealed*",
    "blind_key_map*",
    "*.pt",
    "*.pth",
    "*.ckpt",
    "*.onnx",
    "*.log",
    "*.pyc",
    "*.pem",
    "*.key",
    "*.csv",
    "*debug_trace*",
)
FORBIDDEN_TOKENS = ("sealed", "blind_key_map", ".env")

REQUIRED_FILES = [
    "chia.json",
    "lop.json",
    "huan_luyen_v2.py",
    "export_onnx_calibrate.py",
    "distill_reranker_v2.py",
    "chay_v2.sh",
    "exclude_kiem_clean.json",
]
OPTIONAL_FILES = ["TIEU_CHI.md"]
REQUIRED_DIRS = [
    "anh",
    "than/dinov3-vits16",
    "than/dinov3-vitb16",
]

KB_PREFIXES = (
    "foods",
    "heritages",
    "festivals",
    "performing_arts",
    "travel/places",
    "travel/services",
    "travel/tickets",
)
KB_EXCLUDE_PARTS = {"evaluation", "_source-dumps", "meta"}
KB_EXCLUDE_FILES = {
    "travel/services/services-research-and-entities-inventory.md",
    "travel/tickets/tickets-research-and-entities-inventory.md",
    "performing_arts/performing-arts-entities-inventory.md",
}

errors: list[str] = []


def has_symlink_component(root: Path, rel_str: str) -> bool:
    cur = root
    for part in Path(rel_str).parts:
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def check_safe_rel(rel: Path, full_path: Path, base_root: Path | None = None) -> None:
    parts_low = [p.lower() for p in rel.parts]
    # Kiểm thư mục cấm không phân biệt hoa/thường (F4).
    for p in parts_low[:-1]:
        if p in FORBIDDEN_DIR_NAMES:
            errors.append(f"Thư mục cấm lọt vào gói: {rel.as_posix()}")
    name_low = rel.name.lower()
    posix_low = rel.as_posix().lower()
    for pat in FORBIDDEN_PATTERNS:
        if fnmatch.fnmatch(name_low, pat) or fnmatch.fnmatch(posix_low, pat):
            errors.append(f"Tệp khớp mẫu cấm '{pat}': {rel.as_posix()}")
    if rel.suffix.lower() not in ALLOWED_EXT:
        errors.append(f"Đuôi tệp không thuộc danh sách cho phép: {rel.as_posix()}")
    if any(tok in p for p in parts_low for tok in FORBIDDEN_TOKENS):
        errors.append(f"Đường dẫn chứa từ khóa cấm: {rel.as_posix()}")

    if full_path.is_symlink():
        errors.append(f"Phát hiện symlink trong gói: {rel.as_posix()}")
        return
    resolved = full_path.resolve()
    res_low = str(resolved).lower()
    for tok in FORBIDDEN_TOKENS:
        if tok in res_low:
            errors.append(f"Đường dẫn đích chứa từ khóa cấm '{tok}': {rel.as_posix()} -> {resolved}")
    if base_root is not None and not resolved.is_relative_to(base_root):
        errors.append(f"Tệp thoát ra ngoài thư mục gốc: {rel.as_posix()} -> {resolved}")


selected: list[Path] = []
for rf in REQUIRED_FILES:
    p = goi / rf
    if has_symlink_component(goi, rf):
        errors.append(f"Tệp bắt buộc là symlink: {rf}")
    elif not p.is_file():
        errors.append(f"Thiếu tệp bắt buộc: {rf}")
    else:
        selected.append(p)

for of in OPTIONAL_FILES:
    p = goi / of
    if p.is_symlink() or has_symlink_component(goi, of):
        errors.append(f"Tệp tùy chọn là symlink: {of}")
    elif p.is_file():
        selected.append(p)

for rd in REQUIRED_DIRS:
    d = goi / rd
    if has_symlink_component(goi, rd):
        errors.append(f"Thư mục bắt buộc (hoặc cha) là symlink: {rd}")
        continue
    if not d.is_dir():
        errors.append(f"Thiếu thư mục bắt buộc: {rd}")
        continue
    for dirpath, dirnames, filenames in os.walk(d, followlinks=False):
        dp = Path(dirpath)
        kept_dirs: list[str] = []
        for dn in sorted(dirnames):
            sub = dp / dn
            rel_sub = sub.relative_to(goi)
            if sub.is_symlink():
                errors.append(f"Phát hiện thư mục symlink trong gói: {rel_sub.as_posix()}")
                continue
            if dn.lower() in FORBIDDEN_DIR_NAMES:
                errors.append(f"Thư mục cấm lọt vào gói: {rel_sub.as_posix()}")
                continue
            kept_dirs.append(dn)
        dirnames[:] = kept_dirs
        for fn in sorted(filenames):
            fp = dp / fn
            if fp.is_symlink():
                errors.append(f"Phát hiện symlink trong gói: {fp.relative_to(goi).as_posix()}")
                continue
            if fp.is_file():
                selected.append(fp)

for p in selected:
    check_safe_rel(p.relative_to(goi), p, base_root=goi)

# Kiểm đối khớp chia.json (hash cứng) <-> anh/ và exclude_kiem_clean.json
chia_path = goi / "chia.json"
chia_sha1_12 = ""
if chia_path.is_file() and not chia_path.is_symlink():
    chia_bytes = chia_path.read_bytes()
    chia_sha1_12 = hashlib.sha1(chia_bytes).hexdigest()[:12]
    if chia_sha1_12 != EXPECTED_CHIA_SHA1_12:
        errors.append(f"Lệch hash chia.json: thấy {chia_sha1_12}, kỳ vọng {EXPECTED_CHIA_SHA1_12}")
    chia = json.loads(chia_bytes.decode("utf-8"))
    chia_files = {m["file"] for m in chia}
    anh_files = {p.relative_to(goi).as_posix() for p in selected if p.relative_to(goi).parts[0] == "anh"}
    missing = sorted(chia_files - anh_files)
    extra = sorted(anh_files - chia_files)
    if missing:
        errors.append(f"Thiếu {len(missing)} ảnh có trong chia.json (vd: {missing[:3]})")
    if extra:
        errors.append(f"Có {len(extra)} ảnh thừa ngoài chia.json (vd: {extra[:3]})")

excl_path = goi / "exclude_kiem_clean.json"
excl_count = 0
if excl_path.is_file() and not excl_path.is_symlink():
    excl = json.loads(excl_path.read_text(encoding="utf-8"))
    excl_count = len(excl.get("items", []))
    if excl_count != 76 or excl.get("counts", {}).get("kiem_clean") != 1265:
        errors.append(f"exclude_kiem_clean.json không đúng mốc 76 / 1265 (thấy {excl_count})")

# Xác minh ảnh đo cũ (78 ảnh do/ trong cu_dinov3s.npz) — fail-closed nếu thiếu trừ khi truyền --allow-missing-old-npz.
old_check_msg = ""
if not old_npz.is_file() or old_npz.is_symlink():
    if allow_missing_old_npz:
        old_check_msg = f"BỎ QUA theo --allow-missing-old-npz (thiếu {old_npz})"
    else:
        errors.append(f"Thiếu tệp đối chiếu ảnh đo cũ: {old_npz} (truyền --allow-missing-old-npz để bỏ qua)")
else:
    try:
        import numpy as np

        z = np.load(old_npz, allow_pickle=False)
        do_paths = [Path(str(k)[3:]) for k in z["khoa"] if str(k).startswith("do/")]
        old_names = {p.name for p in do_paths}
        old_shas: dict[str, str] = {}
        for dp in do_paths:
            if dp.is_file():
                with dp.open("rb") as f:
                    old_shas[hashlib.file_digest(f, "sha256").hexdigest()] = dp.name
        if len(old_shas) != len(do_paths) and not allow_missing_old_npz:
            errors.append(f"Thiếu ảnh đo cũ trên đĩa: chỉ có {len(old_shas)}/{len(do_paths)} tệp tồn tại")
        name_hits: list[str] = []
        sha_hits: list[str] = []
        for p in selected:
            rel = p.relative_to(goi)
            if rel.parts[0] != "anh":
                continue
            if rel.name in old_names:
                name_hits.append(rel.as_posix())
            with p.open("rb") as f:
                h = hashlib.file_digest(f, "sha256").hexdigest()
            if h in old_shas:
                sha_hits.append(f"{rel.as_posix()} == {old_shas[h]}")
        if name_hits or sha_hits:
            errors.append(f"Rò ảnh đo cũ vào anh/: name_hits={name_hits[:5]}, sha_hits={sha_hits[:5]}")
        old_check_msg = f"SẠCH (0 trùng tên, 0 trùng SHA-256 trên {len(do_paths)} ảnh đo cũ / {len(old_shas)} tồn tại đĩa)"
    except Exception as exc:
        errors.append(f"Không kiểm tra được ảnh đo cũ từ {old_npz}: {exc}")

# Gói phụ tùy chọn cho HueRerank-Mini (--with-reranker-data)
rerank_entries: list[tuple[Path, str]] = []  # (src_abs, arc_rel_inside_goi)
rerank_mode = "tắt"
if with_reranker:
    for label, src, arc_name in (
        ("qrels_R60.json", r60_path, "qrels_R60.json"),
        ("golden_full_corpus.jsonl", golden_path, "golden_full_corpus.jsonl"),
    ):
        if src.is_symlink():
            errors.append(f"Tệp reranker '{label}' là symlink: {src}")
        elif not src.is_file():
            errors.append(f"Thiếu tệp reranker '{label}': {src}")
        else:
            check_safe_rel(Path(arc_name), src)
            rerank_entries.append((src.resolve(), arc_name))

    if chunks_jsonl.is_symlink():
        errors.append(f"Tệp --chunks-jsonl là symlink: {chunks_jsonl}")
    elif chunks_jsonl.is_file():
        check_safe_rel(Path("chunks_9540.jsonl"), chunks_jsonl)
        rerank_entries.append((chunks_jsonl.resolve(), "chunks_9540.jsonl"))
        rerank_mode = "chunks_9540.jsonl + R60 + Golden"
    elif kb_root.is_symlink():
        errors.append(f"Thư mục --kb-root là symlink: {kb_root}")
    elif kb_root.is_dir():
        kb_res = kb_root.resolve()
        n_kb = 0
        for prefix in KB_PREFIXES:
            base = kb_res / prefix
            if not base.is_dir() or has_symlink_component(kb_res, prefix):
                continue
            for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
                dp = Path(dirpath)
                dirnames[:] = sorted(
                    d for d in dirnames if d not in KB_EXCLUDE_PARTS and not (dp / d).is_symlink()
                )
                for fn in sorted(filenames):
                    if not fn.endswith(".md"):
                        continue
                    fp = dp / fn
                    if fp.is_symlink():
                        continue
                    rel = fp.relative_to(kb_res).as_posix()
                    if rel in KB_EXCLUDE_FILES:
                        continue
                    arc = f"knowledge-base-hue/{rel}"
                    check_safe_rel(Path(arc), fp, base_root=kb_res)
                    rerank_entries.append((fp.resolve(), arc))
                    n_kb += 1
        if n_kb == 0:
            errors.append(f"Không tìm thấy bài markdown nào trong --kb-root: {kb_root}")
        rerank_mode = f"knowledge-base-hue/ ({n_kb} bài) + R60 + Golden"
    else:
        errors.append(f"Thiếu cả --chunks-jsonl ({chunks_jsonl}) và --kb-root ({kb_root})")

if errors:
    print("KIỂM TOÁN GÓI THẤT BẠI:", file=sys.stderr)
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    sys.exit(1)


def fmt_bytes(n: float) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{int(n)} B" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024.0
    return f"{n:.2f} GiB"


groups: dict[str, list[tuple[str, int]]] = {}
total_bytes = 0
tar_est = 10240
parent_name = goi.name
manifest_lines: list[str] = []

for p in sorted(selected, key=lambda x: x.relative_to(goi).as_posix()):
    rel = p.relative_to(goi).as_posix()
    sz = p.stat().st_size
    total_bytes += sz
    tar_est += ((sz + 511) // 512 + 1) * 512
    if rel.startswith("anh/"):
        grp = "anh/"
    elif rel.startswith("than/"):
        grp = "/".join(rel.split("/")[:2]) + "/"
    else:
        grp = "scripts_va_metadata/"
    groups.setdefault(grp, []).append((rel, sz))
    manifest_lines.append(f"{parent_name}/{rel}")

rerank_lines: list[str] = []
for src_abs, arc_rel in sorted(rerank_entries, key=lambda x: x[1]):
    sz = src_abs.stat().st_size
    total_bytes += sz
    tar_est += ((sz + 511) // 512 + 1) * 512
    groups.setdefault("reranker_data/", []).append((arc_rel, sz))
    rerank_lines.append(f"{src_abs}\t{parent_name}/{arc_rel}")

manifest_out.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
rerank_pairs_out.write_text("\n".join(rerank_lines) + ("\n" if rerank_lines else ""), encoding="utf-8")

total_files = len(selected) + len(rerank_entries)
print(f"=== KIỂM TOÁN GÓI VAST.AI v2: {goi} ===")
print(f"chia.json sha1[:12] : {chia_sha1_12} (khớp cứng {EXPECTED_CHIA_SHA1_12})")
print(f"exclude_kiem_clean  : {excl_count} ảnh (kiem_clean = 1.265)")
print(f"Kiểm ảnh đo cũ      : {old_check_msg}")
print(f"Dữ liệu reranker    : {rerank_mode}")
print("Loại trừ xác nhận   : .env*, *sealed*, blind_key_map*, dinov2-base, siglip2-base-patch16-224, *.pt, *.log, __pycache__, symlink")
print(f"\n{'Nhóm':28} | {'Số tệp':>8} | {'Dung lượng':>12}")
print("-" * 55)
order = ["anh/", "than/dinov3-vits16/", "than/dinov3-vitb16/", "scripts_va_metadata/"]
if with_reranker:
    order.append("reranker_data/")
for grp in order:
    items = groups.get(grp, [])
    print(f"{grp:28} | {len(items):8,d} | {fmt_bytes(sum(s for _, s in items)):>12}")
print("-" * 55)
print(f"{'TỔNG DỮ LIỆU GỐC':28} | {total_files:8,d} | {fmt_bytes(total_bytes):>12} ({total_bytes:,d} B)")
print(f"{'ƯỚC LƯỢNG .TAR (không nén)':28} | {'':>8} | {fmt_bytes(tar_est):>12} ({tar_est / 1e9:.2f} GB)")

print("\nChi tiết tệp không thuộc anh/:")
for grp in ("scripts_va_metadata/", "than/dinov3-vits16/", "than/dinov3-vitb16/", "reranker_data/"):
    items = groups.get(grp, [])
    if grp == "reranker_data/" and len(items) > 10 and not list_all:
        for rel, sz in items[:5] + items[-3:]:
            print(f"  {rel:48} {fmt_bytes(sz):>12}")
        print(f"  ... ({len(items)} tệp reranker_data/; truyền --list-all để in hết)")
        continue
    for rel, sz in items:
        print(f"  {rel:48} {fmt_bytes(sz):>12}")

if list_all:
    print("\nDanh sách đầy đủ anh/:")
    for rel, sz in groups.get("anh/", []):
        print(f"  {rel} ({sz} B)")
else:
    anh_items = groups.get("anh/", [])
    if anh_items:
        print(f"\nMẫu anh/ ({len(anh_items):,d} tệp; truyền --list-all để in hết):")
        for rel, sz in anh_items[:3] + anh_items[-3:]:
            print(f"  {rel:48} {fmt_bytes(sz):>12}")
PY

if [ "$DRY_RUN" -eq 1 ]; then
  echo ""
  echo "[--dry-run] SẠCH — KHÔNG tạo tệp tar ($OUT_TAR)."
  exit 0
fi

PARENT_DIR="$(dirname "$GOI_DIR")"
TMP_TAR="${OUT_TAR}.tmp.$$"

TAR_ARGS=(
  -cf "$TMP_TAR"
  --exclude='*.env' --exclude='.env*' --exclude='*sealed*' --exclude='blind_key_map*'
  --exclude='dinov2-base' --exclude='siglip2-base-patch16-224'
  --exclude='*.pt' --exclude='*.log' --exclude='__pycache__'
  -C "$PARENT_DIR" --files-from="$MANIFEST_FILE"
)

if [ "$WITH_RERANKER_DATA" -eq 1 ] && [ -s "$RERANK_PAIRS" ]; then
  RERANK_STAGE="$(mktemp -d)"
  RERANK_MANIFEST="$(mktemp)"
  while IFS=$'\t' read -r src_abs arc_path; do
    mkdir -p "$RERANK_STAGE/$(dirname "$arc_path")"
    cp -p "$src_abs" "$RERANK_STAGE/$arc_path"
    printf "%s\n" "$arc_path" >> "$RERANK_MANIFEST"
  done < "$RERANK_PAIRS"
  TAR_ARGS+=(-C "$RERANK_STAGE" --files-from="$RERANK_MANIFEST")
fi

tar "${TAR_ARGS[@]}"
mv -f "$TMP_TAR" "$OUT_TAR"
echo "ĐÃ TẠO GÓI: $OUT_TAR ($(du -sh "$OUT_TAR" | awk '{print $1}'))"
