// Lay out the public slide fragments once, on a fixed 16:9 canvas. Browser print
// keeps the HTML links. PowerPoint gets editable paragraphs, tables and images.
(() => {
  const script = document.currentScript?.src;
  const css = `
    * { box-sizing: border-box }
    @page { size: 1280px 720px; margin: 0 }
    body { margin: 0 }
    .sheet {
      contain: layout; display: flex; flex-direction: column; width: 1280px; height: 720px;
      padding: 34px 60px; color: #192f40; background: white; font: 24px/1.35 Arial, sans-serif;
      print-color-adjust: exact; -webkit-print-color-adjust: exact; break-after: page;
    }
    .sheet:last-child { break-after: auto }
    header {
      display: flex; flex: none; justify-content: space-between; gap: 1em;
      padding-bottom: 12px; border-bottom: 2px solid #acd9d3; margin-bottom: 14px;
      color: #0e6b64; font-size: 17px; font-weight: 700;
    }
    header bdi { color: #476675; white-space: nowrap }
    article { margin: auto 0; overflow-wrap: anywhere; min-width: 0; flex: none }
    h1, h2, h3, h4, h5, h6 { font-size: 1.17em; line-height: 1.16; color: #113d55; margin: .4em 0 }
    h1, h2 { font-size: 1.55em; margin: 0 0 .53em; text-wrap: balance }
    .recap h2 { text-align: center }
    .divider h2 { font-size: 2.8em; text-align: center }
    .closing { text-align: center }
    .flow p { direction: ltr; text-align: center }
    .recap h2 em:first-child { display: block; color: #086d64; font-size: .58em; margin-bottom: .28em; font-style: normal }
    p, pre, ul, ol, table, blockquote, details { margin: .52em 0 }
    ul, ol { padding-inline-start: 1.35em }
    .references > ul { columns: 2; column-gap: 2em }
    .references li { break-inside: avoid }
    li + li { margin-top: .22em }
    a { color: #12579d; text-underline-offset: .15em }
    code { font: .9em/1.15 "Liberation Mono", monospace; unicode-bidi: isolate; direction: ltr }
    pre { line-height: 1.12; white-space: pre-wrap; direction: ltr; text-align: left }
    img { display: block; max-width: 100%; max-height: 12em; width: auto; height: auto; object-fit: contain; margin: auto }
    table code { display: inline-block; max-width: 32ch; overflow-wrap: anywhere }
    table { overflow-wrap: normal; border-collapse: collapse; width: 100%; font-size: .92em; line-height: 1.23 }
    th, td { padding: .32em .52em; border-bottom: 1px solid #bfd2d6; vertical-align: middle; text-align: start }
    th { background: #e2f2ef; color: #0d5550 }
    summary { display: block; font-weight: bold; color: #0e6b64 }
    details, blockquote, .box, .warn, .emphasis, pre {
      background: #f0f6f7; border-radius: .35em; padding: .4em .65em; margin-inline: 0
    }
    .emphasis { text-align: center }
    .request-flow span { color: #0e6b64; font-size: .83em }
    :host([dir=rtl]) :is(p, li, summary) { text-wrap: balance }
    :host([dir=rtl]) :is(p, li) code { white-space: nowrap }
    article :first-child { margin-block-start: 0 }
    article :last-child { margin-block-end: 0 }
  `;

  function sheet(doc, slide, number, deck) {
    const page = doc.createElement("section");
    page.className = "sheet";
    page.id = "page-" + number;
    const body = doc.importNode(slide, true);
    const heading = body.querySelector(".slide-number span, .eyebrow span");
    const header = doc.createElement("header");
    const title = doc.createElement("span");
    title.textContent = heading?.textContent || deck.title;
    const count = doc.createElement("bdi");
    count.dir = "ltr";
    const offset = (deck.firstNumber ?? 1) - 1;
    count.textContent = (offset + number) + " / " + (offset + deck.slides.length);
    header.append(title, count);
    body.querySelectorAll(".slide-number, .eyebrow, nav, script, button, template").forEach(node => node.remove());
    const article = doc.createElement("article");
    article.className = slide.className;
    article.append(...body.childNodes);
    for (const details of article.querySelectorAll("details")) details.open = true;
    for (const label of article.querySelectorAll(".request-flow span, .flow em")) {
      label.prepend(" → ");
      label.append(" → ");
    }
    for (const link of article.querySelectorAll("a[href]")) {
      const href = link.getAttribute("href");
      // about:blank inherits the opener's base URL. A relative href can
      // otherwise embed a private review URL or local file path in a PDF.
      if (href.startsWith("#")) {
        const target = deck.targets.get(href.slice(1));
        link.removeAttribute("href");
        if (!target) continue;
        link.dataset.page = target;
        if (deck.publicURL) link.href = deck.publicURL + href;
        else if (deck.print) {
          const label = doc.createElement("bdi");
          label.dir = "ltr";
          label.textContent = " ↪ " + (offset + target);
          link.after(label);
        }
      } else if (deck.publicURL && href.startsWith("/")) {
        link.href = new URL(href, deck.publicURL).href;
      } else if (!/^(https?:|mailto:)/i.test(href)) link.removeAttribute("href");
    }
    if (!slide.classList.contains("divider")) page.append(header);
    page.append(article);
    return page;
  }

  function fit(page) {
    let low = 1, high = 34;
    while (low < high) {
      const size = Math.ceil((low + high) / 2);
      page.style.fontSize = size + "px";
      const body = page.lastElementChild;
      if (body.offsetTop + body.offsetHeight <= page.clientHeight - 33 && page.scrollWidth <= page.clientWidth) low = size;
      else high = size - 1;
    }
    page.style.fontSize = low + "px";
  }

  async function layout(root, deck) {
    const doc = root.ownerDocument;
    const targets = new Map(deck.slides.map((slide, i) => [slide.id, i + 1]));
    const style = doc.createElement("style");
    style.textContent = css;
    const pages = deck.slides.map((slide, i) => sheet(doc, slide, i + 1, {...deck, targets}));
    root.append(style, ...pages);
    await Promise.all([...root.querySelectorAll("img")].map(image => image.decode()));
    await doc.fonts.ready;
    pages.forEach(fit);
    return pages;
  }

  // Keep the print document independent of the presenter's URL and notes.
  function printWindow() {
    const popup = window.open("", "_blank", "popup");
    if (!popup) throw new DOMException("Print window blocked", "NotAllowedError");
    popup.opener = null;
    try {
      for (const key of Object.keys(popup.sessionStorage)) {
        if (key.startsWith("slides:")) popup.sessionStorage.removeItem(key);
      }
    } catch { /* Storage can be disabled. */ }
    return popup;
  }

  async function print(deck) {
    const popup = printWindow();
    const doc = popup.document;
    doc.title = deck.title;
    doc.documentElement.lang = deck.lang;
    doc.documentElement.dir = deck.dir;
    await layout(doc.body, {...deck, print: true});
    popup.addEventListener("afterprint", () => popup.close(), {once: true});
    popup.focus();
    popup.print();
  }

  const color = rgb => rgb.match(/\d+/g).slice(0, 3)
    .map(n => Number(n).toString(16).padStart(2, "0")).join("");
  const font = style => ({
    fontFace: style.fontFamily.includes("Mono") ? "Courier New" : "Arial",
    fontSize: parseFloat(style.fontSize) * .68,
    color: color(style.color), bold: Number(style.fontWeight) >= 600,
    italic: style.fontStyle === "italic"
  });

  // Match browser line wraps in RTL paragraphs. Impress may otherwise split
  // a hyperlink across opposite edges of the slide when wrapping a field.
  function lineFragments(rtl) {
    if (!rtl) return child => [{text: child.data}];
    const range = document.createRange();
    let bottom = 0;
    return child => {
      let start = 0, newline = false;
      const spans = [];
      for (const word of child.data.matchAll(/\S+/g)) {
        if (/^\p{P}+$/u.test(word[0])) continue;
        range.setStart(child, word.index);
        range.setEnd(child, word.index + 1);
        const box = range.getBoundingClientRect();
        if (bottom && box.top >= bottom) {
          if (word.index) spans.push({text: child.data.slice(start, word.index), newline});
          start = word.index;
          newline = true;
        }
        bottom = box.bottom;
      }
      spans.push({text: child.data.slice(start), newline});
      return spans;
    };
  }

  function runs(node) {
    const parts = [];
    const rtlMode = getComputedStyle(node).direction === "rtl";
    const split = lineFragments(rtlMode);
    function lineBreak() {
      if (parts.length) parts.at(-1).options.breakLine = true;
    }
    function visit(element) {
      if (element.matches("br")) return lineBreak();
      const style = getComputedStyle(element);
      const link = element.closest("a[href], a[data-page]");
      const hyperlink = link?.dataset.page ? {slide: Number(link.dataset.page)} : link && {url: link.href};
      for (const child of element.childNodes) {
        if (child.nodeType === Node.ELEMENT_NODE) {
          if (!child.matches("ul, ol, img")) visit(child);
        } else if (child.nodeType === Node.TEXT_NODE) {
          for (const fragment of split(child)) {
            if (fragment.newline) lineBreak();
            const value = element.closest("pre") ? fragment.text : fragment.text.replace(/[ \n\t]+/g, " ");
            const text = rtlMode && style.direction === "ltr" ? "\u2066" + value + "\u2069" : value;
            if (text.trim() || (parts.length && !parts.at(-1).options.breakLine)) {
              parts.push({text, options: {...font(style), rtlMode, hyperlink}});
            }
          }
        }
      }
      if (style.display === "block" && element !== node) lineBreak();
    }
    visit(node);
    return parts;
  }

  function addSlide(pptx, page) {
    const slide = pptx.addSlide();
    const origin = page.getBoundingClientRect();
    const position = node => {
      const box = node.getBoundingClientRect();
      return {x: (box.x - origin.x) / 96, y: (box.y - origin.y) / 96, w: box.width / 96, h: box.height / 96};
    };
    const types = "header > *, h1, h2, h3, h4, h5, h6, p, pre, table, li, summary, img, .request-flow";
    for (const node of page.querySelectorAll(types)) {
      const style = getComputedStyle(node);
      const rtlMode = style.direction === "rtl";
      const align = ["center", "left", "right"].includes(style.textAlign) ? style.textAlign : rtlMode ? "right" : "left";
      const rect = position(node);
      if (node.matches("img")) {
        if (node.src.startsWith("data:image/")) slide.addImage({data: node.src, altText: node.alt, ...rect});
      } else if (node.matches("table")) {
        const rows = [...node.rows];
        const cells = row => [...row.cells].sort((a, b) => a.offsetLeft - b.offsetLeft);
        slide.addTable(rows.map(row => cells(row).map(cell => ({
          text: runs(cell), options: {fill: {color: cell.matches("th") ? "E2F2EF" : "FFFFFF"}}
        }))), {
          ...rect, ...font(style), autoPage: false, align, valign: "middle",
          colW: cells(rows[0]).map(cell => position(cell).w), rowH: rows.map(row => position(row).h),
          border: {pt: .5, color: "D5E3E5"}, margin: [0, .06, 0, .06]
        });
      } else if (!node.closest("td, th") && !node.matches("li p")) {
        const text = runs(node);
        if (!text.some(part => part.text.trim())) continue;
        const childList = node.querySelector(":scope > ul, :scope > ol");
        if (childList) rect.h = position(childList).y - rect.y;
        if (node.matches("li")) {
          const list = node.parentElement;
          const prefix = list.matches("ol") ? list.start + [...list.children].indexOf(node) + ". " : "• ";
          text.unshift({text: prefix, options: {rtlMode}});
        }
        slide.addText(text, {
          ...rect, ...font(style), rtlMode, align, valign: "middle", fit: "shrink",
          margin: 0, paraSpaceBefore: 0, paraSpaceAfter: 0, isTextBox: true
        });
      }
    }
  }

  async function powerPoint(deck) {
    if (!window.PptxGenJS) {
      // The offline build already embeds this bundle. The web reader loads
      // the local copy only on the first PowerPoint export.
      await new Promise((resolve, reject) => {
        const library = document.createElement("script");
        library.src = new URL("pptxgen.bundle.js", script);
        library.onload = resolve;
        library.onerror = reject;
        document.head.append(library);
      });
    }
    const stage = document.createElement("div");
    stage.style.cssText = "position:fixed;left:-2000px;top:0;width:1280px;pointer-events:none";
    stage.dir = deck.dir;
    stage.lang = deck.lang;
    stage.inert = true;
    document.body.append(stage);
    const pptx = new PptxGenJS();
    pptx.layout = "LAYOUT_WIDE";
    pptx.title = deck.title;
    try {
      const pages = await layout(stage.attachShadow({mode: "open"}), deck);
      for (const page of pages) addSlide(pptx, page);
    } finally {
      stage.remove();
    }
    await pptx.writeFile({fileName: deck.title + " - " + deck.lang + ".pptx", compression: true});
  }

  Object.assign(window.SlideTools ??= {}, {printWindow, export: (format, deck) =>
    format === "pdf" ? print(deck) : powerPoint(deck)});
})();
