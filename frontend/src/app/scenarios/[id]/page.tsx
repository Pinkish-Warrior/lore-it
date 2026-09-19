import { notFound } from "next/navigation";

import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { ApiRequestError, getScenario } from "@/lib/api";

export const dynamic = "force-dynamic";

const VERIFICATION_TONE = {
  verified: "success",
  unverified: "warning",
  failed: "danger",
} as const;

export default async function ScenarioDetailPage({ params }: { params: { id: string } }) {
  let scenario;
  try {
    scenario = await getScenario(params.id);
  } catch (err) {
    if (err instanceof ApiRequestError && err.code === "HTTP_404") notFound();
    throw err;
  }

  return (
    <div className="space-y-4">
      <div>
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-gray-400 dark:text-gray-500">
            {scenario.article_id} · #{scenario.number}
          </span>
          <Badge tone={VERIFICATION_TONE[scenario.verification_status]}>
            {scenario.verification_status}
          </Badge>
          <Badge tone="neutral">{scenario.difficulty}</Badge>
        </div>
        <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">{scenario.title}</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">{scenario.category}</p>
      </div>

      {scenario.verification_status !== "verified" && (
        <Card className="border-amber-200 bg-amber-50 dark:border-amber-900 dark:bg-amber-950">
          <p className="text-sm text-amber-800 dark:text-amber-300">
            This article hasn&apos;t been tested on a real Windows device yet. Treat it as a starting point,
            not confirmed guidance.
          </p>
        </Card>
      )}

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Symptoms
        </h2>
        <ul className="space-y-1.5">
          {scenario.symptoms.map((symptom, index) => (
            <li key={index} className="flex gap-2 text-sm text-gray-700 dark:text-gray-300">
              <span className="text-blue-600 dark:text-blue-400">•</span>
              {symptom}
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Environment
        </h2>
        <dl className="grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-gray-400 dark:text-gray-500">OS</dt>
            <dd className="text-gray-800 dark:text-gray-200">{scenario.environment.os}</dd>
          </div>
          <div>
            <dt className="text-gray-400 dark:text-gray-500">Identity</dt>
            <dd className="text-gray-800 dark:text-gray-200">{scenario.environment.identity}</dd>
          </div>
          <div>
            <dt className="text-gray-400 dark:text-gray-500">Apps</dt>
            <dd className="text-gray-800 dark:text-gray-200">{scenario.environment.apps.join(", ")}</dd>
          </div>
          <div>
            <dt className="text-gray-400 dark:text-gray-500">User type</dt>
            <dd className="text-gray-800 dark:text-gray-200">{scenario.environment.user_type}</dd>
          </div>
        </dl>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Root cause
        </h2>
        <p className="text-sm text-gray-800 dark:text-gray-200">{scenario.root_cause}</p>
      </Card>

      <Card>
        <h2 className="mb-4 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Resolution
        </h2>
        <div className="space-y-4">
          {scenario.resolution.map((path) => (
            <div key={path.path}>
              <h3 className="mb-2 text-sm font-semibold text-gray-900 dark:text-gray-100">{path.path}</h3>
              <ol className="space-y-2">
                {path.steps.map((step, index) => (
                  <li key={index} className="flex gap-3 text-sm text-gray-700 dark:text-gray-300">
                    <span className="flex h-5 w-5 flex-none items-center justify-center rounded-full bg-blue-600 text-xs font-semibold text-white">
                      {index + 1}
                    </span>
                    <span className="pt-0.5">{step}</span>
                  </li>
                ))}
              </ol>
            </div>
          ))}
        </div>
      </Card>

      {scenario.workaround && (
        <Card>
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
            Workaround
          </h2>
          <p className="text-sm text-gray-800 dark:text-gray-200">{scenario.workaround}</p>
        </Card>
      )}

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Escalate if
        </h2>
        <ul className="space-y-1.5">
          {scenario.escalate_if.map((condition, index) => (
            <li key={index} className="flex gap-2 text-sm text-gray-700 dark:text-gray-300">
              <span className="text-amber-600 dark:text-amber-400">•</span>
              {condition}
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Capture before escalating
        </h2>
        <ul className="space-y-1.5">
          {scenario.capture_before_escalating.map((item, index) => (
            <li key={index} className="flex gap-2 text-sm text-gray-700 dark:text-gray-300">
              <span className="text-blue-600 dark:text-blue-400">•</span>
              {item}
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-gray-500 dark:text-gray-400">
          Plain language
        </h2>
        <p className="text-sm text-gray-800 dark:text-gray-200">{scenario.plain_language}</p>
      </Card>

      <div className="flex flex-wrap gap-1.5">
        {scenario.tags.map((tag) => (
          <Badge key={tag} tone="neutral">
            {tag}
          </Badge>
        ))}
      </div>
    </div>
  );
}
