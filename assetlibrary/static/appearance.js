(() => {
  const root = document.documentElement;
  const key = "asset-team.appearance";
  const system = matchMedia("(prefers-color-scheme: dark)");
  const modes = {system:"跟随系统", light:"浅色", dark:"深色", butter:"淡黄", sage:"淡绿"};
  const accents = {blue:"亮蓝", orange:"橙色", purple:"紫色", teal:"青绿", rose:"玫红", white:"纯白"};
  const defaultAccent = "blue";
  let panel;

  function read() {
    try { return JSON.parse(localStorage.getItem(key)) || {}; }
    catch { return {}; }
  }
  let choices = read();
  function apply() {
    const accent = Object.hasOwn(accents, choices.accent) ? choices.accent : defaultAccent;
    const mode = Object.hasOwn(modes, choices.mode) ? choices.mode : "system";
    root.dataset.accent = accent;
    root.dataset.scheme = mode === "system" ? (system.matches ? "dark" : "light") : mode;
    if (!panel) return;
    for (const radio of panel.querySelectorAll("input")) {
      radio.checked = radio.value === (radio.name === "mode" ? mode : accent);
    }
    panel.querySelector("summary").title = "外观 · " + modes[mode] + " · " + accents[accent];
  }

  function choice(name, value, caption, sample, style) {
    return '<label class="appearance-choice ' + style + '"><input type="radio" name="' + name +
      '" value="' + value + '"><span class="choice-face">' + sample + '<span>' + caption + '</span></span></label>';
  }

  apply();
  system.addEventListener("change", apply);
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) { choices = read(); apply(); }
  });
  document.addEventListener("DOMContentLoaded", () => {
    const host = document.querySelector(".studio-header,.mastin");
    if (!host) return;
    panel = document.createElement("details");
    panel.className = "appearance";
    const previews = Object.entries(modes).filter(([value]) => value !== "system").map(([value, label]) => {
      const sample = '<span class="appearance-mini" data-preview="' + value + '" aria-hidden="true"><i></i><b></b><em></em></span>';
      return choice("mode", value, label, sample, "mode-choice");
    }).join("");
    const swatches = Object.entries(accents).map(([value, label]) =>
      choice("accent", value, label, '<i aria-hidden="true" class="color-chip" data-chip="' + value + '"></i>', "accent-choice")
    ).join("");
    panel.innerHTML = '<summary><i class="current-chip" aria-hidden="true"></i>外观</summary>' +
      '<div class="appearance-sheet"><fieldset><legend>界面底色</legend>' +
      choice("mode","system",modes.system,"","auto-choice") +
      '<div class="surface-options">' + previews + '</div></fieldset>' +
      '<fieldset><legend>强调色</legend><div class="accent-options">' + swatches + '</div></fieldset></div>';
    if(document.body.classList.contains("studio")){
      const link=document.createElement("a");link.href="/library-ui/scene-preferences.html";link.textContent="三维显示设置";
      link.className="scene-preferences-link";panel.querySelector(".appearance-sheet").append(link);
    }
    host.append(panel);
    apply();
    panel.addEventListener("change", event => {
      const radio = event.target;
      if (!radio.matches('input[type="radio"]')) return;
      choices = {mode: panel.querySelector('[name=mode]:checked').value,
                 accent: panel.querySelector('[name=accent]:checked').value};
      try { localStorage.setItem(key, JSON.stringify(choices)); } catch {}
      apply();
    });
    document.addEventListener("click", event => { if (!panel.contains(event.target)) panel.open = false; });
    panel.addEventListener("keydown", event => {
      if (event.key === "Escape" && panel.open) { panel.open = false; panel.querySelector("summary").focus(); }
    });
  });
})();
