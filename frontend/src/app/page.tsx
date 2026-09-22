import { FeatureCard } from "@/components/FeatureCard";

const FEATURES = [
  {
    href: "/troubleshoot",
    title: "Troubleshoot",
    description: "Plain-English query in, structured steps out — backed by the Windows knowledge base.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-5 w-5">
        <path strokeLinecap="round" strokeLinejoin="round" d="M11 3a8 8 0 100 16 8 8 0 000-16zM21 21l-4.35-4.35" />
      </svg>
    ),
  },
  {
    href: "/escalate",
    title: "Escalate",
    description: "Describe the ticket, get a complexity score and a pre-filled escalation note.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-5 w-5">
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 19V5M5 12l7-7 7 7" />
      </svg>
    ),
  },
  {
    href: "/translate",
    title: "Translate",
    description: "Turn a technical explanation into plain English the user can actually follow.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-5 w-5">
        <path strokeLinecap="round" strokeLinejoin="round" d="M7 8h10M7 12h6m-6 4h10M4 4h16v16H4z" />
      </svg>
    ),
  },
  {
    href: "/scenarios",
    title: "Scenarios",
    description: "25 structured Windows/M365 walkthroughs — triage steps and escalation triggers.",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} className="h-5 w-5">
        <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h7" />
      </svg>
    ),
  },
];

export default function Home() {
  return (
    <div>
      <div className="mb-8">
        <h1 className="text-2xl font-semibold text-gray-900 dark:text-gray-100">Lore-IT</h1>
        <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
          A cache empties. Lore accumulates. Pick a feature to get started.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {FEATURES.map((feature) => (
          <FeatureCard key={feature.href} {...feature} />
        ))}
      </div>
    </div>
  );
}
