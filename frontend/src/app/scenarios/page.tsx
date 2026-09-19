import { ScenarioCard } from "@/components/ScenarioCard";
import { getScenarios } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ScenariosPage() {
  const { scenarios } = await getScenarios();

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-xl font-semibold text-gray-900 dark:text-gray-100">Scenarios</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          {scenarios.length} structured Windows/M365 walkthroughs — triage steps and escalation triggers.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {scenarios.map((scenario) => (
          <ScenarioCard key={scenario.id} {...scenario} />
        ))}
      </div>
    </div>
  );
}
