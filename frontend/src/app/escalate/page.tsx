"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/Button";
import { EscalationNote } from "@/components/EscalationNote";
import { ApiRequestError, postEscalate } from "@/lib/api";
import { LAST_TICKET_KEY } from "@/lib/storage";
import type { EscalateResponse } from "@/lib/types";

export default function EscalatePage() {
  const [description, setDescription] = useState("");
  const [stepsTried, setStepsTried] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<EscalateResponse | null>(null);
  const [prefilled, setPrefilled] = useState(false);

  // Carry the ticket over from Troubleshoot. Read once, then clear so it doesn't
  // reappear stale on a later, unrelated visit.
  useEffect(() => {
    try {
      const lastTicket = sessionStorage.getItem(LAST_TICKET_KEY);
      if (lastTicket) {
        setDescription(lastTicket);
        setPrefilled(true);
        sessionStorage.removeItem(LAST_TICKET_KEY);
      }
    } catch {
      // Storage unavailable — start with an empty form.
    }
  }, []);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!description.trim() || loading) return;

    setLoading(true);
    setError(null);
    try {
      const response = await postEscalate({
        description,
        steps_tried: stepsTried
          .split("\n")
          .map((line) => line.trim())
          .filter(Boolean),
        platform: "windows",
      });
      setResult(response);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">Escalate</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Describe the ticket to get a complexity score and a pre-filled escalation note.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mb-6 space-y-4">
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
          Ticket description
          <textarea
            value={description}
            onChange={(event) => {
              setDescription(event.target.value);
              setPrefilled(false);
            }}
            placeholder="e.g. user locked out of Azure AD, keeps re-locking every few minutes"
            rows={4}
            className="mt-1.5 block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100 dark:placeholder:text-gray-500"
          />
          {prefilled && (
            <span className="mt-1 block text-xs font-normal text-gray-500 dark:text-gray-400">
              Pre-filled from your last Troubleshoot query.
            </span>
          )}
        </label>

        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
          Steps already tried <span className="font-normal text-gray-400">(one per line, optional)</span>
          <textarea
            value={stepsTried}
            onChange={(event) => setStepsTried(event.target.value)}
            placeholder={"Unlocked in Azure AD portal\nReset password"}
            rows={3}
            className="mt-1.5 block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100 dark:placeholder:text-gray-500"
          />
        </label>

        <Button type="submit" disabled={!description.trim() || loading}>
          {loading ? "Working…" : "Assess ticket"}
        </Button>
      </form>

      {error && (
        <p className="mb-6 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-400">
          {error}
        </p>
      )}

      {result && <EscalationNote {...result} />}
    </div>
  );
}
