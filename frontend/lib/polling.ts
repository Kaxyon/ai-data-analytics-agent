import { Run, RunStatus } from "./types";
import { getRun } from "./api";

interface PollingOptions {
  runId: string;
  intervalMs?: number;
  timeoutMs?: number;
  onUpdate?: (run: Run) => void;
  onSuccess?: (run: Run) => void;
  onError?: (error: Error) => void;
}

export function startRunPolling({
  runId,
  intervalMs = 1000,
  timeoutMs = 120000,
  onUpdate,
  onSuccess,
  onError,
}: PollingOptions): () => void {
  let isCancelled = false;
  const startTime = Date.now();
  let timeoutId: any = null;

  async function poll() {
    if (isCancelled) return;

    if (Date.now() - startTime > timeoutMs) {
      if (onError) onError(new Error("Polling timeout exceeded"));
      return;
    }

    try {
      const run = await getRun(runId);
      if (isCancelled) return;

      if (onUpdate) onUpdate(run);

      if (run.status === "completed") {
        if (onSuccess) onSuccess(run);
      } else if (run.status === "failed") {
        if (onError) onError(new Error(run.error?.message || "Run failed"));
      } else {
        timeoutId = setTimeout(poll, intervalMs);
      }
    } catch (err: any) {
      if (isCancelled) return;
      if (onError) onError(err);
    }
  }

  poll();

  return () => {
    isCancelled = true;
    if (timeoutId) clearTimeout(timeoutId);
  };
}
