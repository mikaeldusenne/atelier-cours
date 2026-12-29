// Cette fenêtre ne dispose que des diapos et de leur position publique.
const lecteur = (() => {
  let current;
  const fit = () => {
    if (current) fitCard(current.closest(".stage"), current.querySelector(".slide"));
  };
  const resize = new ResizeObserver(fit);

  function show({lang, id, open = []}) {
    const editions = [...document.querySelectorAll(".edition")];
    const root = editions.find(item => item.lang === lang);
    const slide = root && [...root.querySelectorAll(".pair")].find(item => item.dataset.key === id);
    if (!slide) return; // La nouvelle édition peut encore être en cours de chargement.
    if (slide !== current) {
      for (const edition of editions) edition.hidden = edition !== root;
      document.documentElement.lang = root.lang;
      document.documentElement.dir = root.dir;
      document.title = root.dataset.title;
      current?.classList.remove("active");
      current = slide;
      current.classList.add("active");
      const stage = current.closest(".stage");
      stage.scrollTop = 0;
      resize.disconnect();
      resize.observe(stage);
    }
    slide.querySelectorAll("details").forEach((details, i) => { details.open = open.includes(i); });
    fit();
  }

  document.documentElement.classList.add("enhanced");
  document.addEventListener("click", event => {
    if (event.target.closest("a, summary")) event.preventDefault();
  });
  document.addEventListener("load", ({target}) => {
    if (target.matches?.("img") && current?.contains(target)) fit();
  }, true);
  const audience = SlideTools.screen(show);
  function draw() {
    for (const link of document.querySelectorAll('.slide a[href^="#"]')) link.removeAttribute("href");
    if (location.hash) audience.refresh();
    else show({lang: document.querySelector(".edition").lang, id: document.querySelector(".pair").dataset.key});
  }
  draw();
  return {draw, offset: () => 0};
})();
