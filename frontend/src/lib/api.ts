import type {
  EscalateRequest,
  EscalateResponse,
  QueryRequest,
  QueryResponse,
  ScenarioDetail,
  ScenarioListResponse,
  TranslateRequest,
  TranslateResponse,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

class ApiRequestError extends Error {
  code: string;

  constructor(message: string, code: string) {
    super(message);
    this.name = "ApiRequestError";
    this.code = code;
  }
}

async function request<TResponse>(path: string, options?: RequestInit): Promise<TResponse> {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiRequestError(
      body?.error ?? `Request failed with status ${response.status}`,
      body?.code ?? "UNKNOWN_ERROR"
    );
  }

  return response.json() as Promise<TResponse>;
}

export function postQuery(payload: QueryRequest): Promise<QueryResponse> {
  return request<QueryResponse>("/api/query", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postEscalate(payload: EscalateRequest): Promise<EscalateResponse> {
  return request<EscalateResponse>("/api/escalate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function postTranslate(payload: TranslateRequest): Promise<TranslateResponse> {
  return request<TranslateResponse>("/api/translate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getScenarios(): Promise<ScenarioListResponse> {
  return request<ScenarioListResponse>("/api/scenarios");
}

export function getScenario(id: string): Promise<ScenarioDetail> {
  return request<ScenarioDetail>(`/api/scenarios/${id}`);
}

export { ApiRequestError };
