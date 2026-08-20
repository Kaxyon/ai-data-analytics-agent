"use client";

import { DatasetMetadata } from "../lib/types";

interface DatasetCardProps {
  dataset: DatasetMetadata;
  isActive: boolean;
  onClick: () => void;
}

export default function DatasetCard({ dataset, isActive, onClick }: DatasetCardProps) {
  return (
    <div
      onClick={onClick}
      className={`p-3 border rounded-md cursor-pointer transition-colors ${
        isActive
          ? "border-blue-500 bg-blue-50 shadow-sm"
          : "border-gray-200 hover:border-blue-300 hover:bg-gray-50"
      }`}
    >
      <h4 className="text-sm font-semibold text-gray-900 truncate" title={dataset.filename}>
        {dataset.filename}
      </h4>
      <div className="mt-1 flex items-center space-x-2 text-xs text-gray-500">
        <span>{dataset.rows.toLocaleString()} rows</span>
        <span>•</span>
        <span>{dataset.columns} cols</span>
      </div>
    </div>
  );
}
