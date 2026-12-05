import { describe, expect, it, vi } from "vitest";
import { $, click, fail, load, mockApi, submit, toastText } from "./helpers.js";

const USER = { id: 1, email: "me@example.com" };
const SIGNED_IN = { access_token: "access-1", user: USER };
const EXPIRED = fail(401, "Sessão expirada. Entre novamente.");
const CREDENTIALS = { email: "me@example.com", password: "secret-password" };

describe("session", () => {
  it("keeps the access token in memory and out of every browser storage", async () => {
    const server = mockApi({ "POST /auth/login": SIGNED_IN });
    const session = await load("core/session");

    await expect(session.login(CREDENTIALS)).resolves.toEqual(USER);
    expect(server.requests("POST", "/auth/login")[0].body).toEqual(CREDENTIALS);
    expect(session.accessToken()).toBe("access-1");
    expect(session.currentUser()).toEqual(USER);
    expect(localStorage.length + sessionStorage.length).toBe(0);
    expect(document.cookie).toBe("");
  });

  it("creates accounts through the register endpoint", async () => {
    const server = mockApi({ "POST /auth/register": SIGNED_IN });
    await (await load("core/session")).register(CREDENTIALS);
    expect(server.requests("POST", "/auth/register")).toHaveLength(1);
  });

  it("shares a single refresh between concurrent callers", async () => {
    const server = mockApi({ "POST /auth/refresh": SIGNED_IN });
    const { refreshSession } = await load("core/session");

    await expect(Promise.all([refreshSession(), refreshSession()])).resolves.toEqual([USER, USER]);
    expect(server.requests("POST", "/auth/refresh")).toHaveLength(1);

    await refreshSession();
    expect(server.requests("POST", "/auth/refresh")).toHaveLength(2);
  });

  it("makes tabs take turns refreshing through a Web Lock", async () => {
    mockApi({ "POST /auth/refresh": SIGNED_IN });
    const request = vi.fn((name, task) => task());
    vi.stubGlobal("navigator", { locks: { request } });
    const { refreshSession } = await load("core/session");

    await expect(refreshSession()).resolves.toEqual(USER);
    expect(request).toHaveBeenCalledWith("auth-refresh", expect.any(Function));
  });

  it("forgets the user when the refresh is rejected", async () => {
    mockApi({ "POST /auth/login": SIGNED_IN, "POST /auth/refresh": EXPIRED });
    const session = await load("core/session");
    await session.login(CREDENTIALS);

    await expect(session.refreshSession()).resolves.toBeNull();
    expect(session.accessToken()).toBeNull();
    expect(session.currentUser()).toBeNull();
  });

  it("ends the session on the server and locally", async () => {
    const server = mockApi({ "POST /auth/login": SIGNED_IN, "POST /auth/logout": { ok: true } });
    const session = await load("core/session");
    await session.login(CREDENTIALS);

    await session.logout();
    expect(server.requests("POST", "/auth/logout")).toHaveLength(1);
    expect(session.accessToken()).toBeNull();
  });

  it("still forgets the user locally when the server cannot be reached", async () => {
    mockApi({ "POST /auth/login": SIGNED_IN });
    const session = await load("core/session");
    await session.login(CREDENTIALS);

    await session.logout();
    expect(session.accessToken()).toBeNull();
  });
});

describe("api with authentication", () => {
  async function signedIn(routes) {
    const server = mockApi({ "POST /auth/login": SIGNED_IN, ...routes });
    await (await load("core/session")).login(CREDENTIALS);
    return { server, ...(await load("core/api")) };
  }

  it("sends the access token as a bearer header", async () => {
    const { server, api } = await signedIn({ "GET /accounts": [] });
    await api("/accounts");
    expect(server.calls.at(-1).headers.Authorization).toBe("Bearer access-1");
  });

  it("renews an expired access token and retries the request once", async () => {
    let attempts = 0;
    const { server, api } = await signedIn({
      "GET /accounts": () => (++attempts === 1 ? EXPIRED : [{ id: 1 }]),
      "POST /auth/refresh": { access_token: "access-2", user: USER },
    });

    await expect(api("/accounts")).resolves.toEqual([{ id: 1 }]);
    expect(server.requests("GET", "/accounts").map((call) => call.headers.Authorization))
      .toEqual(["Bearer access-1", "Bearer access-2"]);
  });

  it("hands over to the login screen when the session is over", async () => {
    const { api, setUnauthorizedHandler } = await signedIn({ "GET /accounts": EXPIRED, "POST /auth/refresh": EXPIRED });
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);

    await expect(api("/accounts")).rejects.toThrow("Sessão expirada. Entre novamente.");
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("does not try to renew the session on other errors", async () => {
    const { server, api } = await signedIn({ "GET /accounts": fail(404, "Conta não encontrada") });
    await expect(api("/accounts")).rejects.toThrow("Conta não encontrada");
    expect(server.requests("POST", "/auth/refresh")).toHaveLength(0);
  });
});

describe("login screen", () => {
  let server;
  let onSignedIn;
  let form;

  async function setup(routes = {}) {
    server = mockApi(routes);
    onSignedIn = vi.fn();
    (await load("auth/login-screen")).initLoginScreen(onSignedIn);
    form = $("#login-form").elements;
  }

  async function send(email, password) {
    form.email.value = email;
    form.password.value = password;
    await submit("#login-form");
  }

  it("signs in with a trimmed email and clears the password", async () => {
    await setup({ "POST /auth/login": SIGNED_IN });
    await send("  me@example.com ", "secret-password");

    expect(server.requests("POST", "/auth/login")[0].body).toEqual(CREDENTIALS);
    expect(onSignedIn).toHaveBeenCalledOnce();
    expect(form.password.value).toBe("");
  });

  it("shows the server message and keeps the email when signing in fails", async () => {
    await setup({ "POST /auth/login": fail(401, "E-mail ou senha inválidos.") });
    await send("me@example.com", "wrong-password");

    expect(toastText()).toBe("E-mail ou senha inválidos.");
    expect(onSignedIn).not.toHaveBeenCalled();
    expect(form.email.value).toBe("me@example.com");
  });

  it("switches between signing in and creating an account", async () => {
    await setup({ "POST /auth/register": SIGNED_IN });
    await click("#login-toggle");

    expect($("#login-title").textContent).toBe("Criar conta");
    expect($("#login-submit").textContent).toBe("Criar conta");
    expect($("#login-toggle").textContent).toBe("Já tenho conta");
    expect(form.password.getAttribute("autocomplete")).toBe("new-password");

    await send("me@example.com", "long-enough");
    expect(server.requests("POST", "/auth/register")).toHaveLength(1);
    expect(onSignedIn).toHaveBeenCalledOnce();

    await click("#login-toggle");
    expect($("#login-title").textContent).toBe("Entrar");
    expect(form.password.getAttribute("autocomplete")).toBe("current-password");
  });

  it("asks for a longer password before creating an account", async () => {
    await setup();
    await click("#login-toggle");
    await send("me@example.com", "short");

    expect(toastText()).toBe("A senha precisa ter pelo menos 8 caracteres");
    expect(server.calls).toHaveLength(0);
  });
});
