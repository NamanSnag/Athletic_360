import { env } from './env';

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export interface ApiClientDeps {
  getAccessToken: () => string | null;
  getGeneration: () => number;
  refreshAccessToken: () => Promise<string | null>;
  onUnauthorized: () => Promise<void>;
  timeoutMs?: number;
}

let inFlightRefresh: Promise<string | null> | null = null;

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, {
      ...init,
      credentials: 'include',
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timer);
  }
}

export function createApiClient(deps: ApiClientDeps) {
  const timeoutMs = deps.timeoutMs ?? 15_000;

  async function runSingleFlightRefresh(expectedGeneration: number): Promise<string | null> {
    if (!inFlightRefresh) {
      inFlightRefresh = deps
        .refreshAccessToken()
        .finally(() => {
          inFlightRefresh = null;
        });
    }
    const nextToken = await inFlightRefresh;
    if (!nextToken || deps.getGeneration() !== expectedGeneration) {
      return null;
    }
    return nextToken;
  }

  async function request<T>(
    path: string,
    options: RequestInit & { skipAuthRefresh?: boolean } = {},
  ): Promise<T> {
    const url = `${env.apiUrl}${path.startsWith('/') ? path : `/${path}`}`;
    const generation = deps.getGeneration();

    const buildHeaders = (token: string | null) => {
      const headers = new Headers(options.headers);
      if (!headers.has('Content-Type') && options.body) {
        headers.set('Content-Type', 'application/json');
      }
      if (token) {
        headers.set('Authorization', `Bearer ${token}`);
      }
      return headers;
    };

    let response = await fetchWithTimeout(
      url,
      { ...options, headers: buildHeaders(deps.getAccessToken()) },
      timeoutMs,
    );

    if (response.status === 401 && !options.skipAuthRefresh) {
      const refreshedToken = await runSingleFlightRefresh(generation);
      if (refreshedToken) {
        response = await fetchWithTimeout(
          url,
          { ...options, headers: buildHeaders(refreshedToken) },
          timeoutMs,
        );
      } else {
        await deps.onUnauthorized();
      }
    }

    if (!response.ok) {
      let code = 'request_failed';
      let message = `Request failed with status ${response.status}`;
      try {
        const body = (await response.json()) as {
          code?: string;
          message?: string;
          detail?: string | { msg?: string }[];
        };
        if (body.code) code = body.code;
        if (body.message) message = body.message;
        else if (typeof body.detail === 'string') message = body.detail;
        else if (Array.isArray(body.detail) && body.detail[0]?.msg) {
          message = String(body.detail[0].msg);
        }
      } catch {
        // Non-JSON error body
      }
      throw new ApiError(response.status, code, message);
    }

    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  }

  return { request };
}
