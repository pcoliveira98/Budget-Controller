import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, click, load } from "./helpers.js";

let state;
let renderers;

beforeEach(async () => {
  ({ state } = await load("state"));
  const navigation = await load("navigation");
  renderers = Object.fromEntries(["dashboard", "transactions", "accounts", "categories", "import", "rules"].map((t) => [t, vi.fn()]));
  navigation.registerTabs(renderers);
  navigation.initNavigation();
});

describe("tabs", () => {
  it("shows only the selected section and renders it", async () => {
    await click('nav button[data-tab="accounts"]');

    const visible = [...document.querySelectorAll(".tab")].filter((s) => !s.hidden).map((s) => s.id);
    expect(visible).toEqual(["tab-accounts"]);
    expect($('nav button[data-tab="accounts"]').classList.contains("active")).toBe(true);
    expect($('nav button[data-tab="dashboard"]').classList.contains("active")).toBe(false);
    expect(renderers.accounts).toHaveBeenCalledOnce();
  });

  it("shows the month picker only on tabs filtered by month", async () => {
    await click('nav button[data-tab="rules"]');
    expect($(".month-picker").style.visibility).toBe("hidden");

    await click('nav button[data-tab="transactions"]');
    expect($(".month-picker").style.visibility).toBe("visible");
  });
});

describe("month picker", () => {
  it("moves across years and re-renders the current tab", async () => {
    state.month = "2026-01";

    await click("#month-prev");
    expect(state.month).toBe("2025-12");
    expect($("#month-label").textContent).toBe("Dezembro de 2025");

    await click("#month-next");
    await click("#month-next");
    expect(state.month).toBe("2026-02");
    expect(renderers.dashboard).toHaveBeenCalledTimes(3);
  });
});

it("closes a dialog from its cancel button", async () => {
  $("#account-modal").showModal();
  await click("#account-modal .cancel");
  expect($("#account-modal").open).toBe(false);
});
