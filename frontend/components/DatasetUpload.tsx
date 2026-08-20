"use client";

import { useState } from "react";
import { uploadDataset } from "../lib/api";
import { UploadCloud, Loader2 } from "lucide-react";

interface DatasetUploadProps {
  onSuccess: (datasetId: string) => void;
}

export default function DatasetUpload({ onSuccess }: DatasetUploadProps) {
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    if (!file.name.endsWith(".csv")) {
      setError("Only CSV files are supported");
      return;
    }

    if (file.size > 50 * 1024 * 1024) {
      setError("File size exceeds 50MB limit");
      return;
    }

    try {
      setIsUploading(true);
      setError(null);
      const res = await uploadDataset(file);
      onSuccess(res.dataset_id);
    } catch (err: any) {
      setError(err.message || "Failed to upload dataset");
    } finally {
      setIsUploading(false);
      // Reset input
      e.target.value = "";
    }
  };

  return (
    <div className="w-full">
      <label
        className={`flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-lg cursor-pointer ${
          isUploading
            ? "bg-gray-100 border-gray-300"
            : "bg-white border-blue-300 hover:bg-blue-50"
        } transition-colors`}
      >
        <div className="flex flex-col items-center justify-center pt-5 pb-6">
          {isUploading ? (
            <Loader2 className="w-8 h-8 text-blue-500 animate-spin mb-2" />
          ) : (
            <UploadCloud className="w-8 h-8 text-blue-500 mb-2" />
          )}
          <p className="mb-2 text-sm text-gray-500 dark:text-gray-400">
            {isUploading ? (
              <span className="font-semibold">Uploading...</span>
            ) : (
              <>
                <span className="font-semibold">Click to upload</span> or drag and drop
              </>
            )}
          </p>
          <p className="text-xs text-gray-500">CSV files only (max 50MB)</p>
        </div>
        <input
          type="file"
          className="hidden"
          accept=".csv"
          onChange={handleFileChange}
          disabled={isUploading}
        />
      </label>
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
    </div>
  );
}
