import { useCallback, useEffect, useState } from "react";

export const THEME_STORAGE_KEY = "hue_theme";
export const THEME_EVENT = "hue-theme-change";

function docThemeLuu() {
  try {
    const v = window.localStorage?.getItem(THEME_STORAGE_KEY) || window.localStorage?.getItem("hue_mau3_theme");
    if (v === "light" || v === "dark") return v;
  } catch {
    // Trình duyệt chặn localStorage ⇒ dùng mặc định tối
  }
  return null;
}

export function getTheme() {
  if (typeof document !== "undefined") {
    const attr = document.documentElement.getAttribute("data-theme");
    if (attr === "light" || attr === "dark") return attr;
  }
  if (typeof window !== "undefined") {
    return docThemeLuu() || "dark";
  }
  return "dark";
}

function apDungTheme(theme) {
  if (typeof document !== "undefined") {
    document.documentElement.setAttribute("data-theme", theme);
  }
}

export function setTheme(next) {
  const value = next === "light" ? "light" : "dark";
  try {
    window.localStorage?.setItem(THEME_STORAGE_KEY, value);
  } catch {
    // Bỏ qua khi không ghi được localStorage
  }
  apDungTheme(value);
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent(THEME_EVENT, { detail: { theme: value } }));
  }
  return value;
}

export function toggleTheme() {
  return setTheme(getTheme() === "light" ? "dark" : "light");
}

/** Hook đồng bộ chế độ Sáng ↔ Tối qua localStorage, CustomEvent và MutationObserver. */
export function useTheme() {
  const [theme, setLocalTheme] = useState(() => getTheme());

  useEffect(() => {
    const sync = () => setLocalTheme(getTheme());
    const onStorage = e => {
      if (!e.key || e.key === THEME_STORAGE_KEY || e.key === "hue_mau3_theme") {
        const next = docThemeLuu() || "dark";
        apDungTheme(next);
        setLocalTheme(next);
      }
    };
    window.addEventListener(THEME_EVENT, sync);
    window.addEventListener("storage", onStorage);
    const mo = typeof MutationObserver !== "undefined"
      ? new MutationObserver(sync)
      : null;
    mo?.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    return () => {
      window.removeEventListener(THEME_EVENT, sync);
      window.removeEventListener("storage", onStorage);
      mo?.disconnect();
    };
  }, []);

  const capNhat = useCallback(next => setTheme(next), []);
  const dao = useCallback(() => toggleTheme(), []);

  return {
    theme,
    isDark: theme === "dark",
    isLight: theme === "light",
    setTheme: capNhat,
    toggleTheme: dao,
  };
}

if (typeof document !== "undefined") {
  apDungTheme(docThemeLuu() || getTheme());
}

export function giamChuyenDong() {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return false;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

const BO_CHON_HIEN = ".hien:not(.da-hien), .chu-hien:not(.da-hien), .kp2-the-anh:not(.da-hien), .tk-anh-nho:not(.da-hien), .lkh-song-ngay:not(.da-hien), .reveal:not(.da-hien)";

function trongHoacTrenViewport(el) {
  const r = el.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return false;
  return r.top < window.innerHeight - 40;
}

/** Khởi tạo theme và lớp hiệu ứng cuộn/tải trang tôn trọng prefers-reduced-motion. */
export function batHieuUng() {
  apDungTheme(docThemeLuu() || getTheme());
  if (giamChuyenDong() || typeof IntersectionObserver === "undefined") return;
  document.documentElement.classList.add("hieu-ung");

  const io = new IntersectionObserver(entries => entries.forEach(e => {
    if (e.isIntersecting) {
      e.target.classList.add("da-hien");
      io.unobserve(e.target);
    }
  }), { rootMargin: "0px 0px -40px 0px", threshold: 0.01 });

  const theoDoi = el => {
    if (el.classList.contains("da-hien")) return;
    if (trongHoacTrenViewport(el)) {
      el.classList.add("da-hien");
      return;
    }
    io.observe(el);
  };

  const quet = root => {
    if (root.nodeType === 1 && root.matches(BO_CHON_HIEN)) theoDoi(root);
    root.querySelectorAll?.(BO_CHON_HIEN).forEach(theoDoi);
  };

  quet(document);

  if (document.body) {
    new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => {
      if (n.nodeType === 1) quet(n);
    }))).observe(document.body, { childList: true, subtree: true });
  }

  window.addEventListener("hashchange", () => {
    window.requestAnimationFrame(() => quet(document));
  });

  document.addEventListener("focusin", e => {
    const goc = e.target?.closest?.(BO_CHON_HIEN);
    if (!goc) return;
    goc.classList.add("da-hien");
    io.unobserve(goc);
    goc.querySelectorAll?.(BO_CHON_HIEN).forEach(el => {
      el.classList.add("da-hien");
      io.unobserve(el);
    });
  });

  if (typeof CSS === "undefined" || !CSS.supports("animation-timeline: scroll()")) {
    const doi = () => {
      const scrolled = window.scrollY > 40;
      document.querySelector(".nav-wrap")?.classList.toggle("da-cuon", scrolled);
      document.querySelector(".hd-cuon")?.classList.toggle("da-cuon", window.scrollY > 120);
    };
    doi();
    window.addEventListener("scroll", doi, { passive: true });
  }
}
