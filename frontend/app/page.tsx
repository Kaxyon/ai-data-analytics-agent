"use client";

import { useState, useEffect } from "react";
import { DatasetMetadata, ConversationMessage } from "../lib/types";
import { getDataset, getConversation } from "../lib/api";
import Sidebar from "../components/Sidebar";
import DataPreview from "../components/DataPreview";
import ChatPanel from "../components/ChatPanel";
import { Loader2 } from "lucide-react";

export default function Home() {
  const [datasets, setDatasets] = useState<DatasetMetadata[]>([]);
  const [activeDatasetId, setActiveDatasetId] = useState<string | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [initialMessages, setInitialMessages] = useState<ConversationMessage[]>([]);
  const [isLoadingDataset, setIsLoadingDataset] = useState(false);

  // We keep datasets in state. In a real app we might fetch a list.
  // Here we just accumulate them as they are uploaded.
  const activeDataset = datasets.find((d) => d.dataset_id === activeDatasetId);

  // Persist to local storage
  useEffect(() => {
    const savedDsId = localStorage.getItem("activeDatasetId");
    const savedConvId = localStorage.getItem("activeConversationId");
    if (savedDsId) {
      loadDatasetData(savedDsId).then(() => {
        if (savedConvId) {
          getConversation(savedConvId)
            .then((conv) => {
              if (conv.dataset_id === savedDsId) {
                setConversationId(savedConvId);
                setInitialMessages(conv.messages);
              } else {
                localStorage.removeItem("activeConversationId");
              }
            })
            .catch(() => {
              localStorage.removeItem("activeConversationId");
            });
        }
      });
    }
  }, []);

  const loadDatasetData = async (dsId: string) => {
    setIsLoadingDataset(true);
    try {
      const ds = await getDataset(dsId);
      setDatasets((prev) => {
        const exists = prev.find((d) => d.dataset_id === dsId);
        if (exists) return prev;
        return [...prev, ds];
      });
      setActiveDatasetId(dsId);
      localStorage.setItem("activeDatasetId", dsId);
      
      // We only reset conversation if switching to a DIFFERENT dataset manually
      if (activeDatasetId && activeDatasetId !== dsId) {
        setConversationId(null);
        setInitialMessages([]);
        localStorage.removeItem("activeConversationId");
      }
    } catch (err) {
      console.error(err);
      alert("Failed to load dataset metadata");
      localStorage.removeItem("activeDatasetId");
    } finally {
      setIsLoadingDataset(false);
    }
  };

  const handleUploadSuccess = (dsId: string) => {
    loadDatasetData(dsId);
  };

  const handleDatasetSelect = (dsId: string) => {
    if (dsId !== activeDatasetId) {
      loadDatasetData(dsId);
    }
  };

  const handleConversationCreated = (convId: string) => {
    setConversationId(convId);
    localStorage.setItem("activeConversationId", convId);
  };

  const handleClearConversation = () => {
    setConversationId(null);
    setInitialMessages([]);
    localStorage.removeItem("activeConversationId");
  };

  return (
    <div className="flex h-screen w-full bg-white overflow-hidden text-gray-900">
      <div className="w-80 flex-shrink-0">
        <Sidebar
          datasets={datasets}
          activeDatasetId={activeDatasetId}
          onDatasetSelect={handleDatasetSelect}
          onUploadSuccess={handleUploadSuccess}
        />
      </div>

      <div className="flex-1 flex flex-col min-w-0">
        {isLoadingDataset ? (
          <div className="flex-1 flex flex-col items-center justify-center">
            <Loader2 className="w-8 h-8 text-blue-500 animate-spin mb-4" />
            <p className="text-gray-500">Loading dataset...</p>
          </div>
        ) : activeDataset ? (
          <div className="flex-1 flex flex-col h-full overflow-hidden">
            <div className="p-6 bg-white border-b shrink-0">
              <DataPreview dataset={activeDataset} />
            </div>
            <div className="flex-1 overflow-hidden">
              <ChatPanel
                dataset={activeDataset}
                conversationId={conversationId}
                initialMessages={initialMessages}
                onConversationCreated={handleConversationCreated}
                onClearConversation={handleClearConversation}
              />
            </div>
          </div>
        ) : (
          <div className="flex-1 flex flex-col items-center justify-center bg-gray-50/50">
            <div className="w-20 h-20 bg-gray-100 rounded-full flex items-center justify-center mb-6">
              <span className="text-4xl text-gray-400">📊</span>
            </div>
            <h2 className="text-2xl font-bold text-gray-800 mb-2">Welcome to AI Data Scientist</h2>
            <p className="text-gray-500 text-center max-w-md">
              Upload a CSV dataset from the sidebar to start analyzing your data automatically.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
