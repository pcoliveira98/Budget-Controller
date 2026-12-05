import { describe, expect, it } from "vitest";
import { amountCell } from "../js/components/amount-cell.js";
import { categoryTag } from "../js/components/category-tag.js";
import { categoryOptions, groupedCategoryOptions, option, options } from "../js/components/options.js";
import { CATEGORIES } from "./helpers.js";

const parse = (html) => {
  const select = document.createElement("select");
  select.innerHTML = html;
  return select;
};

describe("options", () => {
  it("escapes labels and values", () => {
    expect(option('1"', "<b>")).toBe('<option value="1&quot;">&lt;b&gt;</option>');
  });

  it("marks the selected item even when ids come as strings", () => {
    const select = parse(options(CATEGORIES, { selected: "11", placeholder: "Todas" }));
    expect([...select.options].map((o) => o.textContent)).toEqual(["Todas", "Groceries", "Transport", "Salary"]);
    expect(select.value).toBe("11");
  });

  it("offers only categories of the entry type plus an empty choice", () => {
    const select = parse(categoryOptions(CATEGORIES, "income"));
    expect([...select.options].map((o) => [o.value, o.textContent])).toEqual([["", "Sem categoria"], ["20", "Salary"]]);
  });

  it("groups categories by type", () => {
    const select = parse(groupedCategoryOptions(CATEGORIES));
    expect([...select.querySelectorAll("optgroup")].map((g) => [g.label, g.children.length])).toEqual([["Despesas", 2], ["Receitas", 1]]);
  });
});

describe("display components", () => {
  it("shows uncategorized entries with a neutral tag", () => {
    expect(categoryTag(null, null)).toContain("Sem categoria");
    expect(categoryTag(null, null)).toContain("#a1a1aa");
    expect(categoryTag("<x>", "#fff")).toContain("&lt;x&gt;");
  });

  it("signs amounts by entry type", () => {
    expect(amountCell("income", 1000)).toMatch(/class="right pos">\+ R\$\s10,00/);
    expect(amountCell("expense", 1000)).toMatch(/class="right neg">− R\$\s10,00/);
  });
});
