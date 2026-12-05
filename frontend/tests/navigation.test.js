import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, click, load } from "./helpers.js";

const TABS = ["dashboard", "transactions", "accounts", "categories", "import", "rules"];

let state;
let pages;

beforeEach(async () => {
  ({ state } = await load("core/state"));
  const navigation = await load("core/navigation");
  pages = Object.fromEntries(TABS.map((tab) => [tab, { render: vi.fn() }]));
  navigation.registerPages(pages);
  navigation.initNavigation();
});

describe("tabs", () => {
  it("shows only the selected section and renders it", async () => {
    await click('nav button[data-tab="accounts"]');

    const visible = [...document.querySelectorAll(".tab")].filter((s) => !s.hidden).map((s) => s.id);
    expect(visible).toEqual(["tab-accounts"]);
    expect($('nav button[data-tab="accounts"]').classList.contains("active")).toBe(true);
    expect($('nav button[data-tab="dashboard"]').classList.contains("active")).toBe(false);
    expect(pages.accounts.render).toHaveBeenCalledOnce();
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
    expect(pages.dashboard.render).toHaveBeenCalledTimes(3);
  });
});
