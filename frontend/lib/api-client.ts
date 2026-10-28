import { purgeUserDataCache } from "@/lib/purge-user-cache";

export type ApiErrorBody = {
  code?: string;
  message?: string;
  detail?: string;
  error?: string | { code?: string; message?: string; detail?: string };
};

export class ApiClientError extends Error {
  status: number;
  code: string;
  body?: ApiErrorBody;

  constructor(status: number, code: string, message: string, body?: ApiErrorBody) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.body = body;
  }
}

function extractBodyMessage(body?: ApiErrorBody): string | undefined {
  if (!body) return undefined;
  if (typeof body.detail === "string" && body.detail.trim()) return body.detail;
  if (typeof body.message === "string" && body.message.trim()) return body.message;
  if (typeof body.error === "string" && body.error.trim()) return body.error;
  if (typeof body.error === "object" && body.error) {
    if (typeof body.error.detail === "string" && body.error.detail.trim()) return body.error.detail;
    if (typeof body.error.message === "string" && body.error.message.trim()) return body.error.message;
  }
  return undefined;
}

function extractBodyCode(body?: ApiErrorBody): string | undefined {
  if (!body) return undefined;
  if (typeof body.code === "string" && body.code.trim()) return body.code;
  if (typeof body.error === "object" && body.error && typeof body.error.code === "string" && body.error.code.trim()) {
    return body.error.code;
  }
  return undefined;
}

async function parseErrorBody(response: Response): Promise<ApiErrorBody | undefined> {
  try {
    const payload = (await response.json()) as ApiErrorBody;
    return payload;
  } catch {
    return undefined;
  }
}

async function redirectSessionExpired(): Promise<void> {
  if (typeof window === "undefined") return;
  await purgeUserDataCache();
  window.location.assign(`/session-expired?next=${encodeURIComponent(window.location.pathname)}`);
}

export async function toApiClientError(response: Response): Promise<ApiClientError> {
  const body = await parseErrorBody(response);
  const code = extractBodyCode(body) || `HTTP_${response.status}`;

  if (response.status === 401) {
    await redirectSessionExpired();
    return new ApiClientError(401, code, "Your session expired. Please sign in again.", body);
  }

  const fallback =
    response.status === 403
      ? "You are not authorized to perform this action."
      : `Request failed with status ${response.status}.`;

  return new ApiClientError(response.status, code, extractBodyMessage(body) || fallback, body);
}

export function mutationErrorMessage(error: unknown): string {
  if (error instanceof ApiClientError) {
    if (error.status === 401) return "Your session expired. Please sign in again.";
    if (error.status === 403) return "Security validation failed. Refresh and try again.";
    if (error.status === 409) {
      return "This action was already recorded. Please retry with a fresh decision or refresh the page.";
    }
    if (error.status === 422) {
      return "The action could not be validated for the current sect state. Review the decision and try again.";
    }
    return error.message;
  }

  if (error instanceof Error && error.message) {
    return error.message;
  }

  return "The action could not be completed. Please try again.";
}
