import {
  DatasetMetadata,
  DatasetPreview,
  ChatRequest,
  ChatResponse,
  Conversation,
  Run,
  ErrorResponse,
} from "./types";

// Target the Next.js API proxy instead of the backend directly
const PROXY_BASE = "/api/proxy";

// A small helper to throw structured errors
async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let errorMsg = `HTTP Error ${res.status}`;
    try {
      const errBody: ErrorResponse = await res.json();
      if (errBody.error?.message) {
        errorMsg = errBody.error.message;
      }
    } catch {
      // Not JSON
    }
    throw new Error(errorMsg);
  }
  return res.json();
}

export async function uploadDataset(file: File): Promise<{ dataset_id: string }> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${PROXY_BASE}/datasets`, {
    method: "POST",
    body: formData,
  });
  return handleResponse<{ dataset_id: string }>(res);
}

export async function getDataset(datasetId: string): Promise<DatasetMetadata> {
  const res = await fetch(`${PROXY_BASE}/datasets/${datasetId}`);
  return handleResponse<DatasetMetadata>(res);
}

export async function getDatasetPreview(datasetId: string, limit = 10): Promise<DatasetPreview> {
  const res = await fetch(`${PROXY_BASE}/datasets/${datasetId}/preview?limit=${limit}`);
  return handleResponse<DatasetPreview>(res);
}

export async function sendChat(request: ChatRequest): Promise<ChatResponse> {
  const res = await fetch(`${PROXY_BASE}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(request),
  });
  return handleResponse<ChatResponse>(res);
}

export async function getRun(runId: string): Promise<Run> {
  const res = await fetch(`${PROXY_BASE}/runs/${runId}`);
  return handleResponse<Run>(res);
}

export async function getConversation(conversationId: string): Promise<Conversation> {
  const res = await fetch(`${PROXY_BASE}/conversations/${conversationId}`);
  return handleResponse<Conversation>(res);
}

export async function deleteConversation(conversationId: string): Promise<void> {
  const res = await fetch(`${PROXY_BASE}/conversations/${conversationId}`, {
    method: "DELETE",
  });
  await handleResponse(res);
}
