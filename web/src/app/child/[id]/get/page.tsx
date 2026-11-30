"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { ItemArt } from "@/components/Art";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { api, ApiError, CLASS_LABEL, CONDITION_LABEL, FEE_PER_ITEM, FEE_SPLIT, fmtDate, naira, type Plan, type PlanLine } from "@/lib/api";
import { useRequire } from "@/lib/session";

const FEE = FEE_PER_ITEM;

export default function GetPage() {
  const { me } = useRequire("parent");
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [paying, setPaying] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!me) return;
    api.plan(Number(id)).then((p) => {
      setPlan(p);
      setPicked(new Set(p.lines.filter((l) => l.best && !l.optional).map((l) => l.best!.listing_id)));
    }).catch((e) => setError(e instanceof ApiError ? e.message : "Couldn't load the list."));
  }, [id, me]);

  const chosen = useMemo(() => plan?.lines.filter((l) => l.best && picked.has(l.best.listing_id)) ?? [], [plan, picked]);
  const subtotal = chosen.reduce((s, l) => s + l.best!.price, 0);
  const newValue = chosen.reduce((s, l) => s + l.new_price, 0);

  if (error) return <div className="mx-auto max-w-3xl px-4 py-8"><ErrorNote>{error}</ErrorNote></div>;
  if (!plan) return <Loading label="Opening the class list…" />;

  const books = plan.lines.filter((l) => l.kind === "book" && !l.optional);
  const uniforms = plan.lines.filter((l) => l.kind === "uniform");
  const optional = plan.lines.filter((l) => l.optional);

  const toggle = (l: PlanLine) => {
    if (!l.best) return;
    const n = new Set(picked);
    if (n.has(l.best.listing_id)) n.delete(l.best.listing_id);
    else n.add(l.best.listing_id);
    setPicked(n);
  };

  const pay = async () => {
    setBusy(true);
    setError(null);
    try {
      const o = await api.order(plan.child_id, chosen.map((l) => l.best!.listing_id));
      router.push(`/tickets?new=${o.id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't reserve. Try again.");
      setPaying(false);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl overflow-x-hidden px-4 pb-40 pt-6">
      <Link href="/home" className="biro-link text-sm">Back home</Link>
      <div className="mt-3">
        <ChalkHeading sub={`${plan.school}. Based on the ${plan.list_session} list until the school confirms the new one.`}>
          {plan.child}&apos;s {CLASS_LABEL[plan.class_level]} list
        </ChalkHeading>
      </div>

      {/* Report card summary */}
      <table className="mt-6 w-full table-fixed overflow-hidden rounded-2xl border border-line bg-paper text-left">
        <caption className="sr-only">Cost summary</caption>
        <thead className="gingham-blue">
          <tr className="text-sm">
            <th className="border-b-2 border-ink/15 px-3 py-2">All new</th>
            <th className="border-b-2 border-l-2 border-ink/15 px-3 py-2">PassItOn</th>
            <th className="border-b-2 border-l-2 border-ink/15 px-3 py-2">Remark</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td className="px-3 py-3 font-sign text-lg text-ink-soft line-through decoration-wine/60 sm:text-xl">{naira(plan.new_total)}</td>
            <td className="border-l-2 border-ink/15 px-3 py-3 font-sign text-lg sm:text-xl">{naira(plan.relay_total)}</td>
            <td className="border-l-2 border-ink/15 px-3 py-3 font-chalk text-xl leading-tight text-leaf sm:text-2xl">Saves {naira(plan.savings)}</td>
          </tr>
        </tbody>
      </table>
      <p className="mt-2 text-sm text-ink-soft">{plan.available} of {plan.required} items are on offer from families at {plan.school.split(",")[0]}.</p>

      <Section title="Books" lines={books} picked={picked} toggle={toggle} />
      {uniforms.length > 0 && <Section title={`Uniform (size ${uniforms[0].size || "not set"})`} lines={uniforms} picked={picked} toggle={toggle} />}
      {optional.length > 0 && <Section title="Optional reading" lines={optional} picked={picked} toggle={toggle} />}

      {/* sticky bag */}
      <div className="fixed inset-x-0 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-30 border-t-2 border-ink/15 bg-paper md:bottom-0">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3">
          <div>
            <p className="font-bold">{chosen.length} item{chosen.length === 1 ? "" : "s"}: {naira(subtotal)}</p>
            <p className="text-sm text-leaf">You save {naira(newValue - subtotal)}</p>
          </div>
          <button className="stitch" disabled={!chosen.length} onClick={() => setPaying(true)}>Reserve</button>
        </div>
      </div>

      {paying && (
        <div role="dialog" aria-labelledby="pay-title" className="fixed inset-0 z-[60] flex items-end bg-ink/50 sm:items-center">
          <div className="w-full rounded-t-2xl bg-paper p-5 sm:mx-auto sm:max-w-md sm:rounded-2xl">
            <p id="pay-title" className="font-sign text-2xl">Reserve {chosen.length} items</p>
            <dl className="mt-4 grid grid-cols-[1fr_auto] gap-y-2">
              <dt>Items from families</dt><dd className="text-right font-bold">{naira(subtotal)}</dd>
              <dt>Service fee ({naira(FEE)} per item)</dt><dd className="text-right font-bold">{naira(FEE * chosen.length)}</dd>
              <dt className="border-t-2 border-dashed border-line pt-2 font-bold">Total</dt>
              <dd className="border-t-2 border-dashed border-line pt-2 text-right font-sign text-xl text-wine">{naira(subtotal + FEE * chosen.length)}</dd>
            </dl>
            <details className="mt-3 text-sm">
              <summary className="cursor-pointer font-bold text-biro">Where the {naira(FEE)} goes</summary>
              <ul className="mt-2 grid gap-1 text-ink-soft">
                <li>{naira(FEE_SPLIT.pta_fund)} to {plan.school}&apos;s PTA fund</li>
                <li>{naira(FEE_SPLIT.delivery_fund)} to deliver donated books to public schools</li>
                <li>{naira(FEE_SPLIT.passiton)} keeps PassItOn running (payments, SMS, hosting)</li>
              </ul>
            </details>
            <p className="mt-4 rounded-md bg-gold-tint px-3 py-2 text-sm">
              Test payment: no money moves in this demo. Your money is held until you collect the items on Swap Day
              {plan.swap_day ? ` (${fmtDate(plan.swap_day)})` : ""}. Not as described? Get a refund within 48 hours.
            </p>
            {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}
            <div className="mt-5 flex gap-3">
              <button className="stitch flex-1" onClick={pay} disabled={busy}>{busy ? "Paying…" : `Pay ${naira(subtotal + FEE * chosen.length)}`}</button>
              <button className="stitch stitch-light" onClick={() => setPaying(false)} disabled={busy}>Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Section({ title, lines, picked, toggle }: { title: string; lines: PlanLine[]; picked: Set<number>; toggle: (l: PlanLine) => void }) {
  // Real school lists run to 40+ titles: group books by subject so the list reads like the school's own.
  const groups = lines.reduce<Record<string, PlanLine[]>>((acc, l) => {
    (acc[l.kind === "uniform" ? "Uniform" : l.subject || "Other"] ??= []).push(l);
    return acc;
  }, {});
  return (
    <section className="mt-8">
      <h2 className="font-sign text-2xl">{title}</h2>
      <div className="mt-3 overflow-hidden rounded-2xl border border-line bg-paper">
        {Object.entries(groups).map(([subject, ls]) => {
          const onOffer = ls.filter((l) => l.best).length;
          const chosen = ls.filter((l) => l.best && picked.has(l.best.listing_id));
          const cost = chosen.reduce((s, l) => s + l.best!.price, 0);
          const single = ls.length === 1 || subject === "Uniform";
          const rows = <ul className={single ? "" : "border-t border-dashed border-line bg-wall/40"}>
            {ls.map((l) => <Line key={l.item_id} l={l} on={!!l.best && picked.has(l.best.listing_id)} toggle={toggle} />)}
          </ul>;
          if (single) return <div key={subject} className="border-b border-line last:border-b-0">{rows}</div>;
          return (
            <details key={subject} className="group border-b border-line last:border-b-0">
              {(
                <summary className="flex cursor-pointer list-none items-center gap-3 px-3 py-3 hover:bg-wall">
                  <ItemArt itemKey="" kind="book" subject={subject} size={34} />
                  <span className="min-w-0 flex-1">
                    <span className="block font-bold">{subject}</span>
                    <span className="block text-sm text-ink-soft">
                      {ls.length} books, {onOffer ? `${onOffer} on offer` : "none on offer yet"}{chosen.length ? `. ${chosen.length} reserved: ${naira(cost)}` : ""}
                    </span>
                  </span>
                  <span className="text-xl text-ink-soft transition-transform group-open:rotate-90" aria-hidden>›</span>
                </summary>
              )}
              {rows}
            </details>
          );
        })}
      </div>
    </section>
  );
}

function Line({ l, on, toggle }: { l: PlanLine; on: boolean; toggle: (l: PlanLine) => void }) {
  return (
    <li className="flex items-center gap-3 border-b border-line px-3 py-3 last:border-b-0">
      <ItemArt itemKey={l.key} kind={l.kind} subject={l.subject} size={42} />
      <div className="min-w-0 flex-1">
        <p className="font-bold leading-snug [overflow-wrap:anywhere]">{l.title}</p>
        <p className="text-sm text-ink-soft">
          {l.kind === "book" ? l.subject : `Size ${l.size}`}
          {l.approval === "not_approved" && <span className="text-wine">. Not on the government&apos;s approved list: check with the school</span>}
          {l.approval === "approved" && <span className="text-leaf">. Government-approved</span>}
        </p>
        {l.best ? (
          <p className="mt-0.5 text-sm">
            <span className="font-bold text-leaf">{naira(l.best.price)}</span>{" "}
            <span className="text-ink-soft line-through">{naira(l.new_price)}</span>{" "}
            <span className="text-ink-soft">{CONDITION_LABEL[l.best.condition].toLowerCase()}, {l.offers} on offer</span>
          </p>
        ) : (
          <p className="mt-0.5 text-sm text-ink-soft">None on offer yet. New: about {naira(l.new_price)}{l.price_is_listed ? " (school price)" : ""}</p>
        )}
      </div>
      {l.best && (
        <button role="checkbox" aria-checked={on} aria-label={`Reserve ${l.title}`} onClick={() => toggle(l)}
          className={`grid h-9 w-9 shrink-0 place-items-center rounded-[5px] border-2 ${on ? "border-wine bg-wine text-white" : "border-ink/40 bg-paper"}`}>
          {on && (
            <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden><path d="M3 9.5 7 13l8-9" stroke="currentColor" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
          )}
        </button>
      )}
    </li>
  );
}
