import { useEffect, useRef, useState } from "react";
import { Camera, RotateCcw, Sparkles, X } from "lucide-react";
import { boDau } from "./timBai.js";

const KIEU = ["image/jpeg", "image/png", "image/webp"];
const MAX_BYTES = 10 * 1024 * 1024;
const MAX_QUERY = 500;
const KHONG_NHAN_RA = "Mình chưa nhận ra ảnh này — bạn gõ tên nơi / món bạn muốn hỏi nhé.";

export const ANH_MAU_HUYEN = [
  { id: "kinh_thanh", ten: "Ngọ Môn – Kinh thành Huế", src: `${import.meta.env.BASE_URL}anh/dau_trang_ngo_mon_nho.jpg`, hoi: "Đây là đâu và có gì đặc biệt?" },
  { id: "bun_bo", ten: "Bún bò Huế", src: `${import.meta.env.BASE_URL}anh/kp/k10y6hqy.jpg`, hoi: "Món này là gì và ăn ở đâu ngon?" },
  { id: "lang_khai_dinh", ten: "Lăng Khải Định", src: `${import.meta.env.BASE_URL}anh/lich/lang_khai_dinh.jpg`, hoi: "Công trình này có kiến trúc và giá vé thế nào?" },
];

const GOI_Y_ANH = [
  "Đây là đâu / món gì?",
  "Giờ mở cửa & giá vé?",
  "Gần đây có gì ăn ngon?",
  "Đường đi thế nào?",
];

function laCauNghiVanAnh(chu) {
  const s = boDau(chu);
  return /\b(co phai|phai khong|phai ko|phai k|dung khong|dung ko|o hue ha|o hue a|o hue nhi|o hue khong|o hue ko|thuoc hue|phai o hue|co o hue)\b/.test(s)
    || /(?:^|\s)(ha|nhi)\s*\?*$/.test(s);
}

export function cauGhep(chu, ten) {
  const goc = chu.trim();
  if (!goc) return `Giới thiệu về ${ten}`;
  const duoi = laCauNghiVanAnh(goc)
    ? ` (Ảnh nhận diện gợi ý: ${ten}; hãy giới thiệu ngắn về ${ten} để người dùng tự đối chiếu, không khẳng định chắc chắn ảnh thuộc Huế)`
    : ` (Ảnh nhận diện gợi ý: ${ten})`;
  return goc.slice(0, MAX_QUERY - duoi.length) + duoi;
}

function laHeic(file) {
  const type = String(file?.type || "").toLowerCase();
  const name = String(file?.name || "").toLowerCase();
  return type.includes("heic") || type.includes("heif") || /\.(heic|heif)$/i.test(name);
}

