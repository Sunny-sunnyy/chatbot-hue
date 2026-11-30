// Lớp hiệu ứng H1 (đợt 0 giao diện, 14/11/2026; cập nhật cuộn mượt 1 lần 30/11/2026). Không thư viện.
// Máy không bật giảm chuyển động ⇒ <html class="hieu-ung"> (mọi hiệu ứng trong hieu_ung.css chỉ chạy dưới lớp này).
// Luôn dùng MỘT IntersectionObserver (once: true qua unobserve) + MutationObserver cho các phần tử hiện dần khi cuộn,
// và sự kiện cuộn cho thanh menu .hd-cuon.
export function giamChuyenDong() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

const BO_CHON_HIEN = ".hien:not(.da-hien), .chu-hien:not(.da-hien), .kp2-the-anh:not(.da-hien), .tk-anh-nho:not(.da-hien), .lkh-song-ngay:not(.da-hien)";

function trongHoacTrenViewport(el) {
  const r = el.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return false;
  return r.top < window.innerHeight - 40;
}

export function batHieuUng() {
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

  if (!CSS.supports("animation-timeline: scroll()")) {
    const doi = () => document.querySelector(".hd-cuon")?.classList.toggle("da-cuon", window.scrollY > 120);
    window.addEventListener("scroll", doi, { passive: true });
  }
}
