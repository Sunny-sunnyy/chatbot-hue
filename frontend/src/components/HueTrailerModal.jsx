import { useCallback, useEffect, useRef, useState } from "react";
import { Film, X } from "lucide-react";
import { ANH_SON_MAI } from "../anh.js";
import { giamChuyenDong } from "../hieuUng.js";

export function HueTrailerModal({ open, onClose }) {
  const [videoError, setVideoError] = useState(false);
  const [closing, setClosing] = useState(false);
  const closeBtnRef = useRef(null);
  const openerRef = useRef(null);
  const timerRef = useRef(null);
  const closingRef = useRef(false);
  const onCloseRef = useRef(onClose);

  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  const requestClose = useCallback(() => {
    if (closingRef.current) return;
    if (giamChuyenDong()) {
      onCloseRef.current?.();
      return;
    }
    closingRef.current = true;
    setClosing(true);
    timerRef.current = window.setTimeout(() => {
      closingRef.current = false;
      setClosing(false);
      timerRef.current = null;
      onCloseRef.current?.();
    }, 200);
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    closingRef.current = false;
    setClosing(false);
    setVideoError(false);
    openerRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const raf = window.requestAnimationFrame(() => closeBtnRef.current?.focus({ preventScroll: true }));
    const onKey = e => {
      if (e.key === "Escape") requestClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.cancelAnimationFrame(raf);
      if (timerRef.current) {
        window.clearTimeout(timerRef.current);
        timerRef.current = null;
      }
      closingRef.current = false;
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKey);
      const opener = openerRef.current;
      openerRef.current = null;
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    };
  }, [open, requestClose]);

  if (!open) return null;

  return (
    <div
      className={`trailer-backdrop${closing ? " is-closing" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-label="Phim ngắn về Huế (20 giây)"
      onClick={e => {
        if (e.target === e.currentTarget) requestClose();
      }}
    >
      <div className="trailer-dialog">
        <div className="trailer-head">
          <span className="trailer-title">
            <span className="trailer-title-ic" aria-hidden="true">
              <Film size={15} />
            </span>
            <span>Huế qua bốn mùa di sản (20s)</span>
          </span>
          <button
            ref={closeBtnRef}
            type="button"
            className="trailer-close"
            aria-label="Đóng phim ngắn"
            onClick={requestClose}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>

        <div className="trailer-body">
          {videoError ? (
            <div className="trailer-fallback">
              <img
                src={ANH_SON_MAI.trailer.poster}
                alt="Huế qua bốn mùa di sản"
                onError={e => {
                  if (e.currentTarget.dataset.fb) {
                    e.currentTarget.style.display = "none";
                  } else {
                    e.currentTarget.dataset.fb = "1";
                    e.currentTarget.src = ANH_SON_MAI.heroDark;
                  }
                }}
              />
              <div className="trailer-fallback-scrim" aria-hidden="true" />
              <p>Phim ngắn đang được cập nhật — mời bạn quay lại xem sau.</p>
            </div>
          ) : (
            <video
              controls
              autoPlay
              muted
              playsInline
              preload="metadata"
              poster={ANH_SON_MAI.trailer.poster}
              onError={() => setVideoError(true)}
            >
              <source
                src={ANH_SON_MAI.trailer.mp4}
                type="video/mp4"
                onError={() => setVideoError(true)}
              />
            </video>
          )}
        </div>
      </div>
    </div>
  );
}

export default HueTrailerModal;
