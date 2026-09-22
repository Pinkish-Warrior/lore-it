import Link from "next/link";

const NAV_LINKS = [
  { href: "/troubleshoot", label: "Troubleshoot" },
  { href: "/escalate", label: "Escalate" },
  { href: "/translate", label: "Translate" },
  { href: "/scenarios", label: "Scenarios" },
];

// Phase 3 platforms — visual placeholders only, not interactive. See CLAUDE.md
// "Frontend — key design decisions": do not build a real platform switcher yet.
const DISABLED_PLATFORMS = ["macOS", "Linux"];

export function Header() {
  return (
    <header className="border-b border-gray-200 bg-white dark:border-gray-800 dark:bg-gray-900">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-6 py-4">
        <Link href="/" className="text-lg font-semibold text-gray-900 dark:text-gray-100">
          Lore-IT
        </Link>

        <nav className="flex flex-wrap items-center gap-1">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="rounded-md px-3 py-1.5 text-sm font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-gray-100"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="flex items-center gap-1.5">
          <span className="rounded-full bg-sky-50 px-2.5 py-0.5 text-xs font-medium text-sky-700 dark:bg-sky-950 dark:text-sky-400">
            Windows
          </span>
          {DISABLED_PLATFORMS.map((platform) => (
            <span
              key={platform}
              className="cursor-not-allowed rounded-full bg-gray-100 px-2.5 py-0.5 text-xs font-medium text-gray-400 dark:bg-gray-800 dark:text-gray-600"
              title="Coming in a later phase"
            >
              {platform}
            </span>
          ))}
        </div>
      </div>
    </header>
  );
}
