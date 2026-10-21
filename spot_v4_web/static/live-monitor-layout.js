/* Presentation-only modal bindings for operator panels.
   Their existing table/action IDs remain owned by app.js. */
(() => {
  "use strict";
  function wire(triggerId, dialogId, closeId) {
    const trigger = document.getElementById(triggerId);
    const dialog = document.getElementById(dialogId);
    const close = document.getElementById(closeId);
    if (!trigger || !dialog || !close) return;
    trigger.addEventListener("click", () => {
      if (!dialog.open) dialog.showModal();
    });
    close.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", () => {
      // Existing focused/detail dialogs may be topmost; return focus only if safe.
      if (document.contains(trigger) && !document.querySelector("dialog[open]")) trigger.focus();
    });
  }
  wire("liveAlertOverviewBtn", "liveAlertOverviewDialog", "liveAlertOverviewClose");
  wire("focusedPositionsOverviewBtn", "focusedPositionsOverviewDialog", "focusedPositionsOverviewClose");
  // Native <details> remains closed on each page load; no localStorage and
  // no change to the live data or existing table render/update functions.
})();
