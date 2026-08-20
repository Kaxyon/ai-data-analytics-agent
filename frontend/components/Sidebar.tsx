"use client";

import { DatasetMetadata } from "../lib/types";
import DatasetUpload from "./DatasetUpload";
import DatasetCard from "./DatasetCard";
import { Database } from "lucide-react";

interface SidebarProps {
  datasets: DatasetMetadata[];
  activeDatasetId: string | null;
  onDatasetSelect: (id: string) => void;
  onUploadSuccess: (id: string) => void;
}

export default function Sidebar({
  datasets,
  activeDatasetId,
  onDatasetSelect,
  onUploadSuccess,
}: SidebarProps) {
  return (
    <div className="w-full h-full flex flex-col bg-white border-r">
      <div className="p-4 border-b flex items-center space-x-2">
        <Database className="w-5 h-5 text-blue-600" />
        <h2 className="text-lg font-bold text-gray-800">AI Data Scientist</h2>
      </div>

      <div className="p-4 border-b bg-gray-50">
        <h3 className="text-sm font-semibold text-gray-600 mb-3">Upload Data</h3>
        <DatasetUpload onSuccess={onUploadSuccess} />
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <h3 className="text-sm font-semibold text-gray-600 mb-3">Your Datasets</h3>
        
        {datasets.length === 0 ? (
          <div className="text-sm text-gray-500 text-center py-8">
            No datasets uploaded yet
          </div>
        ) : (
          <div className="space-y-3">
            {datasets.map((ds) => (
              <DatasetCard
                key={ds.dataset_id}
                dataset={ds}
                isActive={ds.dataset_id === activeDatasetId}
                onClick={() => onDatasetSelect(ds.dataset_id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
