"use client";

import { CLASS_LABEL, naira, type Forecast } from "@/lib/api";

import { AIBadge } from "./AI";

/** Swap Day forecast: for each class, how much of what the class below needs families can supply, and what the
 *  school bookshop should stock new. Bars: dark = on offer now, light = expected by Swap Day, track = still needed. */
export function ForecastPanel({ data, compact = false }: { data: Forecast; compact?: boolean }) {
  if (!data.classes.length) return <p className="text-ink-soft">No forecast yet: it needs families on both sides of a class.</p>;
  const totalShort = data.classes.reduce((s, c) => s + (c.needed - c.expected), 0);
  const saved = data.classes.reduce((s, c) => s + c.naira_saved_expected, 0);
  return (
    <div>
      <p className="flex flex-wrap items-center gap-2 text-sm text-ink-soft">
        <AIBadge>Forecast</AIBadge>
        Families can supply about {naira(saved)} worth of books by Swap Day. The bookshop should stock about{" "}
        <strong className="text-ink">{totalShort.toLocaleString()} new copies</strong>.
      </p>
      <ul className="mt-4 space-y-3">
        {data.classes.map((c) => (
          <li key={c.class_level}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="font-bold">{CLASS_LABEL[c.class_level]} <span className="font-normal text-ink-soft">({c.families} families moving in)</span></span>
              <span className="tabular-nums text-ink-soft">{Math.round(c.coverage_expected * 100)}% from families</span>
            </div>
            <div className="mt-1 flex h-3 overflow-hidden rounded-full bg-sand-2" role="img"
              aria-label={`${CLASS_LABEL[c.class_level]}: ${c.now} of ${c.needed} copies on offer now, ${c.expected} expected by Swap Day`}>
              <span className="h-full bg-wine" style={{ width: `${(c.now / c.needed) * 100}%` }} />
              <span className="h-full bg-wine/40" style={{ width: `${(Math.max(0, c.expected - c.now) / c.needed) * 100}%` }} />
            </div>
            {!compact && c.short_books.length > 0 && (
              <details className="mt-1.5 text-sm">
                <summary className="cursor-pointer text-ink-soft">Order these new ({c.needed - c.expected} copies in all)</summary>
                <ul className="mt-1 space-y-0.5 pl-4">
                  {c.short_books.map((b) => (
                    <li key={b.title} className="flex justify-between gap-3"><span className="truncate">{b.title}</span><span className="tabular-nums font-semibold">{b.short}</span></li>
                  ))}
                </ul>
              </details>
            )}
          </li>
        ))}
      </ul>
      <p className="mt-3 flex items-center gap-4 text-xs text-ink-soft">
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm bg-wine" />On offer now</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm bg-wine/40" />Expected by Swap Day</span>
        <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm bg-sand-2" />To buy new</span>
      </p>
    </div>
  );
}
