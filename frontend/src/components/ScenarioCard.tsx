import Link from "next/link";

import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import type { Difficulty, ScenarioSummary } from "@/lib/types";

const DIFFICULTY_TONE: Record<Difficulty, "info" | "warning"> = {
  beginner: "info",
  intermediate: "warning",
};

export function ScenarioCard({ id, number, title, category, tags, difficulty }: ScenarioSummary) {
  return (
    <Link href={`/scenarios/${id}`}>
      <Card className="h-full transition-colors hover:border-blue-300 dark:hover:border-blue-700">
        <div className="mb-2 flex items-center justify-between gap-2">
          <span className="text-xs font-medium text-gray-400 dark:text-gray-500">#{number}</span>
          <Badge tone={DIFFICULTY_TONE[difficulty]}>{difficulty}</Badge>
        </div>
        <h3 className="mb-1 text-sm font-semibold text-gray-900 dark:text-gray-100">{title}</h3>
        <p className="mb-3 text-xs text-gray-500 dark:text-gray-400">{category}</p>
        <div className="flex flex-wrap gap-1.5">
          {tags.slice(0, 3).map((tag) => (
            <Badge key={tag} tone="neutral">
              {tag}
            </Badge>
          ))}
        </div>
      </Card>
    </Link>
  );
}
