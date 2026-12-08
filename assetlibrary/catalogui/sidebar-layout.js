(() => {
  const handle = document.getElementById("sidebar-resize");
  const rail = document.getElementById("library-sidebar");
  if (!handle || !rail) return;

  const key = "studio.sidebar.width";
  const min = 180;
  const defaultWidth = 215;
  let preference = defaultWidth;
  try {
    const saved = Number(localStorage.getItem(key));
    if (Number.isFinite(saved) && saved >= min && saved <= 480) preference = saved;
  } catch {}

  function update() {
    const max = Math.min(480, Math.floor(innerWidth * .45));
    const width = Math.max(min, Math.min(preference, max));
    document.body.style.setProperty("--rail-preference", width + "px");
    handle.setAttribute("aria-valuemax", String(Math.max(min, max)));
    handle.setAttribute("aria-valuenow", String(width));
    handle.setAttribute("aria-valuetext", width + " 像素");
  }

  function setWidth(value) {
    preference = Math.round(Math.max(min, Math.min(Number(handle.getAttribute("aria-valuemax")), value)));
    update();
  }
  function save() {
    try { localStorage.setItem(key, String(preference)); } catch {}
  }
  let startX, startWidth;
  handle.addEventListener("pointerdown", e => {
    if (e.button !== 0 || !e.isPrimary) return;
    handle.setPointerCapture(e.pointerId);
    handle.dataset.dragging = "";
    startX = e.clientX;
    startWidth = rail.getBoundingClientRect().width;
  });
  handle.addEventListener("pointermove", e => {
    if (handle.hasPointerCapture(e.pointerId)) setWidth(startWidth + e.clientX - startX);
  });
  handle.addEventListener("lostpointercapture", () => {
    delete handle.dataset.dragging;
    save();
  });
  handle.addEventListener("dblclick", () => {
    setWidth(defaultWidth);
    save();
  });
  handle.addEventListener("keydown", e => {
    const width = rail.getBoundingClientRect().width;
    const step = e.shiftKey ? 40 : 10;
    const next = {ArrowLeft:width-step, ArrowRight:width+step, Home:min, End:480, Enter:defaultWidth}[e.key];
    if (next === undefined) return;
    e.preventDefault();
    setWidth(next);
    save();
  });
  window.addEventListener("resize", update);
  update();
})();
