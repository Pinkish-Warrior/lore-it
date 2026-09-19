"use client";

import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { ApiRequestError, postTranslate } from "@/lib/api";
import type { Tone } from "@/lib/types";

const TONES: { value: Tone; label: string; description: string }[] = [
  { value: "patient", label: "Patient", description: "Warm, reassuring, explains what happened" },
  { value: "firm", label: "Firm", description: "Clear and direct, minimal explanation" },
  { value: "brief", label: "Brief", description: "One or two sentences, action only" },
];

export default function TranslatePage() {
  const [technicalText, setTechnicalText] = useState("");
  const [tone, setTone] = useState<Tone>("patient");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [plainText, setPlainText] = useState<string | null>(null);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!technicalText.trim() || loading) return;

    setLoading(true);
    setError(null);
    try {
      const response = await postTranslate({ technical_text: technicalText, tone });
      setPlainText(response.plain_text);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Something went wrong. Try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">Translate</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          Paste a technical explanation, get a user-facing plain English version.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="mb-6 space-y-4">
        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
          Technical explanation
          <textarea
            value={technicalText}
            onChange={(event) => setTechnicalText(event.target.value)}
            placeholder="e.g. The account lockout was triggered by failed Kerberos pre-authentication attempts…"
            rows={4}
            className="mt-1.5 block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100 dark:placeholder:text-gray-500"
          />
        </label>

        <div>
          <span className="mb-1.5 block text-sm font-medium text-gray-700 dark:text-gray-300">Tone</span>
          <div className="flex flex-wrap gap-2">
            {TONES.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => setTone(option.value)}
                title={option.description}
                className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition-colors ${
                  tone === option.value
                    ? "border-blue-600 bg-blue-50 text-blue-700 dark:border-blue-500 dark:bg-blue-950 dark:text-blue-400"
                    : "border-gray-300 text-gray-600 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800"
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        <Button type="submit" disabled={!technicalText.trim() || loading}>
          {loading ? "Working…" : "Translate"}
        </Button>
      </form>

      {error && (
        <p className="mb-6 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700 dark:bg-red-950 dark:text-red-400">
          {error}
        </p>
      )}

      {plainText && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Plain English
          </h3>
          <p className="text-sm text-gray-800 dark:text-gray-200">{plainText}</p>
        </Card>
      )}
    </div>
  );
}
