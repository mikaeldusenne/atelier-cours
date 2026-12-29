(() => {
  const key = "atelier:" + document.body.dataset.course;
  const title = root => root.querySelector("h1").textContent;
  const slides = root => [...root.querySelectorAll(".pair")];

  // Les sorties partent des seules sections autorisées, jamais d’une copie du lecteur privé.
  function content(pair, selector, linked = false) {
    const source = pair.querySelector(selector);
    const section = document.createElement("section");
    section.className = source.className;
    for (const child of source.querySelectorAll(":scope > .eyebrow, :scope > .body")) {
      section.append(child.cloneNode(true));
    }
    if (linked) section.id = source.id;
    for (const link of section.querySelectorAll("a[href]")) {
      if (link.dataset.publicHref) link.setAttribute("href", link.dataset.publicHref);
      const href = link.getAttribute("href");
      if (linked && href.startsWith("#")) link.setAttribute("href", href.replace(/\/[^/]+\//, "/diapo/"));
      else if (!/^https?:\/\//i.test(href)) link.removeAttribute("href");
    }
    return section;
  }

  function edition(source, handout) {
    const root = document.createElement("section");
    root.className = "edition";
    root.lang = source.lang;
    root.dir = source.dir;
    root.dataset.title = title(source);
    if (handout) root.append(source.querySelector("h1").cloneNode(true));
    else {
      root.hidden = true;
      root.dataset.mode = "presentation";
    }
    const stage = document.createElement("main");
    stage.className = "stage";
    for (const item of slides(source)) {
      const pair = document.createElement("article");
      pair.className = "pair";
      pair.dataset.key = item.dataset.key;
      pair.append(content(item, ".slide"));
      if (handout) pair.append(content(item, ".handout"));
      stage.append(pair);
    }
    root.append(stage);
    return root;
  }

  function publicHead(doc) {
    doc.title = document.title;
    doc.documentElement.lang = document.documentElement.lang;
    doc.documentElement.dir = document.documentElement.dir;
    for (const item of document.querySelectorAll("head meta, #theme")) doc.head.append(item.cloneNode(true));
  }

  function localScreen() {
    const doc = document.implementation.createHTMLDocument();
    publicHead(doc);
    doc.body.className = "audience";
    for (const source of document.querySelectorAll(".edition")) doc.body.append(edition(source, false));
    for (const name of ["presenter", "fit", "audience"]) {
      const script = doc.createElement("script");
      script.textContent = document.getElementById(name).textContent;
      doc.body.append(script);
    }
    const html = "<!doctype html>" + doc.documentElement.outerHTML;
    return URL.createObjectURL(new Blob([html], {type: "text/html;charset=utf-8"}));
  }

  // L’impression du support doit aussi exclure l’adresse privée des en-têtes.
  async function printCourse(root) {
    const popup = SlideTools.printWindow();
    const doc = popup.document;
    publicHead(doc);
    doc.documentElement.classList.add("enhanced");
    doc.body.append(edition(root, true));
    doc.querySelectorAll("details").forEach(item => item.open = true);
    popup.addEventListener("afterprint", () => popup.close(), {once: true});
    await Promise.all([...doc.images].map(image => image.decode()));
    popup.focus();
    popup.print();
  }

  // En impression directe, Firefox résout aussi les fragments contre l’adresse privée.
  window.addEventListener("beforeprint", () => {
    const links = [...document.querySelectorAll('a[href^="#"]')].map(link => [link, link.hash]);
    for (const [link] of links) link.removeAttribute("href");
    window.addEventListener("afterprint", () => {
      for (const [link, hash] of links) {
        if (!link.hasAttribute("href")) link.setAttribute("href", hash);
      }
    }, {once: true});
  });

  async function download(button) {
    const {root, slides} = lecteur.state();
    const dialog = button.closest("dialog");
    const warning = dialog.querySelector(".warning");
    const format = button.dataset.export;
    warning.hidden = true;
    button.disabled = true;
    try {
      if (format === "print") await printCourse(root);
      else await SlideTools.export(format, {
        title: title(root), lang: root.lang, dir: root.dir,
        firstNumber: Number(root.querySelector(".counter input").min),
        slides: slides.map(pair => content(pair, ".slide", true))
      });
      dialog.close();
    } catch (error) {
      warning.textContent = error.name === "NotAllowedError" ? warning.dataset.blocked : warning.dataset.error;
      warning.hidden = false;
    } finally {
      button.disabled = false;
    }
  }

  function read() {
    const {root, id, slide} = lecteur.state();
    const details = [...slide.querySelectorAll(".slide details")];
    return {lang: root.lang, id, open: details.flatMap((item, index) => item.open ? [index] : [])};
  }

  const originalNotes = new Map();
  let state = "closed";
  function update() {
    const {root, slide, id, mode} = lecteur.state();
    const button = root.querySelector(".project");
    const live = state === "live";
    const label = live ? button.dataset.stop : state === "starting" ? button.dataset.wait : button.dataset.start;
    button.querySelector("span").textContent = label;
    button.setAttribute("aria-label", label);
    button.title = live ? label : button.dataset.hint;
    button.setAttribute("aria-pressed", String(live));
    root.querySelector(".blocked").hidden = state !== "blocked";
    const note = slide.querySelector(":scope > details");
    if (live && note && !originalNotes.has(slide.id)) {
      originalNotes.set(slide.id, note.open);
      note.open = true;
    }
    const personal = root.querySelector(".personal");
    if (personal) {
      personal.hidden = !live || !["duo", "diapo"].includes(mode);
      if (!personal.hidden) {
        slide.append(personal);
        SlideTools.notes(key, id, personal.querySelector("textarea"));
      }
    }
  }

  function status(next) {
    state = next;
    document.body.classList.toggle("presenting", state === "live");
    if (state === "live") {
      const {root, mode} = lecteur.state();
      if (mode !== "duo") root.querySelector('.tabs [data-go="duo"]').click();
    } else {
      for (const [id, open] of originalNotes) {
        const note = document.getElementById(id)?.querySelector(":scope > details");
        if (note) note.open = open;
      }
      originalNotes.clear();
    }
    update();
  }

  const presenter = SlideTools.presenter({
    key, read, status, move: step => lecteur.move(lecteur.state().index + step)
  });
  document.addEventListener("position", () => {
    update();
    presenter.sync();
  });
  document.addEventListener("toggle", ({target}) => {
    if (target.closest(".slide details")) presenter.sync();
  }, true);
  document.addEventListener("click", event => {
    const project = event.target.closest(".project");
    if (project) {
      if (presenter.active) presenter.stop();
      else presenter.start(project.dataset.url || localScreen());
    }
    if (event.target.closest(".export")) {
      const dialog = lecteur.state().root.querySelector(".exports");
      dialog.querySelector(".warning").hidden = true;
      dialog.showModal();
    }
    const button = event.target.closest("[data-export]");
    if (button) download(button);
  });
})();
