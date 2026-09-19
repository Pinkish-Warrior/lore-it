"use client";

import { FormEvent } from "react";

import { Button } from "@/components/ui/Button";

interface QueryInputProps {
  label: string;
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  loading?: boolean;
  submitLabel?: string;
  rows?: number;
}

export function QueryInput({
  label,
  placeholder,
  value,
  onChange,
  onSubmit,
  loading = false,
  submitLabel = "Submit",
  rows = 4,
}: QueryInputProps) {
  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (!value.trim() || loading) return;
    onSubmit();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
        {label}
        <textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          rows={rows}
          className="mt-1.5 block w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-900 placeholder:text-gray-400 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500 dark:border-gray-700 dark:bg-gray-900 dark:text-gray-100 dark:placeholder:text-gray-500"
        />
      </label>
      <Button type="submit" disabled={!value.trim() || loading}>
        {loading ? "Working…" : submitLabel}
      </Button>
    </form>
  );
}
