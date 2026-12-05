import { request } from "./http.js";

// The access token lives only in memory; the refresh token is an HttpOnly cookie the page never sees.
let token = null;
let user = null;
let refreshing = null;

export const accessToken = () => token;
export const currentUser = () => user;

function start(data) {
  ({ access_token: token, user } = data);
  return user;
}

export function clearSession() {
  token = null;
  user = null;
}

const auth = (action, body) => request(`/api/auth/${action}`, { method: "POST", body }).then(start);

export const login = (credentials) => auth("login", credentials);
export const register = (credentials) => auth("register", credentials);

// Tabs take turns so a rotated refresh cookie is never sent twice, which the server treats as theft.
const exclusive = (task) => (navigator.locks ? navigator.locks.request("auth-refresh", task) : task());

export function refreshSession() {
  refreshing ??= exclusive(() => auth("refresh"))
    .catch(() => {
      clearSession();
      return null;
    })
    .finally(() => (refreshing = null));
  return refreshing;
}

export async function logout() {
  await request("/api/auth/logout", { method: "POST" }).catch(() => {});
  clearSession();
}
