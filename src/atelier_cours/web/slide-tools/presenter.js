// Synchronise two windows, never their documents. Only public slide coordinates
// cross the channel. The presenter owns navigation, including remote key presses.
(() => {
  const token = () => [...crypto.getRandomValues(new Uint8Array(16))]
    .map(byte => byte.toString(16).padStart(2, "0")).join("");
  const channel = id => new BroadcastChannel("slides:" + id);

  function presenter({key, read, move, status}) {
    const storageKey = "slides:presenter:" + key;
    let port, timer, popup, fileURL, state = "closed";
    function report(next) {
      if (state !== next) {
        state = next;
        status(next);
      }
    }
    function sync() {
      if (!port) return;
      const {lang, id, open = []} = read();
      port.postMessage({lang, id, open});
    }
    function finish(next = "closed") {
      clearTimeout(timer);
      removeEventListener("message", connectFile);
      port?.close();
      port = null;
      if (fileURL) URL.revokeObjectURL(fileURL.split("#")[0]);
      fileURL = popup = null;
      try { sessionStorage.removeItem(storageKey); } catch { /* Optional. */ }
      report(next);
    }
    function stop() {
      port?.postMessage("stop");
      finish();
    }
    function receive({data}) {
      if (data === "ready") sync();
      if (data === "shown") {
        clearTimeout(timer);
        report("live");
      }
      if (data === 1 || data === -1) move(data);
      // A refreshed screen will ask for its position again.
      if (data === "closing") {
        clearTimeout(timer);
        timer = setTimeout(finish, 2000);
      }
    }
    function connectFile(event) {
      if (event.source !== popup || event.data !== fileURL || !event.ports[0]) return;
      removeEventListener("message", connectFile);
      port = event.ports[0];
      port.onmessage = receive;
      sync();
    }
    function connect(id, resumed = false) {
      report("starting");
      timer = setTimeout(() => finish(resumed ? "closed" : "blocked"), 6500);
      if (location.protocol !== "file:") {
        port = channel(id);
        port.onmessage = receive;
        try { sessionStorage.setItem(storageKey, id); } catch { /* Live sync still works. */ }
      }
    }
    function start(url) {
      const target = new URL(url, location.href);
      const local = location.protocol === "file:";
      if (local ? target.protocol !== "blob:" || target.origin !== "null" : target.origin !== location.origin) {
        throw new Error("Expected a same-origin screen or a local slide blob");
      }
      if (state !== "closed") stop();
      target.hash = token();
      if (target.protocol === "blob:") fileURL = target.href;
      connect(target.hash.slice(1));
      if (port) {
        window.open(target, "_blank", "popup,noopener,noreferrer");
      } else {
        // file: origins can be opaque. Only connect to the generated public blob.
        addEventListener("message", connectFile);
        popup = window.open(target, "_blank", "popup");
        if (!popup) finish("blocked");
      }
    }
    function resume() {
      let id;
      try { id = sessionStorage.getItem(storageKey); } catch { return; }
      if (id && !port) {
        connect(id, true);
        sync();
      }
    }
    addEventListener("pagehide", () => {
      clearTimeout(timer);
      port?.close();
      port = null;
    });
    addEventListener("pageshow", resume);
    queueMicrotask(resume);
    return {start, stop, sync, get active() { return state === "live" || state === "starting"; }};
  }

  function screen(show) {
    const id = location.hash.slice(1);
    let last, port;
    const refresh = () => { if (last) show(last); };
    function init() {
      if (!/^[\da-f]{32}$/.test(id)) return;
      if (location.protocol === "blob:" && window.opener) {
        const {port1, port2} = new MessageChannel();
        window.opener.postMessage(location.href, "*", [port2]);
        window.opener = null;
        port = port1;
      } else port = channel(id);
      port.onmessage = ({data}) => {
        if (data === "stop") {
          document.body.replaceChildren();
          window.close();
        } else if (data?.lang && data.id) {
          last = data;
          refresh();
          port.postMessage("shown");
        }
      };
      port.postMessage("ready");
    }
    addEventListener("pagehide", () => {
      port?.postMessage("closing");
      port?.close();
    });
    addEventListener("pageshow", e => { if (e.persisted) init(); });
    const fullscreen = () => {
      if (document.fullscreenElement) document.exitFullscreen();
      else document.documentElement.requestFullscreen?.().catch(() => {});
    };
    addEventListener("dblclick", fullscreen);
    addEventListener("keydown", event => {
      if (event.ctrlKey || event.metaKey || event.altKey || event.isComposing) return;
      const forward = document.dir === "rtl" ? -1 : 1;
      const step = {ArrowRight: forward, ArrowLeft: -forward, PageUp: -1, PageDown: 1, " ": 1}[event.key];
      if (step) port?.postMessage(step);
      else if (event.code === "KeyF" && !event.repeat) fullscreen();
      else return;
      event.preventDefault();
    });
    init();
    return {refresh};
  }

  // Personal prompts belong to this tab, never to the course or projection.
  const prompts = new Map();
  function notes(key, id, textarea) {
    const name = "slides:notes:" + key + ":" + id;
    const saved = () => {
      try { return sessionStorage.getItem(name); } catch { return ""; }
    };
    textarea.value = prompts.get(name) ?? saved() ?? "";
    textarea.oninput = () => {
      prompts.set(name, textarea.value);
      try {
        if (textarea.value) sessionStorage.setItem(name, textarea.value);
        else sessionStorage.removeItem(name);
      } catch { /* Local files may lack storage. */ }
    };
  }

  Object.assign(window.SlideTools ??= {}, {presenter, screen, notes});
})();