export function useHoiBangAnh({ bat, draft, disabled, onAsk, onGoTen, nhacChonAnh = false }) {
  // null · {phase: "kem", file, preview} · {phase: "dang", file, preview} · {phase: "loi", file?, preview?, text, canRetry?}
  const [state, setState] = useState(null);
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef(null);
  const nutRef = useRef(null);
  const rootRef = useRef(null);
  const luot = useRef(0);
  const abortRef = useRef(null);
  const turnUrlsRef = useRef([]);
  const moi = useRef({});
  moi.current = { disabled, onAsk, draft };

  function thuHoiAnhLuot() {
    for (const u of turnUrlsRef.current) {
      try { URL.revokeObjectURL(u); } catch { /* ignore */ }
    }
    turnUrlsRef.current = [];
  }

  useEffect(() => () => { if (state?.preview && state.preview.startsWith("blob:")) URL.revokeObjectURL(state.preview); }, [state?.preview]);
  useEffect(() => () => {
    luot.current += 1;
    abortRef.current?.abort();
    thuHoiAnhLuot();
  }, []);
  useEffect(() => {
    if (bat && nhacChonAnh) nutRef.current?.focus();
  }, [bat, nhacChonAnh]);
  useEffect(() => {
    if (state && rootRef.current?.closest(".tro-ly-trang")) window.scrollTo({ top: document.documentElement.scrollHeight });
  }, [state?.phase]);

  if (!bat) {
    return {
      nut: null,
      kem: null,
      kemGoiY: null,
      the: null,
      dragOver: false,
      onPaste: undefined,
      onDragOver: undefined,
      onDragLeave: undefined,
      onDrop: undefined,
      guiAnhMau: () => {},
      gui: () => false,
      xoa: () => {},
    };
  }

  function huy() {
    luot.current += 1;
    abortRef.current?.abort();
    if (state?.file) setState({ phase: "kem", file: state.file, preview: state.preview });
    else setState(null);
  }

  function dong(goTen) {
    luot.current += 1;
    abortRef.current?.abort();
    setState(null);
    if (goTen) onGoTen();
  }

  function chonAnh(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) dinhKem(file);
  }

  function onPaste(event) {
    const cb = event.clipboardData;
    const file = [...(cb?.files ?? [])].find(f => f.type.startsWith("image/") || laHeic(f));
    if (!file || cb.getData("text/plain")) return;
    event.preventDefault();
    if (!disabled && state?.phase !== "dang") dinhKem(file);
  }

  function onDragOver(event) {
    event.preventDefault();
    if (!disabled && state?.phase !== "dang") setDragOver(true);
  }

  function onDragLeave(event) {
    if (!event.currentTarget.contains(event.relatedTarget)) setDragOver(false);
  }

  function onDrop(event) {
    event.preventDefault();
    setDragOver(false);
    if (disabled || state?.phase === "dang") return;
    const file = [...(event.dataTransfer?.files || [])].find(f => f.type.startsWith("image/") || laHeic(f));
    if (file) dinhKem(file);
  }

  function dinhKem(file) {
    if (laHeic(file)) {
      return setState({
        phase: "loi",
        text: "Ảnh định dạng HEIC/HEIF chưa hỗ trợ trực tiếp — bạn chụp màn hình hoặc đổi sang JPEG, PNG, WEBP rồi gửi nhé.",
        canRetry: false,
      });
    }
    if (!KIEU.includes(file.type)) {
      return setState({
        phase: "loi",
        text: "Chọn ảnh JPEG, PNG hoặc WEBP (ảnh iPhone .heic vui lòng chuyển sang JPG hoặc chụp màn hình).",
        canRetry: false,
      });
    }
    if (file.size > MAX_BYTES) {
      return setState({ phase: "loi", text: "Ảnh lớn hơn 10 MB — chọn ảnh nhỏ hơn.", canRetry: false });
    }
    luot.current += 1;
    abortRef.current?.abort();
    setState({ phase: "kem", file, preview: URL.createObjectURL(file) });
  }

  function gui() {
    if (state?.phase === "kem") {
      nhanAnh(state.file, state.preview);
      return true;
    }
    if (state?.phase === "dang") return true;
    if (state?.phase === "loi") {
      setState(s => (s?.phase === "loi" ? { ...s, nhacDong: true } : s));
      return true;
    }
    return false;
  }

  async function guiAnhMau(sample) {
    if (disabled || state?.phase === "dang") return;
    try {
      const res = await fetch(sample.src);
      if (!res.ok) throw new Error("fetch_sample_failed");
      const blob = await res.blob();
      const file = new File([blob], `${sample.id}.jpg`, { type: blob.type || "image/jpeg" });
      nhanAnh(file, sample.src, sample.hoi);
    } catch {
      setState({ phase: "loi", text: "Chưa tải được ảnh mẫu — bạn thử chọn ảnh từ máy nhé.", canRetry: false });
    }
  }

  async function nhanAnh(file, preview, cauHoiRieng = null) {
    const toi = ++luot.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setState({ file, preview, phase: "dang" });
    let ungVien = [];
    let loiThongBao = null;
    let canRetry = true;
    try {
      const r = await fetch("/api/anh/ung_vien", {
        method: "POST",
        headers: { "Content-Type": file.type || "image/jpeg" },
        body: file,
        signal: controller.signal,
      });
      const du = await r.json().catch(() => null);
      if (!r.ok) {
        const loiMsg = (typeof du?.error?.message === "string" && du.error.message.trim())
          || (typeof du?.message === "string" && du.message.trim())
          || (typeof du?.detail === "string" && du.detail.trim())
          || "";
        if (r.status === 429) {
          loiThongBao = loiMsg || "Bạn đã dùng hết số lượt hỏi hôm nay. Vui lòng quay lại vào ngày mai.";
          canRetry = false;
        } else {
          loiThongBao = loiMsg || "Chưa xem được ảnh lúc này — bạn thử lại hoặc gõ tên nhé.";
        }
      } else {
        ungVien = du?.ung_vien ?? [];
        if (!ungVien.length && du?.loi) {
          loiThongBao = "Hệ thống xem ảnh đang bận hoặc quá thời gian — bạn thử lại hoặc gõ tên nhé.";
        }
      }
    } catch (e) {
      if (e?.name === "AbortError" || toi !== luot.current) return;
      loiThongBao = "Chưa xem được ảnh lúc này — kiểm tra mạng rồi thử lại nhé.";
    }
    if (toi !== luot.current) return;
    if (loiThongBao) return setState({ file, preview, phase: "loi", text: loiThongBao, canRetry });
    if (!ungVien.length) return setState({ file, preview, phase: "loi", text: KHONG_NHAN_RA, canRetry: false });
    if (moi.current.disabled) {
      return setState({ file, preview, phase: "loi", text: "Đang trả lời câu trước — đợi xong rồi bạn gửi lại ảnh nhé.", canRetry: true });
    }
    const anh = URL.createObjectURL(file);
    turnUrlsRef.current.push(anh);
    const chu = cauHoiRieng != null ? cauHoiRieng : moi.current.draft;
    setState(null);
    hoiVoiTen(ungVien[0].ten, chu, anh);
  }

  function hoiVoiTen(ten, chu, anh) {
    moi.current.onAsk(cauGhep(chu, ten), { chu: chu.trim() || cauGhep(chu, ten), anh });
  }

  const nut = (
    <>
      <button
        ref={nutRef}
        type="button"
        className="nut-anh"
        aria-label="Hỏi bằng ảnh"
        title="Đính kèm ảnh (JPEG, PNG, WebP)"
        disabled={disabled || state?.phase === "dang"}
        onClick={() => inputRef.current?.click()}
      >
        <Camera size={19} aria-hidden="true" />
      </button>
      <input ref={inputRef} type="file" accept={KIEU.join(",")} className="sr-only" tabIndex={-1} aria-hidden="true" onChange={chonAnh} />
    </>
  );

  const kem = state?.phase === "kem" && (
    <span className="anh-kem">
      <img src={state.preview} alt="Ảnh đính kèm" />
      <button type="button" aria-label="Bỏ ảnh" title="Bỏ ảnh" onClick={() => setState(null)}>×</button>
    </span>
  );

  const kemGoiY = state?.phase === "kem" && (
    <div className="hoi-anh-goi-y" role="group" aria-label="Câu hỏi nhanh kèm ảnh">
      <span className="hoi-anh-goi-y-nhan"><Sparkles size={13} aria-hidden="true" /> Hỏi nhanh với ảnh này:</span>
      {GOI_Y_ANH.map(q => (
        <button key={q} type="button" className="chip chip-sm" disabled={disabled}
                onClick={() => nhanAnh(state.file, state.preview, q)}>
          {q}
        </button>
      ))}
    </div>
  );

  const the = state && state.phase !== "kem" && (
    <div className="hoi-anh" ref={rootRef}>
      <div className={`bubble hoi-anh-the${state.phase === "loi" ? " hoi-anh-loi" : ""}`} role="status">
        {state.phase === "loi" && (
          <button type="button" className="hoi-anh-dong" aria-label="Đóng thông báo ảnh" onClick={() => dong(false)}>
            <X size={15} aria-hidden="true" />
          </button>
        )}
        {state.preview && (
          <div className="hoi-anh-xem-wrap">
            <img src={state.preview} alt="Ảnh bạn vừa chọn" className="hoi-anh-xem" />
            {state.phase === "dang" && <span className="hoi-anh-quet" aria-hidden="true" />}
          </div>
        )}
        {state.phase === "dang" && (
          <div className="hoi-anh-trang-thai">
            <p>Đang nhận diện địa điểm / món ăn…</p>
            <button type="button" className="retry" onClick={huy}>Huỷ</button>
          </div>
        )}
        {state.phase === "loi" && (
          <div className="hoi-anh-trang-thai">
            <p>{state.text}</p>
            <p
              className={state.nhacDong ? "hoi-anh-nhac hoi-anh-nhac-dam" : "hoi-anh-nhac"}
              role={state.nhacDong ? "alert" : undefined}
            >
              {state.nhacDong
                ? 'Ảnh chưa được gửi — bấm "Gõ tên" hoặc "×" để đóng thẻ ảnh trước khi hỏi bằng chữ, hoặc chọn ảnh khác.'
                : 'Bấm "Gõ tên" hoặc "×" để đóng thẻ ảnh nếu bạn muốn gửi câu hỏi bằng chữ.'}
            </p>
            <div className="hoi-anh-nut-row">
              {state.file && state.canRetry && (
                <button type="button" className="btn-gold" disabled={disabled}
                        onClick={() => nhanAnh(state.file, state.preview)}>
                  <RotateCcw size={14} aria-hidden="true" />
                  Thử lại
                </button>
              )}
              <button type="button" className="retry" onClick={() => dong(true)}>Gõ tên</button>
              <button type="button" className="retry" onClick={() => inputRef.current?.click()}>Chọn ảnh khác</button>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return {
    nut,
    kem,
    kemGoiY,
    the,
    dragOver,
    onPaste,
    onDragOver,
    onDragLeave,
    onDrop,
    guiAnhMau,
    gui,
    xoa: () => {
      luot.current += 1;
      abortRef.current?.abort();
      setState(null);
      thuHoiAnhLuot();
    },
  };
}
