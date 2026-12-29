// Même mise en page pour la présentation locale et l’écran du public.
function fitCard(stage, card) {
  if (!stage.clientHeight) return;
  const blocks = [stage, ...card.querySelectorAll("pre, table")];
  const size = px => card.style.setProperty("--presentation-size", px + "px");
  const fits = () => stage.scrollHeight <= stage.clientHeight && blocks.every(el => el.scrollWidth <= el.clientWidth);
  // Garder les diapos très longues lisibles et défilables.
  let min = document.body.classList.contains("audience") ? 1 : 16;
  card.style.removeProperty("--presentation-size");
  let max = parseFloat(getComputedStyle(card).fontSize);
  if (fits()) return;
  while (max - min > .5) {
    const middle = (min + max) / 2;
    size(middle);
    if (fits()) min = middle;
    else max = middle;
  }
  size(min);
}
