const lecteur = (() => {
  const editions = () => [...document.querySelectorAll(".edition")];
  const fragment = (lang, mode, id) => "#" + [lang, mode, id].join("/");
  const modes = ["duo", "diapo", "support", "plan", "presentation"];
  const number = () => current.root.querySelector("input");
  const resize = new ResizeObserver(fitSlide);
  let current;
  let previousMode = "duo";
  let automaticScroll;

  function offset() {
    const {mode, stage, slides, slide} = current;
    return mode === "support"
      ? stage.scrollTop + slides[0].getBoundingClientRect().top - slide.getBoundingClientRect().top
      : stage.scrollTop;
  }

  function fitSlide() {
    const {stage, slide, mode} = current;
    if (mode === "presentation") fitCard(stage, slide.querySelector(".slide"));
  }

  const returnMode = () => current.reader?.mode || "duo";

  function presentationTools() {
    const {root, mode, stage} = current;
    const active = mode === "presentation";
    const button = root.querySelector(".present");
    const back = returnMode() === "duo" ? button.dataset.return
      : root.querySelector(`.tabs [data-go="${returnMode()}"]`).textContent;
    button.firstElementChild.textContent = active ? "↩" : "▶";
    button.lastElementChild.textContent = active ? back : button.dataset.enter;
    button.setAttribute("aria-pressed", String(active));
    button.setAttribute("aria-keyshortcuts", active ? "Alt+P Escape" : "Alt+P");
    button.title = button.textContent.trim() + " · Alt + P";
    resize.disconnect();
    if (active) {
      fitSlide();
      resize.observe(stage);
    }
  }

  function position(next, navigation = false) {
    const {root, slides, mode} = current;
    const index = Math.max(0, Math.min(slides.length - 1, next));
    const slide = slides[index];
    const id = slide.dataset.key;
    current = {...current, id, index, slide};
    root.querySelector(".pair.active")?.classList.remove("active");
    slide.classList.add("active");
    root.querySelector(".row[aria-current]")?.removeAttribute("aria-current");
    root.querySelectorAll(".row")[index].setAttribute("aria-current", "step");
    for (const link of root.querySelectorAll("[data-go]")) {
      link.setAttribute("href", fragment(root.lang, link.dataset.go, id));
      if (mode === link.dataset.go) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    root.querySelector(".current-title").textContent = slide.querySelector("h2").textContent;
    root.querySelector("progress").value = index + 1;
    root.querySelector('[data-step="-1"]').disabled = index === 0;
    root.querySelector('[data-step="1"]').disabled = index === slides.length - 1;
    number().value = index + 1;
    document.dispatchEvent(new CustomEvent("position", {detail: {navigation}}));
  }

  function draw(restore = null) {
    const [lang, view, key, extra] = location.hash.slice(1).split("/");
    const all = editions();
    const root = all.find(el => el.lang === lang) || all[0];
    const mode = modes.includes(view) ? view : "duo";
    const slides = [...root.querySelectorAll(".pair")];
    const index = slides.findIndex(el => el.dataset.key === key);
    const stage = root.querySelector(".stage");
    const warning = root.querySelector("header > .warning");
    const fallback = slides[Math.min(current?.index || 0, slides.length - 1)];
    const id = index < 0 ? fallback.dataset.key : key;
    // Le bouton de retour et l’historique du navigateur retrouvent le même passage.
    const from = current?.reader;
    const same = from?.mode === mode && from.id === id && from.lang === root.lang;
    const scroll = restore ?? (same ? from.scroll : null);
    const reader = mode === "presentation" ? history.state?.reader : null;
    warning.hidden = !location.hash || (index >= 0 && root.lang === lang && mode === view && extra === undefined);
    warning.textContent = warning.hidden ? "" : root.dataset.invalid;
    for (const item of all) item.hidden = item !== root;
    if (current && !["plan", "presentation"].includes(current.mode)) previousMode = current.mode;
    current = {root, slides, mode, stage, reader};
    document.documentElement.lang = root.lang;
    document.documentElement.dir = root.dir;
    document.title = root.querySelector("h1").textContent;
    root.dataset.mode = mode;
    const select = root.querySelector("select");
    if (select) select.value = root.lang;
    position(index < 0 ? slides.indexOf(fallback) : index, true);
    history.replaceState(reader ? {reader} : null, "", fragment(root.lang, mode, id));
    presentationTools();
    stage.scrollTop = 0;
    if (mode === "support") {
      const top = current.slide.getBoundingClientRect().top - slides[0].getBoundingClientRect().top;
      stage.scrollTop = top + (scroll ?? 0);
      automaticScroll = stage.scrollTop;
    } else if (scroll !== null) {
      stage.scrollTop = scroll;
    } else if (mode === "plan") {
      root.querySelector(".row[aria-current]").scrollIntoView({block: "nearest"});
    }
  }

  function go(hash, reader = current.reader) {
    if (location.hash !== hash) history.pushState(reader ? {reader} : null, "", hash);
    draw();
  }

  function togglePresentation() {
    const {root, mode, id} = current;
    if (mode === "presentation") go(fragment(root.lang, returnMode(), id), null);
    else go(fragment(root.lang, "presentation", id), {mode, lang: root.lang, id, scroll: offset()});
    current.stage.focus({preventScroll: true});
  }

  function move(index) {
    const {root, mode, slides} = current;
    if (Number.isInteger(index) && slides[index]) {
      go(fragment(root.lang, mode, slides[index].dataset.key));
    } else number().value = current.index + 1;
  }

  function horizontal(right) {
    const forward = right !== (current.root.dir === "rtl");
    move(current.index + (forward ? 1 : -1));
  }

  let touch;
  document.addEventListener("touchstart", event => {
    touch = null;
    if (current.mode !== "presentation" || event.touches.length !== 1 ||
        !event.target.closest(".slide") || event.target.closest("a, pre, table") ||
        window.visualViewport?.scale > 1) return;
    touch = {point: event.touches[0], time: event.timeStamp};
  }, {passive: true});
  document.addEventListener("touchcancel", () => { touch = null; });
  document.addEventListener("touchend", event => {
    const start = touch;
    touch = null;
    if (!start || current.mode !== "presentation" || event.timeStamp - start.time > 600) return;
    const end = event.changedTouches[0];
    const dx = end.clientX - start.point.clientX;
    const dy = end.clientY - start.point.clientY;
    if (Math.abs(dx) > Math.max(48, Math.abs(dy) * 1.6)) horizontal(dx < 0);
  }, {passive: true});
  document.addEventListener("load", ({target}) => {
    if (target.matches?.("img") && current.slide.contains(target)) fitSlide();
  }, true);
  document.addEventListener("click", event => {
    const step = event.target.closest("[data-step]");
    const link = event.target.closest('a[href^="#"]');
    if (step) move(current.index + Number(step.dataset.step));
    if (event.target.closest(".present")) togglePresentation();
    if (event.target.closest(".help")) current.root.querySelector(".shortcuts").showModal();
    if (event.target.closest(".dismiss")) event.target.closest("dialog").close();
    if (link && !link.target && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      go(link.hash);
    }
  });
  document.addEventListener("change", ({target}) => {
    if (target.matches("select")) go(fragment(target.value, current.mode, current.id));
    if (target === number()) move(target.valueAsNumber - 1);
  });
  document.addEventListener("keydown", event => {
    if (event.ctrlKey || event.metaKey || event.isComposing) return;
    const {root, mode, id, slides, index} = current;
    const key = event.key;
    const exports = root.querySelector(".exports[open]");
    if (exports) {
      if (key === "Escape") {
        exports.close();
        event.preventDefault();
      }
      return;
    }
    const help = root.querySelector(".shortcuts");
    if (help.open) {
      if (key === "Escape" || key === "?") {
        help.close();
        event.preventDefault();
      }
      return;
    }
    if (key === "?" && !event.target.matches("input,select,textarea")) {
      help.showModal();
      event.preventDefault();
      return;
    }
    if (event.shiftKey) return;
    if (event.target === number() && ["Enter", "Escape"].includes(key)) {
      if (key === "Escape") number().value = index + 1;
      number().blur();
      event.preventDefault();
      return;
    }
    if (event.altKey && (key.toLowerCase() === "p" || event.code === "KeyP")) {
      if (!event.repeat) togglePresentation();
    } else if (event.altKey && (key.toLowerCase() === "l" || event.code === "KeyL")) {
      const all = editions();
      const next = all[(all.indexOf(root) + 1) % all.length];
      go(fragment(next.lang, mode, id));
    } else if (!event.altKey && key === "Escape" && mode === "presentation") {
      togglePresentation();
    } else if (event.altKey || event.target.matches("input,select,textarea")) return;
    else if (key === "Escape" && mode === "plan") {
      go(fragment(root.lang, previousMode, id));
    } else if (key === "Home") move(0);
    else if (key === "End") move(slides.length - 1);
    else if (["ArrowLeft", "ArrowRight"].includes(key)) horizontal(key === "ArrowRight");
    else if (key.toLowerCase() === "f" && document.fullscreenEnabled) {
      if (document.fullscreenElement) document.exitFullscreen();
      else document.documentElement.requestFullscreen().catch(() => {});
    } else return;
    event.preventDefault();
  });
  document.addEventListener("scroll", ({target}) => {
    const {stage, slides, mode, root, index} = current;
    if (target !== stage || mode !== "support" || document.activeElement === number()) return;
    const automatic = stage.scrollTop === automaticScroll;
    automaticScroll = null;
    if (automatic) return;
    const top = stage.getBoundingClientRect().top + 64;
    const atEnd = stage.scrollHeight > stage.clientHeight && stage.scrollTop + stage.clientHeight >= stage.scrollHeight - 1;
    const next = atEnd ? slides.length - 1 :
      Math.max(0, slides.findLastIndex(el => el.getBoundingClientRect().top <= top));
    if (next !== index) {
      position(next);
      history.replaceState(null, "", fragment(root.lang, mode, current.id));
    }
  }, true);
  window.addEventListener("hashchange", () => draw());
  document.documentElement.classList.add("enhanced");
  draw();
  return {state: () => current, draw, offset, move};
})();
