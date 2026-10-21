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
  // Desktop: keep the Macro box exactly as tall as its neighboring Market Movers.
  // Market Movers alone defines the row height; Macro's longer content scrolls.
  const macro = document.getElementById("macroSummaryDialog");
  const movers = document.querySelector(".alert-focused-grid.ops-trio > .mover-panel");
  if (macro && movers) {
    const matchMovers = () => {
      if (!window.matchMedia("(min-width: 1160px)").matches) {
        macro.style.removeProperty("--bs-mover-panel-height");
        return;
      }
      const height = movers.getBoundingClientRect().height;
      if (Number.isFinite(height) && height > 120) {
        macro.style.setProperty("--bs-mover-panel-height", Math.round(height) + "px");
      }
    };
    if (typeof ResizeObserver !== "undefined") {
      const observer = new ResizeObserver(matchMovers);
      observer.observe(movers);
    }
    window.addEventListener("resize", matchMovers, {passive: true});
    matchMovers();
  }
  // Native <details> remains closed on each page load; no localStorage and
  // no change to the live data or existing table render/update functions.
})();
