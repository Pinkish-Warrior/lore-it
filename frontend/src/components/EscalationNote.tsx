"use client";

import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import type { Complexity, EscalateResponse, Recommendation } from "@/lib/types";

const COMPLEXITY_TONE: Record<Complexity, "success" | "warning" | "danger"> = {
  low: "success",
  medium: "warning",
  high: "danger",
};

const RECOMMENDATION_LABEL: Record<Recommendation, string> = {
  resolve: "Resolve at L1",
  escalate: "Escalate",
  "escalate-urgent": "Escalate — urgent",
};

export function EscalationNote({
  complexity,
  recommendation,
  reason,
  escalation_note,
  capture_before_escalating,
}: EscalateResponse) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(escalation_note);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API can be unavailable (e.g. insecure context) — fail silently, the text is still selectable.
    }
  }

  return (
    <div className="space-y-4">
      <Card>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <Badge tone={COMPLEXITY_TONE[complexity]}>{complexity} complexity</Badge>
          <Badge tone={recommendation === "resolve" ? "success" : "danger"}>
            {RECOMMENDATION_LABEL[recommendation]}
          </Badge>
        </div>
        <p className="text-sm text-gray-800 dark:text-gray-200">{reason}</p>
      </Card>

      <Card>
        <div className="mb-3 flex items-center justify-between gap-3">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Escalation note
          </h3>
          <Button variant="secondary" onClick={handleCopy} className="text-xs">
            {copied ? "Copied" : "Copy"}
          </Button>
        </div>
        <p className="whitespace-pre-wrap text-sm text-gray-800 dark:text-gray-200">{escalation_note}</p>
      </Card>

      {capture_before_escalating.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Capture before escalating
          </h3>
          <ul className="space-y-1.5">
            {capture_before_escalating.map((item, index) => (
              <li key={index} className="flex gap-2 text-sm text-gray-700 dark:text-gray-300">
                <span className="text-blue-600 dark:text-blue-400">•</span>
                {item}
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
