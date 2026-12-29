(() => {
  const editor = () => document.querySelector(".editor[open]");
  const panel = () => (editor() || lecteur.state().root).querySelector(".review");
  const revision = () => document.getElementById("pages").dataset.revision;
  let latest = null;

  function status() {
    const bar = panel();
    const label = bar.querySelector(".status");
    label.classList.toggle("error", Boolean(!latest || latest.erreur));
    const time = latest && new Date(latest.rendu * 1000).toLocaleTimeString();
    label.textContent = latest ? [time, latest.erreur].filter(Boolean).join(" · ") : bar.dataset.off;
  }

  document.addEventListener("suivi", ({detail}) => { latest = detail; status(); });
  document.addEventListener("position", status);
  document.addEventListener("toggle", ({target}) => {
    if (target.open && target.matches("details") && target.contains(document.activeElement)) {
      target.scrollIntoView({block: "nearest"});
    }
  }, true);
  if (!panel().querySelector(".share")) return;

  // Le navigateur ne consulte la sélection qu’après un clic explicite.
  let enabled = false;
  let owner = "";
  let message = "";
  let pending = false;
  let changed = false;
  let timer;

  function display() {
    const bar = panel();
    const button = bar.querySelector(".share");
    button.textContent = enabled ? button.dataset.stop : button.dataset.start;
    button.setAttribute("aria-pressed", String(enabled));
    bar.querySelector(".sent").textContent = bar.dataset[message] || "";
  }

  function pointer() {
    const {root, mode, id, stage} = lecteur.state();
    const dialog = editor();
    const position = dialog
      ? {langue: dialog.lang, volet: "edition", id: dialog.dataset.key, brouillon: dialog.dataset.dirty === "true"}
      : {langue: root.lang, volet: mode, id};
    const selected = (zone, value, key = position.id) => {
      const text = [...value.trim()];
      return text.length ? {...position, id: key,
        selection: {zone, texte: text.slice(0, 2000).join(""), tronquee: text.length > 2000}} : position;
    };
    const source = dialog?.querySelector("textarea");
    const selection = document.getSelection();
    const pane = dialog?.querySelector(".preview") || stage;
    if (selection?.rangeCount !== 1 || selection.isCollapsed || !pane.contains(selection.anchorNode)) {
      return source && source === document.activeElement
        ? selected("markdown", source.value.slice(source.selectionStart, source.selectionEnd))
        : position;
    }
    const range = selection.getRangeAt(0);
    const zone = node => (node?.nodeType === 1 ? node : node?.parentElement)?.closest("[data-zone]");
    const start = zone(range.startContainer);
    if (!start || start !== zone(range.endContainer)) return position;
    const rect = range.getBoundingClientRect();
    const viewport = pane.getBoundingClientRect();
    if (rect.bottom <= viewport.top || rect.top >= viewport.bottom) return position;
    return selected(start.dataset.zone, range.toString(), start.closest("[data-key]").dataset.key);
  }

  function post(payload) {
    return fetch("repere", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload), keepalive: true});
  }

  async function send() {
    if (pending) {
      changed = true;
      return;
    }
    if (!enabled && !owner) return;
    pending = true;
    const data = enabled ? pointer() : {};
    const action = !enabled ? "arreter" : owner ? "suivre" : "activer";
    try {
      const response = await post({action, session: owner, version: revision(), ...data});
      if (response.status === 403) {
        owner = "";
        enabled = false;
        message = action === "arreter" ? "" : "lost";
      } else if (response.status === 409) {
        // Le prochain rendu renverra la position avec la nouvelle version.
        message = "";
      } else if (response.ok) {
        owner = (await response.json()).session || "";
        message = !owner ? "" : data.selection ? "selection" : "position";
      } else throw Error();
    } catch {
      message = enabled ? "lost" : "erase";
      if (!owner) enabled = false;
    } finally {
      pending = false;
      display();
      if (changed) {
        changed = false;
        send();
      }
    }
  }

  function schedule() {
    clearTimeout(timer);
    if (enabled) timer = setTimeout(send, 160);
  }

  document.addEventListener("click", event => {
    if (!event.target.closest(".share")) return;
    enabled = !enabled;
    clearTimeout(timer);
    message = enabled ? "" : "erase";
    display();
    send();
  });
  document.addEventListener("selectionchange", schedule);
  document.addEventListener("pointerup", schedule);
  document.addEventListener("select", schedule);
  document.addEventListener("edition", () => { status(); display(); schedule(); });
  document.addEventListener("position", ({detail}) => {
    if (enabled && detail.navigation) {
      document.getSelection()?.removeAllRanges();
      message = "";
    }
    display();
    schedule();
  });
  window.addEventListener("pagehide", () => {
    enabled = false;
    if (owner) post({action: "arreter", session: owner}).catch(() => {});
    owner = message = "";
    display();
  });
  setInterval(() => { if (owner) send(); }, 20000);
  display();
})();
