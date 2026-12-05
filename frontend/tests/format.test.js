import { describe, expect, it, vi } from "vitest";
import {
  addMonths, centsToInput, escapeHtml, formatDate, formatMoney, monthLabel, option, toCents, today,
} from "../js/format.js";

describe("toCents", () => {
  it.each([
    ["1.234,56", 123456],
    ["1,234.56", 123456],
    ["10,5", 1050],
    ["10.50", 1050],
    ["1.000", 100000],
    ["1.000.000", 100000000],
    ["0.500", 50],
    ["R$ 25,90", 2590],
    ["-3,00", -300],
    ["", 0],
    [null, 0],
    ["abc", 0],
  ])("parses %j as %i cents", (input, cents) => {
    expect(toCents(input)).toBe(cents);
  });

  it.each([5, 1990, 123456, 100000])("round-trips %i cents through the edit input", (cents) => {
    expect(toCents(centsToInput(cents))).toBe(cents);
  });
});

describe("formatting", () => {
  it("formats cents as BRL and treats missing values as zero", () => {
    expect(formatMoney(123456)).toMatch(/^R\$\s1\.234,56$/);
    expect(formatMoney(-500)).toMatch(/-R\$\s5,00/);
    expect(formatMoney(null)).toMatch(/0,00$/);
  });

  it("escapes HTML so descriptions from bank files cannot inject markup", () => {
    expect(escapeHtml(`<img src=x onerror="alert('x')">&`)).toBe("&lt;img src=x onerror=&quot;alert(&#39;x&#39;)&quot;&gt;&amp;");
    expect(escapeHtml(undefined)).toBe("");
    expect(option(1, "<b>")).toBe('<option value="1">&lt;b&gt;</option>');
  });

  it("shows ISO dates in Brazilian order", () => {
    expect(formatDate("2026-03-05")).toBe("05/03/2026");
  });
});

describe("dates", () => {
  it("uses the local date late at night instead of the UTC date", () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 2, 31, 23, 30));
    expect(today()).toBe("2026-03-31");
  });

  it("capitalizes only the month in the label", () => {
    expect(monthLabel("2026-03")).toBe("Março de 2026");
  });

  it("rolls months across year boundaries", () => {
    expect(addMonths("2026-01", -1)).toBe("2025-12");
    expect(addMonths("2026-12", 1)).toBe("2027-01");
  });
});
