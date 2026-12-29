// Même mise en page pour la présentation locale et l’écran du public.
function fitCard(stage, card) {
  if (!stage.clientHeight) return;
  const blocks = [stage, ...card.querySelectorAll("pre, table")];
  const size = px => card.style.setProperty("--presentation-size", px + "px");
  const fits = () => stage.scrollHeight <= stage.clientHeight && blocks.every(el => el.scrollWidth <= el.clientWidth);
  // Garder les diapos très longues lisibles et défilables.
  let min = 16;
  let max = Math.max(min, Math.floor(Math.min(72, stage.clientWidth / 18, stage.clientHeight / 8)));
  while (min < max) {
    const middle = Math.ceil((min + max) / 2);
    size(middle);
    if (fits()) min = middle;
    else max = middle - 1;
  }
  size(min);
}
