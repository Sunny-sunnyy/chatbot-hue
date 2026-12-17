import { useEffect, useRef, useState } from "react";

function checkReducedMotion() {
  return typeof window !== "undefined"
    && typeof window.matchMedia === "function"
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function checkConstrainedNetwork() {
  if (typeof navigator === "undefined") return false;
  const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  if (!conn) return false;
  return conn.saveData === true || conn.effectiveType === "2g";
}

export function useCanPlayAmbientVideo() {
  const [reducedMotion, setReducedMotion] = useState(checkReducedMotion);
  const [constrainedNet, setConstrainedNet] = useState(checkConstrainedNetwork);

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return undefined;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const onChange = () => setReducedMotion(mq.matches);
    mq.addEventListener?.("change", onChange);
    return () => mq.removeEventListener?.("change", onChange);
  }, []);

  useEffect(() => {
    if (typeof navigator === "undefined") return undefined;
    const conn = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    if (!conn?.addEventListener) return undefined;
    const onChange = () => setConstrainedNet(checkConstrainedNetwork());
    conn.addEventListener("change", onChange);
    return () => conn.removeEventListener("change", onChange);
  }, []);

  return !reducedMotion && !constrainedNet;
}

export function AmbientVideo({
  webmSrc,
  mp4Src,
  poster,
  alt = "",
  className = "",
  fetchPriority,
  style,
}) {
  const canPlay = useCanPlayAmbientVideo();
  const [failed, setFailed] = useState(false);
  const videoRef = useRef(null);

  useEffect(() => {
    setFailed(false);
  }, [webmSrc, mp4Src, poster]);

  useEffect(() => {
    const el = videoRef.current;
    if (!canPlay || failed || !el) return undefined;
    if (typeof IntersectionObserver !== "function") {
      el.play?.().catch(() => {});
      return undefined;
    }
    const io = new IntersectionObserver(
      entries => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            el.play?.().catch(() => {});
          } else {
            el.pause?.();
          }
        }
      },
      { threshold: 0.15 }
    );
    io.observe(el);
    return () => io.disconnect();
  }, [canPlay, failed, webmSrc, mp4Src]);

  if (!canPlay || failed || (!webmSrc && !mp4Src)) {
    return (
      <img
        src={poster}
        alt={alt}
        className={className}
        decoding="async"
        fetchPriority={fetchPriority}
        style={{ objectFit: "cover", ...style }}
      />
    );
  }

  return (
    <video
      ref={videoRef}
      className={className}
      poster={poster}
      autoPlay
      muted
      loop
      playsInline
      preload="metadata"
      aria-hidden="true"
      style={{ objectFit: "cover", ...style }}
      onError={() => setFailed(true)}
    >
      {webmSrc && (
        <source
          src={webmSrc}
          type="video/webm"
          onError={!mp4Src ? () => setFailed(true) : undefined}
        />
      )}
      {mp4Src && (
        <source
          src={mp4Src}
          type="video/mp4"
          onError={() => setFailed(true)}
        />
      )}
    </video>
  );
}

export default AmbientVideo;
