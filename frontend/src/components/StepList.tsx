interface StepListProps {
  steps: string[];
}

export function StepList({ steps }: StepListProps) {
  if (steps.length === 0) return null;

  return (
    <ol className="space-y-2">
      {steps.map((step, index) => (
        <li key={index} className="flex gap-3 text-sm text-gray-700 dark:text-gray-300">
          <span className="flex h-5 w-5 flex-none items-center justify-center rounded-full bg-blue-600 text-xs font-semibold text-white">
            {index + 1}
          </span>
          <span className="pt-0.5">{step}</span>
        </li>
      ))}
    </ol>
  );
}
