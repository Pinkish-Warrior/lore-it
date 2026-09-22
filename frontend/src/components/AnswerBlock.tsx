import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { StepList } from "@/components/StepList";
import type { Confidence, QueryResponse } from "@/lib/types";

const CONFIDENCE_TONE: Record<Confidence, "success" | "warning" | "danger"> = {
  high: "success",
  medium: "warning",
  low: "danger",
};

export function AnswerBlock({ answer, steps, escalate_if, sources, confidence, note }: QueryResponse) {
  // Low confidence with no steps means the KB didn't cover the ticket — any
  // sources are just the nearest articles, not ones the answer drew on.
  const noMatch = confidence === "low" && steps.length === 0;

  return (
    <div className="space-y-4">
      <Card>
        <div className="mb-3 flex items-center justify-between gap-3">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Answer
          </h3>
          <Badge tone={CONFIDENCE_TONE[confidence]}>{confidence} confidence</Badge>
        </div>
        <p className="text-sm text-gray-800 dark:text-gray-200">{answer}</p>
      </Card>

      {note && (
        <Card className="border-amber-200 bg-amber-50 dark:border-amber-900 dark:bg-amber-950">
          <p className="text-sm text-amber-800 dark:text-amber-300">{note}</p>
        </Card>
      )}

      {steps.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Steps
          </h3>
          <StepList steps={steps} />
        </Card>
      )}

      {escalate_if.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Escalate if
          </h3>
          <ul className="space-y-1.5">
            {escalate_if.map((condition, index) => (
              <li key={index} className="flex gap-2 text-sm text-gray-700 dark:text-gray-300">
                <span className="text-amber-600 dark:text-amber-400">•</span>
                {condition}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {sources.length > 0 && (
        <Card>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            {noMatch ? "Closest article — not a match" : "Sources"}
          </h3>
          <ul className="space-y-2">
            {sources.map((source) => (
              <li key={source.article_id} className="flex items-center justify-between text-sm">
                <span className="text-gray-700 dark:text-gray-300">
                  {source.article_id} — {source.title}
                </span>
                <Badge tone={source.verification_status === "verified" ? "success" : "warning"}>
                  {source.verification_status}
                </Badge>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
