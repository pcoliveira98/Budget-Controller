import { option } from "../components/options.js";
import { $, $$ } from "../core/dom.js";

export function renderMappingPanel({ format, columns, mapping }) {
  $("#import-mapping").hidden = format !== "csv";
  if (format !== "csv") return;
  const columnOptions = option("", "—") + columns.map((name, i) => option(i, name || `Coluna ${i + 1}`)).join("");
  $$("[data-map]").forEach((select) => {
    select.innerHTML = columnOptions;
    select.value = mapping[select.dataset.map] ?? "";
  });
  $("#map-date-format").value = mapping.date_format || "auto";
  $("#map-invert").checked = !!mapping.invert;
}

export function readMapping(base) {
  const mapping = { ...base };
  $$("[data-map]").forEach((select) => {
    if (select.value === "") delete mapping[select.dataset.map];
    else mapping[select.dataset.map] = Number(select.value);
  });
  mapping.date_format = $("#map-date-format").value;
  mapping.invert = $("#map-invert").checked;
  return mapping;
}
