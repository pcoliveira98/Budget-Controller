import { describe, expect, it, vi } from "vitest";
import { $, fail, load, mockApi } from "./helpers.js";

describe("api", () => {
  it("sends JSON to the /api prefix and returns the parsed body", async () => {
    const server = mockApi({ "POST /rules": { id: 7 } });
    const { api } = await load("core/api");

    await expect(api("/rules", { method: "POST", body: { pattern: "uber" } })).resolves.toEqual({ id: 7 });
    expect(server.calls[0]).toMatchObject({ body: { pattern: "uber" }, headers: { "Content-Type": "application/json" } });
  });

  it("surfaces the server message so the user knows what went wrong", async () => {
    mockApi({ "DELETE /accounts/1": fail(409, "Conta possui lançamentos.") });
    const { api } = await load("core/api");

    await expect(api("/accounts/1", { method: "DELETE" })).rejects.toThrow("Conta possui lançamentos.");
  });

  it("falls back to a generic message for validation lists and non-JSON errors", async () => {
    mockApi({ "POST /transactions": fail(422, [{ msg: "invalid" }]) });
    const { api } = await load("core/api");
    await expect(api("/transactions", { method: "POST", body: {} })).rejects.toThrow("Erro ao salvar");

    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, json: async () => { throw new SyntaxError(); } })));
    await expect(api("/summary")).rejects.toThrow("Erro ao salvar");
  });
});

describe("toast", () => {
  it("shows the message and hides it after a while", async () => {
    vi.useFakeTimers();
    const { toast } = await load("core/toast");

    toast("Salvo");
    expect($("#toast").textContent).toBe("Salvo");
    expect($("#toast").classList.contains("show")).toBe(true);
    vi.advanceTimersByTime(2500);
    expect($("#toast").classList.contains("show")).toBe(false);
  });
});
