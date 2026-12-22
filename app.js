document.getElementById("theme-toggle").addEventListener("click", () => {
  const dark = document.documentElement.classList.toggle("dark");
  try { localStorage.setItem("theme", dark ? "dark" : "light"); } catch (e) {}
});
document.getElementById("year").textContent = new Date().getFullYear();

// highlight the nav link of the section in view
const heroBand = document.querySelector(".hero-band");
if (heroBand) {
  const navLinks = [...document.querySelectorAll(".nav-links a")];
  const spy = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      navLinks.forEach((a) => a.setAttribute("aria-current", a.hash === "#" + e.target.id));
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  // every section, so one without a nav link (Work, Writing) clears the highlight
  document.querySelectorAll("main section[id]").forEach((s) => spy.observe(s));
  spy.observe(heroBand); // no id, so it clears the highlight at the top
}

// project screenshots: a thumbnail swaps the main image
document.addEventListener("click", (e) => {
  const t = e.target.closest(".thumb");
  if (!t) return;
  const media = t.closest(".media"), main = media.querySelector(".shot-main img");
  main.srcset = t.firstElementChild.srcset; // before src, or the old srcset would win
  main.src = t.dataset.src;
  main.alt = t.dataset.alt;
  media.querySelectorAll(".thumb").forEach((b) => b.setAttribute("aria-pressed", b === t));
});

// experience: a company tab shows its job card
const jobPanel = document.getElementById("job-panel");
if (jobPanel) document.getElementById("job-tabs").addEventListener("click", (e) => {
  const tab = e.target.closest(".job-tab");
  if (!tab) return;
  document.querySelectorAll(".job-tab").forEach((t) => t.setAttribute("aria-selected", t === tab));
  jobPanel.setAttribute("aria-labelledby", tab.id);
  [...jobPanel.children].forEach((card, i) => (card.hidden = i != tab.dataset.i));
});

// project doc: highlight the menu entry of the section being read, the last heading that scrolled up under the sticky nav
const docRoot = document.getElementById("doc");
if (docRoot) {
  const secs = [...docRoot.querySelectorAll(".doc-body > section")];
  const tocLinks = [...docRoot.querySelectorAll(".doc-toc a")];
  const spy = () => {
    const cur = secs.filter((sec) => sec.getBoundingClientRect().top <= 150).pop();
    tocLinks.forEach((a) => a.setAttribute("aria-current", !!cur && a.hash === "#" + cur.id));
  };
  addEventListener("scroll", spy, { passive: true });
  spy();
}

const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

// section heads fade up on scroll
function initReveal() {
  if (calm) return;
  const targets = document.querySelectorAll(".head");
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (!e.isIntersecting) return;
      const el = e.target;
      el.classList.add("in");
      // drop the reveal classes afterwards so hover transforms work normally
      const done = (ev) => {
        if (ev.target !== el || ev.propertyName !== "opacity") return; // ignore child transitions
        el.classList.remove("reveal", "in");
        el.removeEventListener("transitionend", done);
      };
      el.addEventListener("transitionend", done);
      io.unobserve(el);
    });
  }, { rootMargin: "0px 0px -8% 0px" });
  // measure everything first, then change classes: mixing the two forces a layout per element
  // already on screen stays as it is: hiding it now would flash
  [...targets].filter((el) => el.getBoundingClientRect().top >= innerHeight).forEach((el) => {
    el.classList.add("reveal");
    io.observe(el);
  });
}

initReveal();

// Google Analytics, loaded once the page is done so it does not compete with rendering
window.dataLayer = window.dataLayer || [];
function gtag() { dataLayer.push(arguments); }
gtag("js", new Date());
gtag("config", "G-3TSESWXG19");
addEventListener("load", () => (window.requestIdleCallback || setTimeout)(() => {
  const s = document.createElement("script");
  s.async = true;
  s.src = "https://www.googletagmanager.com/gtag/js?id=G-3TSESWXG19";
  document.head.append(s);
}));
