import { useEffect, useRef, useState } from "react";
import { useCanPlayAmbientVideo } from "./AmbientVideo.jsx";

function checkHoverCapable() {
  return typeof window !== "undefined"
    && typeof window.matchMedia === "function"
    && window.matchMedia("(hover: hover)").matches;
}

export function HoverVideoCard({
  imgSrc,
  fallbackImgSrc,
  alt = "",
  webmSrc,
  mp4Src,
  mode = "hover",
  hovered,
  active = false,
  className = "",
  imgClassName = "",
}) {
  const canAmbient = useCanPlayAmbientVideo();
  const [hoverCapable, setHoverCapable] = useState(checkHoverCapable);
  const [internalHover, setInternalHover] = useState(false);
  const [inView, setInView] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [videoError, setVideoError] = useState(false);
  const [srcFallback, setSrcFallback] = useState(false);
  const wrapRef = useRef(null);
  const videoRef = useRef(null);
  const resetTimerRef = useRef(null);

  const isHovered = hovered !== undefined ? hovered : internalHover;
  const canMountVideo = Boolean(
    canAmbient
    && !videoError
    && (webmSrc || mp4Src)
    && (mode === "active" || hoverCapable)
  );
  const shouldPlay = canMountVideo && inView && (mode === "active" ? active : isHovered);

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return undefined;
    const mq = window.matchMedia("(hover: hover)");
    const onChange = () => setHoverCapable(mq.matches);
    mq.addEventListener?.("change", onChange);
    return () => mq.removeEventListener?.("change", onChange);
  }, []);

  useEffect(() => {
    setVideoError(false);
    setIsPlaying(false);
  }, [webmSrc, mp4Src]);

  useEffect(() => {
    setSrcFallback(false);
  }, [imgSrc]);

  useEffect(() => {
    const el = wrapRef.current;
    if (!canMountVideo || !el) return undefined;
    if (typeof IntersectionObserver !== "function") {
      setInView(true);
      return undefined;
    }
    const io = new IntersectionObserver(
      entries => {
        for (const entry of entries) {
          setInView(entry.isIntersecting);
        }
      },
      { threshold: 0.15 }
    );
    io.observe(el);
    return () => io.disconnect();
  }, [canMountVideo]);

  useEffect(() => {
    const v = videoRef.current;
    if (!v) return undefined;
    if (resetTimerRef.current) {
      window.clearTimeout(resetTimerRef.current);
      resetTimerRef.current = null;
    }
    if (shouldPlay) {
      v.play?.().catch(() => {});
    } else {
      v.pause?.();
      setIsPlaying(false);
      // Chờ kết thúc nhịp mờ opacity rồi mới tua về đầu để tránh giật khung hình
      if (mode === "hover" && v.readyState > 0) {
        resetTimerRef.current = window.setTimeout(() => {
          try { v.currentTime = 0; } catch { /* ignore */ }
          resetTimerRef.current = null;
        }, 380);
      }
    }
    return () => {
      if (resetTimerRef.current) {
        window.clearTimeout(resetTimerRef.current);
        resetTimerRef.current = null;
      }
    };
  }, [shouldPlay, mode]);

  const activeImg = srcFallback && fallbackImgSrc ? fallbackImgSrc : imgSrc;
  const cardClasses = [
    "hv-card",
    `hv-mode-${mode}`,
    canMountVideo ? "has-video" : "",
    shouldPlay ? "is-hovering" : "",
    isPlaying ? "is-playing" : "",
    className,
  ].filter(Boolean).join(" ");

  return (
    <div
      ref={wrapRef}
      className={cardClasses}
      onMouseEnter={mode === "hover" && hovered === undefined ? () => setInternalHover(true) : undefined}
      onMouseLeave={mode === "hover" && hovered === undefined ? () => setInternalHover(false) : undefined}
    >
      <img
        src={activeImg}
        alt={alt}
        className={imgClassName}
        loading="lazy"
        decoding="async"
        onError={() => {
          if (!srcFallback && fallbackImgSrc && fallbackImgSrc !== activeImg) {
            setSrcFallback(true);
          }
        }}
      />
      {canMountVideo && (
        <video
          ref={videoRef}
          className={`hv-video${isPlaying ? " is-playing" : ""}`}
          muted
          loop
          playsInline
          preload={mode === "active" && active ? "metadata" : "none"}
          aria-hidden="true"
          onPlaying={() => setIsPlaying(true)}
          onError={() => setVideoError(true)}
        >
          {webmSrc && (
            <source
              src={webmSrc}
              type="video/webm"
              onError={!mp4Src ? () => setVideoError(true) : undefined}
            />
          )}
          {mp4Src && (
            <source
              src={mp4Src}
              type="video/mp4"
              onError={() => setVideoError(true)}
            />
          )}
        </video>
      )}
      {mode === "hover" && canMountVideo && (
        <span className="hv-cue" aria-hidden="true">
          <span className="hv-cue-dot" />
        </span>
      )}
    </div>
  );
}

export default HoverVideoCard;
