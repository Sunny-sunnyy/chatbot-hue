#!/usr/bin/env bash
# Dựng ảnh app bằng MỘT lệnh:  deploy/02_dong_goi_va_day_len/docker/dung_anh.sh <commit>
#   1. dựng thư mục ngữ cảnh tạm từ đúng commit đó + file bảng riêng tư của `data/` (dung_ngu_canh.py — dừng nếu kho ở commit khác chỉ mục)
#   2. docker build ⇒ ảnh hue-rag-app:<7 ký tự sha>
#   3. kiểm trong ảnh: 0 file cấm ở phần dữ liệu, số bài kho = số bài của bản ghi dựng, smoke không mạng (PIL, tiktoken, pptx, docx, onnxruntime, sentencepiece, ortools, import api.app, xuất .pptx/.docx; không có torch/transformers và không nướng e5-small)
#   4. xoá thư mục ngữ cảnh tạm (nó có bản chép file riêng tư)
# File gói (Dockerfile, lam_moi_khoa.py) lấy từ CÂY ĐANG ĐỨNG, code + kho lấy từ <commit>.
# Thư mục data/: mặc định của cây chính (cây đầu trong `git worktree list`); chỗ khác thì đặt HUE_DU_LIEU=<đường dẫn>.
set -euo pipefail
GOI=$(cd "$(dirname "$0")" && pwd)
cd "$GOI"
REF=${1:?dùng: dung_anh.sh <commit hoặc nhánh, vd origin/main>}
SHA=$(git rev-parse --short=7 "$REF^{commit}")
CAY_CHINH=$(git worktree list --porcelain | head -n 1 | cut -d' ' -f2-)
DU_LIEU=${HUE_DU_LIEU:-$CAY_CHINH/data}
NGU_CANH=$(mktemp -d /tmp/hue_ngu_canh.XXXXXX)
trap 'rm -rf "$NGU_CANH"' EXIT

UV_PROJECT_ENVIRONMENT=$CAY_CHINH/.venv uv run --no-sync python "$GOI/dung_ngu_canh.py" --ref "$REF" --du-lieu "$DU_LIEU" --ra "$NGU_CANH"
cp "$GOI/lam_moi_khoa.py" "$NGU_CANH/"
# linux/amd64: máy đích là máy x86-64 (họ t3a); dựng trên máy ARM mà không ghi rõ sẽ ra ảnh không chạy được ở đó
docker build --platform linux/amd64 -f "$GOI/Dockerfile" -t "hue-rag-app:$SHA" --label "hue.commit=$(git rev-parse "$REF^{commit}")" "$NGU_CANH"

MONG=$(grep -oE '^bai_kho: [0-9]+' "$NGU_CANH/DANH_SACH.txt" | cut -d' ' -f2)
read -r CAM CO < <(docker run --rm --network none --entrypoint bash "hue-rag-app:$SHA" -c \
  'cd /app && echo "$(find data knowledge-base-hue frontend/dist -type f | grep -ciE "sealed|\.env$|/rieng/|_source-dumps|/evaluation/") $(find knowledge-base-hue -name "*.md" | wc -l)"')
[ "$CAM" = 0 ] || { echo "DỪNG: ảnh có $CAM file cấm ở phần dữ liệu — không dùng ảnh này"; exit 1; }
[ "$CO" = "$MONG" ] || { echo "DỪNG: ảnh có $CO bài kho, bản ghi dựng có $MONG"; exit 1; }
# Smoke không mạng: import module native (PIL, tiktoken, pptx, docx, onnxruntime, sentencepiece, ortools), xác nhận 0 torch/transformers, kiểm `import api.app`, anh_bai_map.json và tạo .pptx + .docx tối thiểu trong /tmp (model e5-small ONNX gắn :ro lúc chạy, không nằm trong ảnh).
docker run --rm --network none --entrypoint python "hue-rag-app:$SHA" -c "
import json
import sys
from importlib.util import find_spec
from pathlib import Path
import PIL.Image
import tiktoken
import pptx
import docx
import onnxruntime
import sentencepiece
import ortools
from ortools.sat.python import cp_model

for banned in ('torch', 'sentence_transformers', 'transformers'):
    assert find_spec(banned) is None, f'goi cam co trong anh prod: {banned}'
assert 'CPUExecutionProvider' in onnxruntime.get_available_providers()
assert sentencepiece.SentencePieceProcessor is not None
assert cp_model.CpModel is not None

sys.path.insert(0, '/app/backend')
import api.app
assert api.app.app is not None
assert not ({'torch', 'sentence_transformers', 'transformers'} & set(sys.modules))

assert len(tiktoken.get_encoding('o200k_base').encode('Huế')) > 0

prs = pptx.Presentation()
prs.slides.add_slide(prs.slide_layouts[6])
out_pptx = '/tmp/smoke_test.pptx'
prs.save(out_pptx)
with open(out_pptx, 'rb') as f:
    assert len(f.read()) > 0

doc = docx.Document()
doc.add_paragraph('Huế')
out_docx = '/tmp/smoke_test.docx'
doc.save(out_docx)
with open(out_docx, 'rb') as f:
    assert len(f.read()) > 0

anh_map = json.loads(Path('/app/backend/api/anh_bai_map.json').read_text(encoding='utf-8'))
assert isinstance(anh_map, dict) and len(anh_map) >= 200, len(anh_map)
pub_root = Path('/app/frontend/public')
missing = [src for src in anh_map.values() if not (pub_root / src.lstrip('/')).is_file()]
assert not missing, f'thieu anh_bai_map: {missing[:5]}'
" || { echo "DỪNG: ảnh không vượt qua smoke không mạng (PIL / tiktoken / pptx / docx / onnxruntime / sentencepiece / ortools / api.app / anh_bai_map)" >&2; exit 1; }
echo "XONG: hue-rag-app:$SHA · $(docker images "hue-rag-app:$SHA" --format '{{.Size}}') · $CO bài kho · 0 file cấm · smoke không mạng OK"
echo "Chạy thử ở máy này: HUE_IMAGE=hue-rag-app:$SHA $GOI/thu_o_may.sh len"
