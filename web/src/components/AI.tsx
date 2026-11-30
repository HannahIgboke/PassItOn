"use client";

import { useState } from "react";

export type Why = { text: string; effect: number | null; feature: string };

/** Marks anything produced by PassItOn's AI or models, so people can see where it is working for them. */
export function AIBadge({ children = "AI", title }: { children?: React.ReactNode; title?: string }) {
  return (
    <span title={title} className="inline-flex items-center gap-1 rounded-full bg-[#ecebff] px-2 py-0.5 text-[11px] font-bold text-[#4338ca]">
      <svg width="11" height="11" viewBox="0 0 24 24" aria-hidden fill="currentColor">
        <path d="M12 2l1.8 5.6L19.5 9l-5.7 1.8L12 16.5l-1.8-5.7L4.5 9l5.7-1.4zM19 14l.9 2.6 2.6.9-2.6.9L19 21l-.9-2.6-2.6-.9 2.6-.9z" />
      </svg>
      {children}
    </span>
  );
}

/** "Why?" for a model prediction: the main signals that pushed this book's score up or down. */
export function WhyList({ why, chance }: { why: Why[]; chance: number }) {
  const [open, setOpen] = useState(false);
  if (!why?.length) return null;
  return (
    <span className="block">
      <button type="button" onClick={(e) => { e.stopPropagation(); setOpen((o) => !o); }} aria-expanded={open}
        className="mt-1 inline-flex items-center gap-1.5 text-xs font-semibold text-[#4338ca] hover:underline">
        <AIBadge>{Math.round(chance * 100)}%</AIBadge> Why?
      </button>
      {open && (
        <span className="mt-1.5 block rounded-xl bg-[#f5f5ff] px-3 py-2 text-xs text-ink">
          <span className="block font-semibold">Chance it&apos;s on next year&apos;s list: {Math.round(chance * 100)}%. Main reasons:</span>
          {why.map((w) => (
            <span key={w.text} className="mt-1 flex items-start gap-1.5">
              <span aria-hidden className={w.effect === null ? "text-ink-soft" : w.effect > 0 ? "text-leaf" : "text-alert"}>
                {w.effect === null ? "•" : w.effect > 0 ? "▲" : "▼"}
              </span>
              <span>{w.text}{w.effect !== null && <span className="text-ink-soft"> ({w.effect > 0 ? "+" : "−"}{Math.abs(Math.round(w.effect * 100))} points)</span>}</span>
            </span>
          ))}
        </span>
      )}
    </span>
  );
}
