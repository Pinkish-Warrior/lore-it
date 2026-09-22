"use client";

import { useState } from "react";

import { AnswerBlock } from "@/components/AnswerBlock";
import { QueryInput } from "@/components/QueryInput";
import { ApiRequestError, postQuery } from "@/lib/api";
import { LAST_TICKET_KEY } from "@/lib/storage";
import type { QueryResponse } from "@/lib/types";

export default function TroubleshootPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);

  async function handleSubmit() {
    setLoading(true);
    setError(null);
    try {
      const response = await postQuery({ query, platform: "windows" });
      setResult(response);
      try {
        sessionStorage.setItem(LAST_TICKET_KEY, query);
      } catch {
        // Storage unavailable (private mode, blocked) — pre-fill is a convenience only.
      }
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">Troubleshoot</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Summarize the ticket as you would for a colleague — not just what the user said.
        </p>
      </div>

      <div className="mb-6">
        <QueryInput
          label="Ticket summary"
          placeholder="e.g. user can't log in to Microsoft 365, says password is wrong"
          value={query}
          onChange={setQuery}
          onSubmit={handleSubmit}
          loading={loading}
          submitLabel="Get guidance"
        />
      </div>

      {error && (
        <p className="mb-6 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-400">
          {error}
        </p>
      )}

      {result && <AnswerBlock {...result} />}
    </div>
  );
}
