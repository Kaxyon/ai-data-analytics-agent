"use client";

import { useState, useRef, useEffect } from "react";
import { DatasetMetadata, ConversationMessage, Run } from "../lib/types";
import { sendChat, deleteConversation } from "../lib/api";
import { startRunPolling } from "../lib/polling";
import ChatMessage from "./ChatMessage";
import RunStatusUI from "./RunStatusUI";
import { Send, Trash2 } from "lucide-react";

interface ChatPanelProps {
  dataset: DatasetMetadata;
  conversationId: string | null;
  initialMessages: ConversationMessage[];
  onConversationCreated: (id: string) => void;
  onClearConversation: () => void;
}

export default function ChatPanel({
  dataset,
  conversationId,
  initialMessages,
  onConversationCreated,
  onClearConversation,
}: ChatPanelProps) {
  const [messages, setMessages] = useState<ConversationMessage[]>(initialMessages);
  const [input, setInput] = useState("");
  const [activeRun, setActiveRun] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMessages(initialMessages);
    setActiveRun(null);
    setError(null);
  }, [initialMessages, dataset.dataset_id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeRun]);

  const handleSend = async () => {
    if (!input.trim() || activeRun) return;

    const userMessage = input.trim();
    setInput("");
    setError(null);

    // Optimistically add user message
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);

    try {
      const res = await sendChat({
        dataset_id: dataset.dataset_id,
        message: userMessage,
        conversation_id: conversationId || undefined,
      });

      if (!conversationId && res.conversation_id) {
        onConversationCreated(res.conversation_id);
      }

      // Start polling
      startRunPolling({
        runId: res.run_id,
        onUpdate: (run) => setActiveRun(run),
        onSuccess: (run) => {
          setActiveRun(null);
          if (run.answer) {
            setMessages((prev) => [...prev, { role: "assistant", content: run.answer! }]);
          }
        },
        onError: (err) => {
          setActiveRun(null);
          setError(err.message || "An error occurred during analysis.");
        },
      });
    } catch (err: any) {
      setError(err.message || "Failed to send message.");
      // Remove optimistic message on immediate failure
      setMessages((prev) => prev.slice(0, -1));
    }
  };

  const handleClear = async () => {
    if (!conversationId) return;
    if (confirm("Are you sure you want to clear this conversation?")) {
      try {
        await deleteConversation(conversationId);
        onClearConversation();
      } catch (err: any) {
        setError("Failed to clear conversation");
      }
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-50/50">
      <div className="px-6 py-4 border-b bg-white flex justify-between items-center shrink-0 shadow-sm z-10">
        <div>
          <h2 className="text-lg font-bold text-gray-800">Analysis: {dataset.filename}</h2>
          <p className="text-sm text-gray-500">
            {dataset.rows.toLocaleString()} rows • {dataset.columns} columns
          </p>
        </div>
        
        {conversationId && (
          <button
            onClick={handleClear}
            className="text-sm text-red-600 hover:text-red-700 flex items-center gap-1 px-3 py-1.5 rounded-md hover:bg-red-50 transition-colors"
          >
            <Trash2 className="w-4 h-4" />
            Clear
          </button>
        )}
      </div>

      <div className="flex-1 overflow-y-auto p-6">
        {messages.length === 0 && !activeRun ? (
          <div className="h-full flex flex-col items-center justify-center text-gray-500 max-w-md mx-auto text-center">
            <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mb-4">
              <span className="text-2xl">👋</span>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">Ask anything about your data</h3>
            <p className="text-sm">
              You can ask me to summarize the dataset, find correlations, identify anomalies, or build predictive models.
            </p>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto">
            {messages.map((msg, i) => (
              <ChatMessage key={i} message={msg} />
            ))}
            
            {activeRun && <RunStatusUI run={activeRun} />}
            
            {error && (
              <div className="w-full flex justify-center my-4">
                <div className="px-4 py-2 bg-red-50 border border-red-200 text-red-600 rounded-md text-sm">
                  {error}
                </div>
              </div>
            )}
            
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      <div className="p-4 bg-white border-t shrink-0">
        <div className="max-w-4xl mx-auto flex items-end gap-3 relative">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder="Ask a question..."
            className="w-full resize-none border rounded-xl py-3 px-4 outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent min-h-[56px] max-h-32 text-sm text-gray-900 shadow-sm disabled:bg-gray-50 disabled:text-gray-500"
            rows={1}
            disabled={activeRun !== null}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || activeRun !== null}
            className="flex-shrink-0 h-14 w-14 rounded-xl bg-blue-600 text-white flex items-center justify-center hover:bg-blue-700 transition-colors disabled:bg-gray-300 disabled:cursor-not-allowed shadow-sm"
          >
            <Send className="w-5 h-5" />
          </button>
        </div>
        <div className="text-center mt-2 text-xs text-gray-400">
          AI Data Scientist can make mistakes. Verify important results.
        </div>
      </div>
    </div>
  );
}
