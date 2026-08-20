"use client";

import { Run } from "../lib/types";
import { Loader2, CheckCircle2, AlertCircle, Clock } from "lucide-react";

interface RunStatusUIProps {
  run: Run | null;
}

export default function RunStatusUI({ run }: RunStatusUIProps) {
  if (!run) return null;

  if (run.status === "completed" || run.status === "failed") {
    return null; // Completed or failed is either shown as message or error elsewhere
  }

  return (
    <div className="flex w-full justify-start mb-6">
      <div className="flex max-w-[85%] flex-row gap-4">
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center border text-gray-500">
          <Loader2 className="w-5 h-5 animate-spin" />
        </div>
        <div className="px-4 py-3 rounded-2xl rounded-tl-none bg-gray-50 border text-gray-700 text-sm flex flex-col gap-2 shadow-sm min-w-[200px]">
          <div className="flex items-center gap-2 font-medium">
            {run.status === "queued" && (
              <>
                <Clock className="w-4 h-4 text-orange-500" />
                <span>Queued for analysis...</span>
              </>
            )}
            {run.status === "running" && (
              <>
                <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />
                <span>Analyzing your dataset...</span>
              </>
            )}
          </div>
          
          {run.status === "running" && (
            <div className="text-xs text-gray-500">
              {run.steps > 0
                ? `Running analysis tools (Step ${run.steps})`
                : "Preparing tools..."}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
