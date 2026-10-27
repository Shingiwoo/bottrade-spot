(() => {
  "use strict";

  const AUTH_URL = "/private/login";
  let authPromise = null;
  let authResolve = null;
  let dialog = null;

  function ensureDialog() {
    if (dialog) return dialog;

    const style = document.createElement("style");
    style.id = "bs-private-action-auth-style";
    style.textContent = [
      "#bsPrivateActionAuthDialog{width:min(92vw,430px);border:1px solid #42546d;border-radius:12px;background:#111c2b;color:#eef4ff;padding:0;box-shadow:0 24px 70px #000a}",
      "#bsPrivateActionAuthDialog::backdrop{background:#020817b8;backdrop-filter:blur(2px)}",
      ".bs-private-auth-shell{padding:20px;display:grid;gap:14px}",
      ".bs-private-auth-head{display:grid;gap:5px}",
      ".bs-private-auth-head strong{font-size:18px}",
      ".bs-private-auth-head small,.bs-private-auth-note{color:#9eb0c6;line-height:1.45}",
      ".bs-private-auth-label{display:grid;gap:6px;font-size:12px;color:#aebdd0;text-transform:uppercase;letter-spacing:.06em}",
      ".bs-private-auth-label input{box-sizing:border-box;width:100%;padding:11px 12px;border:1px solid #384c65;border-radius:8px;background:#0c1725;color:#f7f9fc;font:inherit;outline:none}",
      ".bs-private-auth-label input:focus{border-color:#5ea8ff;box-shadow:0 0 0 2px #5ea8ff2b}",
      ".bs-private-auth-status{min-height:20px;color:#ff9aa7;font-size:13px}",
      ".bs-private-auth-actions{display:flex;justify-content:flex-end;gap:8px}",
      ".bs-private-auth-actions button{padding:9px 14px;border-radius:8px;border:1px solid #34465c;background:#182536;color:#edf4ff;cursor:pointer}",
      ".bs-private-auth-actions button[type=submit]{background:#2f6fec;border-color:#2f6fec}",
      ".bs-private-auth-actions button:disabled{opacity:.55;cursor:not-allowed}"
    ].join("");
    document.head.appendChild(style);

    dialog = document.createElement("dialog");
    dialog.id = "bsPrivateActionAuthDialog";
    dialog.setAttribute("aria-labelledby", "bsPrivateActionAuthTitle");
    dialog.innerHTML = [
      '<form class="bs-private-auth-shell" id="bsPrivateActionAuthForm">',
      '<div class="bs-private-auth-head">',
      '<strong id="bsPrivateActionAuthTitle">Autorisasi diperlukan</strong>',
      '<small>Aksi perubahan Web UI memerlukan password privat Bottrade.</small>',
      '</div>',
      '<label class="bs-private-auth-label">',
      '<span>Password</span>',
      '<input id="bsPrivateActionAuthPassword" type="password" autocomplete="current-password" required maxlength="1024">',
      '</label>',
      '<div class="bs-private-auth-note">Password tidak disimpan di localStorage/sessionStorage. Server hanya membuat cookie sesi HttpOnly setelah autentikasi berhasil.</div>',
      '<div id="bsPrivateActionAuthStatus" class="bs-private-auth-status" role="status"></div>',
      '<div class="bs-private-auth-actions">',
      '<button id="bsPrivateActionAuthCancel" type="button">Batal</button>',
      '<button id="bsPrivateActionAuthSubmit" type="submit">Masuk &amp; lanjutkan</button>',
      '</div>',
      '</form>'
    ].join("");
    document.body.appendChild(dialog);

    const form = dialog.querySelector("#bsPrivateActionAuthForm");
    const password = dialog.querySelector("#bsPrivateActionAuthPassword");
    const status = dialog.querySelector("#bsPrivateActionAuthStatus");
    const submit = dialog.querySelector("#bsPrivateActionAuthSubmit");

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const value = password.value;
      if (!value) {
        status.textContent = "Password wajib diisi.";
        password.focus();
        return;
      }

      submit.disabled = true;
      status.textContent = "Memeriksa password…";
      try {
        const response = await fetch(AUTH_URL, {
          method: "POST",
          cache: "no-store",
          credentials: "same-origin",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({password: value, next: "/observation"}),
        });
        let payload = {};
        try {
          payload = await response.json();
        } catch (_) {
          payload = {};
        }
        if (!response.ok) {
          if (response.status === 429) {
            status.textContent = "Terlalu banyak percobaan. Coba lagi nanti.";
          } else {
            status.textContent = "Password salah atau autentikasi privat belum siap.";
          }
          password.select();
          return;
        }
        settleAuth(true);
      } catch (_) {
        status.textContent = "Tidak dapat menghubungi server autentikasi.";
      } finally {
        submit.disabled = false;
      }
    });

    dialog.querySelector("#bsPrivateActionAuthCancel").addEventListener("click", () => {
      settleAuth(false);
    });
    dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      settleAuth(false);
    });

    return dialog;
  }

  function settleAuth(ok) {
    if (!authResolve) return;
    const resolver = authResolve;
    authResolve = null;
    authPromise = null;
    const password = dialog?.querySelector("#bsPrivateActionAuthPassword");
    const status = dialog?.querySelector("#bsPrivateActionAuthStatus");
    if (password) password.value = "";
    if (status) status.textContent = "";
    if (dialog?.open) dialog.close();
    resolver(Boolean(ok));
  }

  function requirePrivateSession() {
    if (authPromise) return authPromise;
    const currentDialog = ensureDialog();
    const password = currentDialog.querySelector("#bsPrivateActionAuthPassword");
    const status = currentDialog.querySelector("#bsPrivateActionAuthStatus");
    if (status) status.textContent = "";
    authPromise = new Promise((resolve) => {
      authResolve = resolve;
    });
    if (!currentDialog.open) currentDialog.showModal();
    window.setTimeout(() => password?.focus(), 0);
    return authPromise;
  }

  async function bsPrivateFetch(input, init = {}) {
    const requestInit = {...init, credentials: "same-origin"};
    let response = await fetch(input, requestInit);
    if (response.status !== 401) return response;

    const authenticated = await requirePrivateSession();
    if (!authenticated) return response;

    response = await fetch(input, requestInit);
    return response;
  }

  window.bsPrivateFetch = bsPrivateFetch;
  window.bsRequirePrivateSession = requirePrivateSession;
})();
