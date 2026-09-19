import Link from "next/link";
import type { ReactNode } from "react";

import { Card } from "@/components/ui/Card";

interface FeatureCardProps {
  href: string;
  title: string;
  description: string;
  icon: ReactNode;
}

export function FeatureCard({ href, title, description, icon }: FeatureCardProps) {
  return (
    <Link href={href}>
      <Card className="h-full transition-colors hover:border-blue-300 dark:hover:border-blue-700">
        <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-blue-50 text-blue-600 dark:bg-blue-950 dark:text-blue-400">
          {icon}
        </div>
        <h3 className="mb-1 text-base font-semibold text-gray-900 dark:text-gray-100">{title}</h3>
        <p className="text-sm text-gray-500 dark:text-gray-400">{description}</p>
      </Card>
    </Link>
  );
}
