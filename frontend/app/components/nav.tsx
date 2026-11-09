import Link from "next/link";

import { NavLinks } from "./nav-links";

export function Nav() {
  return (
    <nav className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
      <div className="mx-auto flex h-14 max-w-7xl items-center gap-8 px-6">
        <Link href="/" className="flex items-center gap-2.5">
          <span className="flex h-7 w-7 items-center justify-center rounded-md bg-indigo-600 text-xs font-bold text-white">
            IR
          </span>
          <span className="text-[15px] font-semibold tracking-tight text-slate-900 dark:text-white">InfraRenew AI</span>
        </Link>
        <NavLinks />
        <div className="ml-auto flex items-center gap-2">
          {/* V1 uses simulated infrastructure data only (CLAUDE.md) - stated, never hidden. */}
          <span className="hidden items-center gap-1.5 rounded-full border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 sm:inline-flex dark:border-slate-700 dark:text-slate-300">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
            Simulated data
          </span>
        </div>
      </div>
    </nav>
  );
}
