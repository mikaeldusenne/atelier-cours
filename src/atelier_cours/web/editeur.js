(() => {
  function edit() {
    const {root, id, slide} = lecteur.state();
    const dialog = root.querySelector(".edit-template").content.firstElementChild.cloneNode(true);
    const get = selector => dialog.querySelector(selector);
    const input = get("textarea");
    const save = get(".save");
    const reload = get(".reload");
    const status = get(".edit-actions span");
    const ui = dialog.dataset;
    const target = {id, langue: root.lang};
    let version = document.getElementById("pages").dataset.revision;
    let original = "";
    let digest;
    let timer;
    let serial = 0;
    let saving = false;
    let invalid = false;

    const dirty = () => input.value !== original;
    const discard = () => !dirty() || window.confirm(ui.discard);
    function controls() {
      input.readOnly = saving || !digest;
      save.disabled = saving || invalid || !dirty() || !reload.hidden;
    }
    function notify(message, error = false) {
      if (status.textContent !== message) status.textContent = message;
      status.classList.toggle("error", error);
      ui.dirty = String(dirty());
      document.dispatchEvent(new Event("edition"));
    }

    async function request(action) {
      clearTimeout(timer);
      const ticket = ++serial;
      const source = input.value;
      saving = action === "enregistrer";
      if (saving || action === "lire" && !reload.hidden) input.focus({preventScroll: true});
      controls();
      try {
        const response = await fetch("edition", {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify(action === "lire" ? {...target, action} : {...target, action, source, empreinte: digest})
        });
        const result = await response.json();
        if (ticket !== serial || !dialog.open) return;
        invalid = response.status === 422 || response.status === 413;
        if (!response.ok) {
          reload.hidden = response.status !== 409 && action !== "lire";
          notify(response.status === 409 ? ui.conflict : result.erreur || ui.off, true);
          return;
        }
        if (action === "lire") {
          if (input.value !== result.source) input.value = result.source;
          reload.hidden = true;
        }
        if (action !== "apercu") {
          digest = result.empreinte;
          original = input.value;
        }
        get(".slide").className = ("slide " + result.styles).trim();
        for (const body of dialog.querySelectorAll("[data-zone]")) {
          const title = document.createElement("h2");
          title.innerHTML = body.dataset.zone === "support" ? result.titre_support : result.titre;
          body.innerHTML = result[body.dataset.zone];
          body.prepend(title);
        }
        notify(saving ? ui.saved : dirty() ? ui.draft : "");
      } catch {
        if (ticket === serial) {
          reload.hidden = action !== "lire";
          notify(ui.off, true);
        }
      } finally {
        if (ticket === serial) {
          saving = false;
          controls();
        }
      }
    }

    // La revue peut se recharger en arrière-plan sans remplacer la saisie.
    function follow({detail}) {
      if (!detail || detail.version === version || saving) return;
      version = detail.version;
      request(dirty() ? "apercu" : "lire");
    }
    function warn(event) {
      if (dirty()) {
        event.preventDefault();
        event.returnValue = true;
      }
    }
    function close() {
      if (saving || !discard()) return;
      clearTimeout(timer);
      document.removeEventListener("suivi", follow);
      document.removeEventListener("keydown", keyboard, true);
      window.removeEventListener("beforeunload", warn);
      dialog.close();
      dialog.remove();
      document.dispatchEvent(new Event("edition"));
    }

    input.addEventListener("input", () => {
      ++serial;
      clearTimeout(timer);
      invalid = false;
      controls();
      if (!reload.hidden) {
        notify(status.textContent, true);
        return;
      }
      notify(dirty() ? ui.draft : "");
      timer = setTimeout(() => request("apercu"), 200);
    });
    save.onclick = () => request("enregistrer");
    reload.onclick = () => { if (discard()) request("lire"); };
    get(".exit").onclick = close;
    dialog.oncancel = event => { event.preventDefault(); close(); };
    // Un bouton désactivé peut rendre le focus à la page derrière le dialogue.
    function keyboard(event) {
      event.stopPropagation();
      if ((event.ctrlKey || event.metaKey) && (event.key.toLowerCase() === "s" || event.code === "KeyS")) {
        event.preventDefault();
        if (!save.disabled) save.click();
      }
    }
    get(".preview").onclick = event => {
      if (event.target.closest("a")) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    ui.key = id;
    get(".edit-bar code").textContent = root.lang + ".md · #" + id;
    get(".num").textContent = slide.querySelector(".num").textContent;
    if (/Mac/.test(navigator.platform)) get("kbd").textContent = "⌘ S";
    dialog.append(root.querySelector(".review").cloneNode(true));
    get(".edit").remove();
    document.body.append(dialog);
    dialog.showModal();
    input.focus();
    document.addEventListener("suivi", follow);
    document.addEventListener("keydown", keyboard, true);
    window.addEventListener("beforeunload", warn);
    request("lire");
  }
  document.addEventListener("click", event => {
    if (event.target.closest(".edit")) edit();
  });
})();
