"use client";

import { useEffect, useState } from "react";
import { DatasetPreview, DatasetMetadata } from "../lib/types";
import { getDatasetPreview } from "../lib/api";
import { Loader2 } from "lucide-react";

interface DataPreviewProps {
  dataset: DatasetMetadata;
}

export default function DataPreview({ dataset }: DataPreviewProps) {
  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    const fetchPreview = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const data = await getDatasetPreview(dataset.dataset_id, 5);
        if (active) setPreview(data);
      } catch (err: any) {
        if (active) setError(err.message || "Failed to load preview");
      } finally {
        if (active) setIsLoading(false);
      }
    };
    fetchPreview();
    return () => {
      active = false;
    };
  }, [dataset.dataset_id]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center p-8 bg-white border rounded-lg h-48">
        <Loader2 className="w-6 h-6 text-blue-500 animate-spin mr-2" />
        <span className="text-gray-500">Loading preview...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 bg-red-50 border border-red-200 text-red-600 rounded-lg text-sm">
        {error}
      </div>
    );
  }

  if (!preview || preview.data.length === 0) {
    return (
      <div className="p-8 bg-gray-50 border rounded-lg text-center text-gray-500 text-sm">
        No preview data available.
      </div>
    );
  }

  const columns = Object.keys(preview.data[0]);

  return (
    <div className="bg-white border rounded-lg overflow-hidden flex flex-col max-h-[300px]">
      <div className="px-4 py-3 bg-gray-50 border-b flex justify-between items-center shrink-0">
        <h3 className="text-sm font-semibold text-gray-700">Data Preview</h3>
        <span className="text-xs text-gray-500">
          Showing {preview.data.length} of {dataset.rows.toLocaleString()} rows
        </span>
      </div>
      <div className="overflow-auto flex-1 p-0">
        <table className="w-full text-sm text-left whitespace-nowrap">
          <thead className="text-xs text-gray-500 uppercase bg-gray-50 sticky top-0 z-10">
            <tr>
              {columns.map((col) => (
                <th key={col} className="px-4 py-2 font-medium">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y">
            {preview.data.map((row, i) => (
              <tr key={i} className="hover:bg-gray-50">
                {columns.map((col) => (
                  <td key={col} className="px-4 py-2 text-gray-600">
                    {row[col] === null ? (
                      <span className="text-gray-300 italic">null</span>
                    ) : (
                      String(row[col])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
