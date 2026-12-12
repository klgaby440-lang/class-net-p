(() => {
  "use strict";
  const standalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  let deferredPrompt = null;
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Installer l’application";
  button.setAttribute("aria-label", "Installer cette application sur l’appareil");
  button.hidden = true;
  button.style.cssText = [
    "position:fixed", "right:16px", "bottom:calc(env(safe-area-inset-bottom, 0px) + 86px)",
    "z-index:100000", "border:1px solid rgba(255,255,255,.22)", "border-radius:999px",
    "padding:12px 17px", "background:#24345f", "color:#fff", "font:700 13px/1.2 system-ui,sans-serif",
    "box-shadow:0 8px 24px rgba(0,0,0,.26)", "cursor:pointer"
  ].join(";");
  if (document.body) document.body.appendChild(button);
  else document.addEventListener("DOMContentLoaded", () => document.body.appendChild(button), { once: true });

  let iosHint = null;
  function showIOSHint() {
    if (iosHint) { iosHint.hidden = false; return; }
    iosHint = document.createElement("div");
    iosHint.setAttribute("role", "status");
    iosHint.style.cssText = "position:fixed;right:16px;bottom:calc(env(safe-area-inset-bottom, 0px) + 140px);z-index:100001;max-width:min(330px,calc(100vw - 32px));padding:14px 16px;border-radius:14px;background:#fff;color:#172033;box-shadow:0 10px 35px rgba(0,0,0,.3);font:500 13px/1.5 system-ui,sans-serif";
    iosHint.textContent = "Dans Safari, touchez Partager, puis « Sur l’écran d’accueil » pour installer l’application.";
    document.body.appendChild(iosHint);
  }
  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    deferredPrompt = event;
    if (!standalone) button.hidden = false;
  });
  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    button.hidden = true;
    if (iosHint) iosHint.hidden = true;
  });
  button.addEventListener("click", async () => {
    if (deferredPrompt) {
      deferredPrompt.prompt();
      await deferredPrompt.userChoice.catch(() => null);
      deferredPrompt = null;
      button.hidden = true;
    } else if (isIOS && !standalone) {
      showIOSHint();
    }
  });
  if (isIOS && !standalone) button.hidden = false;
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      const base = new URL("./", window.location.href);
      navigator.serviceWorker.register(new URL("sw.js", base), { scope: base.pathname })
        .catch(error => console.warn("PWA ClassInk : enregistrement hors service.", error));
    }, { once: true });
  }
})();
