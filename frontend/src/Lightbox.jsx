import { ViewTransition, useEffect, useRef, useState } from "react";
import { ImageOff, X } from "lucide-react";
import { ganPhienBanMedia } from "./anh.js";

function chuanHoaAnh(src) {
  if (typeof src !== "string") return "";
  const s = src.trim();
  if (!s || /^(javascript|data):/i.test(s)) return "";
  if (s.startsWith("/anh/")) return ganPhienBanMedia(`${import.meta.env.BASE_URL}${s.slice(1)}`);
  return s;
}

/** Hộp phóng to ảnh dùng <dialog> gốc kết hợp React 19.3 <ViewTransition>; không hiện ghi công ảnh. */
export function Lightbox({ open, src, alt = "", caption = "", onClose }) {
  const dialogRef = useRef(null);
  const [imgErr, setImgErr] = useState(false);
  const isOpen = open ?? Boolean(src);
  const resolvedSrc = chuanHoaAnh(src);

  useEffect(() => {
    setImgErr(false);
  }, [resolvedSrc, isOpen]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (isOpen) {
      if (!dialog.open) {
        try {
          dialog.showModal();
        } catch {
          dialog.setAttribute("open", "");
        }
      }
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  return (
    <dialog
      ref={dialogRef}
      className="lightbox-dialog"
      aria-label={caption || alt || "Xem ảnh phóng to"}
      onCancel={e => {
        e.preventDefault();
        onClose?.();
      }}
      onClick={e => {
        if (e.target === dialogRef.current) onClose?.();
      }}
    >
      <button
        type="button"
        className="lightbox-close"
        aria-label="Đóng ảnh"
        onClick={() => onClose?.()}
      >
        <X size={20} aria-hidden="true" />
      </button>

      <ViewTransition>
        {isOpen && (
          <div className="lightbox-inner">
            {resolvedSrc && !imgErr ? (
              <img
                src={resolvedSrc}
                alt={alt || caption || ""}
                onError={() => setImgErr(true)}
              />
            ) : (
              <div className="lightbox-fallback" role="img" aria-label={alt || caption || "Không tải được ảnh"}>
                <ImageOff size={36} aria-hidden="true" />
                <span>Chưa tải được ảnh này</span>
              </div>
            )}
            {caption && <p className="lightbox-cap">{caption}</p>}
          </div>
        )}
      </ViewTransition>
    </dialog>
  );
}

export default Lightbox;
