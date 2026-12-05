export class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export async function request(url, { body, headers = {}, ...options } = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...headers },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new HttpError(response.status, typeof data.detail === "string" ? data.detail : "Erro ao salvar");
  return data;
}
