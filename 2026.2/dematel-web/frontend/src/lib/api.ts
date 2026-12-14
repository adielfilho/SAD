import type {
  ClassicSolvePayload,
  ClassicSolveResponse,
  ExamplesResponse,
  HierarchicalSolvePayload,
  HierarchicalSolveResponse,
  ImportCsvResponse,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  code: string;
  field?: string;

  constructor(code: string, message: string, field?: string) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.field = field;
  }
}

async function parseJsonOrThrow<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let payload: { code?: string; message?: string; field?: string } = {};
    try {
      payload = await response.json();
    } catch {
      throw new ApiError(
        "HTTP_ERROR",
        `Erro de comunicação com o servidor (HTTP ${response.status}).`
      );
    }
    throw new ApiError(
      payload.code || "API_ERROR",
      payload.message || `Falha na requisição (HTTP ${response.status}).`,
      payload.field
    );
  }
  return (await response.json()) as T;
}

export async function checkHealth(timeoutMs = 15000): Promise<{ status: string; version: string }> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE}/health`, {
      method: "GET",
      signal: controller.signal,
      cache: "no-store",
    });
    return await parseJsonOrThrow(res);
  } finally {
    clearTimeout(timer);
  }
}

export async function fetchExamples(): Promise<ExamplesResponse> {
  const res = await fetch(`${API_BASE}/api/examples`, { cache: "no-store" });
  return parseJsonOrThrow<ExamplesResponse>(res);
}

export async function solveClassic(payload: ClassicSolvePayload): Promise<ClassicSolveResponse> {
  const res = await fetch(`${API_BASE}/api/classic/solve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<ClassicSolveResponse>(res);
}

export async function solveHierarchical(
  payload: HierarchicalSolvePayload
): Promise<HierarchicalSolveResponse> {
  const res = await fetch(`${API_BASE}/api/hierarchical/solve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return parseJsonOrThrow<HierarchicalSolveResponse>(res);
}

export async function importCsvFile(
  file: File,
  kind: "classic" | "hierarchical"
): Promise<ImportCsvResponse> {
  const form = new FormData();
  form.append("file", file);
  form.append("kind", kind);
  const res = await fetch(`${API_BASE}/api/import/csv`, {
    method: "POST",
    body: form,
  });
  return parseJsonOrThrow<ImportCsvResponse>(res);
}

async function downloadExportBlob(
  endpoint: "/api/export/csv" | "/api/export/pdf",
  body: Record<string, unknown>,
  fallbackFilename: string
): Promise<void> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    await parseJsonOrThrow(res);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fallbackFilename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export async function downloadCsvExport(
  result: ClassicSolveResponse | HierarchicalSolveResponse,
  kind: "classic" | "hierarchical",
  decimalComma: boolean
): Promise<void> {
  await downloadExportBlob(
    "/api/export/csv",
    { result, kind, decimal_comma: decimalComma },
    `dematel_${kind}.csv`
  );
}

export async function downloadPdfExport(
  result: ClassicSolveResponse | HierarchicalSolveResponse,
  kind: "classic" | "hierarchical",
  title?: string
): Promise<void> {
  await downloadExportBlob(
    "/api/export/pdf",
    { result, kind, title },
    `relatorio_dematel_${kind}.pdf`
  );
}
