import { beforeEach, describe, expect, it, vi } from "vitest";
import { $, click, fail, load, mockApi, submit, toastText } from "./helpers.js";

const EXPORT = { exported_at: "2026-12-05T10:00:00+00:00", amounts_in: "cents", user: { email: "me@example.com" },
                 accounts: [{ id: 1, name: "Wallet" }], transactions: [] };

const browser = { reloadPage: vi.fn(), downloadFile: vi.fn() };

async function open(routes = {}) {
  const server = mockApi(routes);
  (await load("profile/dialog")).initProfile();
  await click("#user-email");
  return server;
}

async function deleteWith(password) {
  $("#profile-form").elements.password.value = password;
  await submit("#profile-form");
}

describe("profile dialog", () => {
  beforeEach(() => {
    Object.values(browser).forEach((fn) => fn.mockClear());
    vi.doMock("../js/core/browser.js", () => browser);
  });

  it("opens from the e-mail in the header with an empty password and closes", async () => {
    mockApi();
    (await load("profile/dialog")).initProfile();
    $("#profile-form").elements.password.value = "left over";

    await click("#user-email");
    expect($("#profile-modal").open).toBe(true);
    expect($("#profile-form").elements.password.value).toBe("");

    await click("#profile-close");
    expect($("#profile-modal").open).toBe(false);
  });

  it("downloads the export as a dated JSON file", async () => {
    const server = await open({ "GET /user/export": EXPORT });

    await click("#profile-export");

    expect(server.requests("GET", "/user/export")).toHaveLength(1);
    const [name, text] = browser.downloadFile.mock.calls[0];
    expect(name).toBe("budget-controller-2026-12-05.json");
    expect(JSON.parse(text)).toEqual(EXPORT);
  });

  it("shows why the export failed", async () => {
    await open({ "GET /user/export": fail(500, "Falha no servidor") });

    await click("#profile-export");

    expect(toastText()).toBe("Falha no servidor");
    expect(browser.downloadFile).not.toHaveBeenCalled();
  });

  it("deletes the account with the password after confirming, then reloads", async () => {
    const server = await open({ "DELETE /user": { ok: true } });

    await deleteWith("my-password");

    expect(confirm).toHaveBeenCalledOnce();
    expect(server.requests("DELETE", "/user")[0].body).toEqual({ password: "my-password" });
    expect(browser.reloadPage).toHaveBeenCalledOnce();
  });

  it("does nothing when the confirmation is cancelled", async () => {
    confirm.mockReturnValueOnce(false);
    const server = await open({ "DELETE /user": { ok: true } });

    await deleteWith("my-password");

    expect(server.requests("DELETE", "/user")).toHaveLength(0);
    expect(browser.reloadPage).not.toHaveBeenCalled();
  });

  it("keeps the user signed in and clears the field when the password is wrong", async () => {
    await open({ "DELETE /user": fail(403, "Senha incorreta.") });

    await deleteWith("wrong");

    expect(toastText()).toBe("Senha incorreta.");
    expect($("#profile-form").elements.password.value).toBe("");
    expect($("#profile-modal").open).toBe(true);
    expect(browser.reloadPage).not.toHaveBeenCalled();
  });
});

describe("downloadFile", () => {
  it("saves the text through a temporary link and releases it", async () => {
    vi.doUnmock("../js/core/browser.js");
    const { downloadFile } = await load("core/browser");
    vi.useFakeTimers();
    const createObjectURL = vi.fn(() => "blob:export");
    const revokeObjectURL = vi.fn();
    vi.stubGlobal("URL", { createObjectURL, revokeObjectURL });
    const clicked = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function () {
      expect(this.href).toBe("blob:export");
      expect(this.download).toBe("data.json");
    });

    downloadFile("data.json", '{"a":1}');

    const blob = createObjectURL.mock.calls[0][0];
    expect(blob.type).toBe("application/json");
    expect(await blob.text()).toBe('{"a":1}');
    expect(clicked).toHaveBeenCalledOnce();
    expect(revokeObjectURL).not.toHaveBeenCalled();
    vi.runAllTimers();
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:export");
    clicked.mockRestore();
  });
});
