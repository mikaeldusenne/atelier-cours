(() => {
  const pages = () => document.getElementById("pages");
  const revision = () => pages().dataset.revision;
  const busy = () => document.activeElement.matches("input") || document.querySelector("#pages dialog[open]");

  async function refresh() {
    try {
      const response = await fetch("etat", {cache: "no-store"});
      if (!response.ok) throw Error();
      const latest = await response.json();
      if (latest.version !== revision()) {
        if (busy()) return;
        const next = await fetch("./", {cache: "no-store"});
        if (!next.ok) throw Error();
        const doc = new DOMParser().parseFromString(await next.text(), "text/html");
        const fresh = doc.getElementById("pages");
        if (!fresh) throw Error();
        if (busy()) return;
        const scroll = lecteur.offset();
        for (const details of pages().querySelectorAll("details[open]")) {
          const pair = details.closest(".pair");
          const nextPair = doc.getElementById(pair.id);
          const zone = details.closest("[data-zone]")?.dataset.zone;
          const selector = zone ? `[data-zone="${zone}"] details` : ":scope > details";
          const index = [...pair.querySelectorAll(selector)].indexOf(details);
          const replacement = nextPair?.querySelectorAll(selector)[index];
          if (replacement && replacement.querySelector("summary").textContent ===
              details.querySelector("summary").textContent) replacement.open = true;
        }
        pages().replaceWith(fresh);
        lecteur.draw(scroll);
      }
      document.dispatchEvent(new CustomEvent("suivi", {detail: latest}));
    } catch {
      document.dispatchEvent(new CustomEvent("suivi"));
    } finally {
      setTimeout(refresh, 1000);
    }
  }

  refresh();
})();
