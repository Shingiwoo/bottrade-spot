// No browser dependency: verify desktop height sync and narrow-screen reset.
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../spot_v4_web/static");
const script = fs.readFileSync(path.join(root, "live-monitor-layout.js"), "utf8");
let screenIsDesktop = true;
let moverHeight = 412.2;
let observer;
let resizeHandler;
const store = new Map();
const macro = {
  style: {
    setProperty(name, value) { store.set(name, value); },
    removeProperty(name) { store.delete(name); },
  },
};
const movers = { getBoundingClientRect: () => ({ height: moverHeight }) };
const document = {
  getElementById: id => id === "macroSummaryDialog" ? macro : null,
  querySelector: selector => selector === ".alert-focused-grid.ops-trio > .mover-panel" ? movers : null,
};
const window = {
  matchMedia: query => {
    assert.equal(query, "(min-width: 1160px)");
    return { matches: screenIsDesktop };
  },
  addEventListener: (name, cb) => {
    if (name === "resize") resizeHandler = cb;
  },
};
class ResizeObserver {
  constructor(callback) { observer = callback; }
  observe(node) { assert.equal(node, movers); }
}
vm.runInNewContext(script, { window, document, ResizeObserver, Math, Number });
assert.equal(store.get("--bs-mover-panel-height"), "412px", "match initial mover height");
moverHeight = 518.8;
observer();
assert.equal(store.get("--bs-mover-panel-height"), "519px", "adapt after market-mover update");
screenIsDesktop = false;
resizeHandler();
assert.equal(store.has("--bs-mover-panel-height"), false, "mobile uses bounded CSS");
screenIsDesktop = true;
moverHeight = 390;
resizeHandler();
assert.equal(store.get("--bs-mover-panel-height"), "390px", "desktop resize recalculates");
console.log("PASS: height follows Movers, updates dynamically, and resets for mobile");
