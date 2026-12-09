// Ô tìm của trang Khám phá (hàm thuần, test bằng node: `backend/tests/test_article_search_ui.py`). So tiêu đề trước (đúng dấu → bỏ dấu),
// rồi mới nối các bài khớp ở trường phụ (`tom_tat`, `mo_ta`, `chu_de`, `nhan`, `tu_khoa`) cũng theo đúng dấu → bỏ dấu;
// giữ nguyên thứ tự gốc trong từng nhóm.
export function boDau(s) {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
}

const coDau = s => s.normalize("NFC").toLowerCase();
const TRUONG_PHU = ["tom_tat", "mo_ta", "chu_de", "nhan", "tu_khoa"];

function vanBanPhu(b) {
  const phan = [];
  for (const k of TRUONG_PHU) {
    const v = b?.[k];
    if (typeof v === "string" && v) phan.push(v);
    else if (Array.isArray(v)) {
      for (const x of v) {
        if (typeof x === "string" && x) phan.push(x);
      }
    }
  }
  return phan.join(" ");
}

export function timBai(bai, tim) {
  const q = tim.trim();
  if (!q) return bai;
  const qBo = boDau(q), qDau = coDau(q);
  const dung = [], gan = [], phuDung = [], phuGan = [];
  for (const b of bai) {
    const td = b?.tieu_de || "";
    if (coDau(td).includes(qDau)) dung.push(b);
    else if (boDau(td).includes(qBo)) gan.push(b);
    else {
      const phu = vanBanPhu(b);
      if (!phu) continue;
      if (coDau(phu).includes(qDau)) phuDung.push(b);
      else if (boDau(phu).includes(qBo)) phuGan.push(b);
    }
  }
  return [...dung, ...gan, ...phuDung, ...phuGan];
}
