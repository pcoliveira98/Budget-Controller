import { request } from "./http.js";
import { accessToken, refreshSession } from "./session.js";

let onUnauthorized = () => {};

export const setUnauthorizedHandler = (handler) => (onUnauthorized = handler);

const authorization = () => (accessToken() ? { Authorization: `Bearer ${accessToken()}` } : {});

const send = (path, options) => request("/api" + path, { ...options, headers: authorization() });

export async function api(path, options = {}) {
  try {
    return await send(path, options);
  } catch (err) {
    if (err.status !== 401) throw err;
    if (!(await refreshSession())) {
      onUnauthorized();
      throw err;
    }
    return send(path, options);
  }
}
