"use client";

import { type SchoolInfo } from "@/lib/api";

/**
 * The class register: one box per family a school needs before swaps really work.
 * A box gets a biro tick when a family joins. Solves the cold start in plain sight: parents see how close
 * their school is and share the invite.
 */
export function LaunchMeter({ school, families, compact = false }: { school: SchoolInfo; families: number; compact?: boolean }) {
  const target = school.launch_target || 25;
  const ready = families >= target;
  const shown = Math.min(families, target);
  const link = typeof window !== "undefined" ? `${window.location.origin}/start?as=parent&school=${school.slug}` : "";
  const message = ready
    ? `${school.short_name} parents: we pass books and uniforms down to the class below on PassItOn, at about half price. Join here: ${link}`
    : `${school.short_name} parents: I've put our school on PassItOn so we can pass last year's books and uniforms to the class below at about half price. We need ${target - families} more families to get swaps going. Join here: ${link}`;

  return (
    <div className="rounded-2xl border-2 border-line bg-paper p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-bold">
          {ready ? `${families} families at ${school.short_name} are on PassItOn` : `${families} of ${target} families have joined`}
        </p>
        {!ready && <p className="text-sm text-ink-soft">Swaps work well from {target} families</p>}
      </div>
      {!compact && (
        <div role="img" aria-label={`${shown} of ${target} register boxes ticked`}
          className="mt-3 grid grid-cols-[repeat(auto-fill,minmax(22px,1fr))] gap-1">
          {Array.from({ length: target }, (_, i) => (
            <span key={i} className={`grid aspect-square place-items-center rounded-[3px] border ${i < shown ? "border-biro/50 bg-biro/5" : "border-line"}`}>
              {i < shown && (
                <svg viewBox="0 0 20 20" className="h-4 w-4" aria-hidden>
                  <path d="M3 11 L8 15 L17 4" fill="none" stroke="var(--biro)" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              )}
            </span>
          ))}
        </div>
      )}
      {!ready && (
        <a className="stitch stitch-light mt-3 text-sm" target="_blank" rel="noreferrer"
          href={`https://wa.me/?text=${encodeURIComponent(message)}`}>Invite parents on WhatsApp</a>
      )}
    </div>
  );
}
