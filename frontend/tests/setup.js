import { afterEach, beforeEach, vi } from "vitest";
import { resetPage } from "./helpers.js";

if (!HTMLDialogElement.prototype.showModal) {
  HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  HTMLDialogElement.prototype.close = function () { this.open = false; };
}

beforeEach(() => {
  resetPage();
  globalThis.Chart = vi.fn(function (canvas, config) {
    this.config = config;
    this.destroy = vi.fn();
  });
  globalThis.Chart.defaults = {};
  globalThis.confirm = vi.fn(() => true);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});
