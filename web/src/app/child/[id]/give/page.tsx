"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { ItemArt } from "@/components/Art";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { api, ApiError, CLASS_LABEL, CONDITION_HINT, CONDITION_LABEL, naira, type Condition, type PassLine, type PassOn } from "@/lib/api";
import { useRequire } from "@/lib/session";
import { AIBadge, WhyList } from "@/components/AI";

type Pick = { condition: Condition; donate: boolean };

const KEEP_COPY: Record<PassLine["keep"], { text: string; tone: string }> = {
  very_likely: { text: "Very likely on next year's list", tone: "text-leaf" },
  likely: { text: "Likely on next year's list", tone: "text-ink-soft" },
  at_risk: { text: "At risk: the school often changes this subject's books", tone: "text-alert" },
};

export default function GivePage() {
  const { me } = useRequire("parent");
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [data, setData] = useState<PassOn | null>(null);
  const [picks, setPicks] = useState<Record<number, Pick>>({});
  const [open, setOpen] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<{ for_sale: number; donated: number; value: number } | null>(null);

  useEffect(() => {
    if (!me) return;
    api.passOn(Number(id)).then((d) => {
      setData(d);
      const pre: Record<number, Pick> = {};
      d.lines.forEach((l) => { if (l.listing) pre[l.item_id] = { condition: l.listing.condition, donate: l.listing.donate }; });
      setPicks(pre);
    }).catch((e) => setError(e instanceof ApiError ? e.message : "Couldn't load."));
  }, [id, me]);

  const total = useMemo(() => {
    if (!data) return 0;
    return data.lines.reduce((s, l) => (picks[l.item_id] && !picks[l.item_id].donate ? s + l.prices[picks[l.item_id].condition] : s), 0);
  }, [data, picks]);

  if (error && !data) return <div className="mx-auto max-w-3xl px-4 py-8"><ErrorNote>{error}</ErrorNote></div>;
  if (!data) return <Loading label="Opening last year's list…" />;
  if (!data.lines.length) return <div className="mx-auto max-w-3xl px-4 py-8"><p>{data.note}</p><Link href="/home" className="biro-link">Back home</Link></div>;

  const count = Object.keys(picks).length;
  const donating = Object.values(picks).filter((p) => p.donate).length;

  const tick = (l: PassLine) => {
    const n = { ...picks };
    if (n[l.item_id]) {
      delete n[l.item_id];
      setOpen(null);
    } else {
      n[l.item_id] = { condition: "good", donate: l.keep === "at_risk" };
      setOpen(l.item_id);
    }
    setPicks(n);
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const r = await api.savePassOn(data.child_id, Object.entries(picks).map(([item_id, p]) => ({ item_id: Number(item_id), condition: p.condition, donate: p.donate })));
      setDone(r);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't save.");
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <div className="mx-auto max-w-xl px-4 py-10 text-center">
        <p className="font-chalk text-3xl text-wine">Well done!</p>
        <h1 className="font-sign text-4xl leading-tight">{done.for_sale} items on offer, {done.donated} donated</h1>
        <p className="mt-3 text-lg text-ink-soft">
          Families in {CLASS_LABEL[data.class_level]} next session can now reserve them. You&apos;ll get a WhatsApp message when
          someone does. Bring everything to Swap Day; you&apos;re paid when each item is collected.
        </p>
        <p className="mt-4 font-chalk text-3xl text-leaf">Up to {naira(done.value)} coming your way</p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <button className="stitch" onClick={() => router.push("/tickets")}>See what I&apos;m passing on</button>
          <Link href="/home" className="stitch stitch-light">Back home</Link>
        </div>
      </div>
    );
  }

  const sections: [string, PassLine[]][] = [
    ["Books", data.lines.filter((l) => l.kind === "book")],
    ["Uniform", data.lines.filter((l) => l.kind === "uniform")],
  ];

  return (
    <div className="mx-auto max-w-3xl px-4 pb-40 pt-6">
      <Link href="/home" className="biro-link text-sm">Back home</Link>
      <div className="mt-3">
        <ChalkHeading sub={`Tick what you still have from ${CLASS_LABEL[data.class_level]}. ${data.families_waiting} families in the class below need these.`}>
          What did {data.child} finish with?
        </ChalkHeading>
      </div>
      {(() => {
        const books = data.lines.filter((l) => l.kind === "book");
        if (!books.length) return null;
        const n = (k: PassLine["keep"]) => books.filter((l) => l.keep === k).length;
        return (
          <div className="mt-5 rounded-2xl border border-[#dcdafc] bg-[#f7f7ff] px-5 py-4">
            <p className="flex flex-wrap items-center gap-2 font-semibold"><AIBadge>Prediction</AIBadge> Will these books still be needed next year?</p>
            <p className="mt-1 text-sm text-ink-soft">
              PassItOn&apos;s model, trained on how real school lists change, checked {books.length} books:{" "}
              <strong className="text-leaf">{n("very_likely")} very likely</strong>, <strong className="text-ink">{n("likely")} likely</strong> and{" "}
              <strong className="text-alert">{n("at_risk")} at risk</strong> of leaving the list. Pass on the likely ones first, and tap
              {" "}&quot;Why?&quot; under any book to see the reasons.
            </p>
          </div>
        );
      })()}

      {sections.map(([title, lines]) => lines.length > 0 && (
        <section key={title} className="mt-8">
          <h2 className="font-sign text-2xl">{title}</h2>
          <div className="mt-3 overflow-hidden rounded-2xl border border-line bg-paper">
            {Object.entries(lines.reduce<Record<string, PassLine[]>>((acc, l) => {
              (acc[l.kind === "uniform" ? "Uniform" : l.subject || "Other"] ??= []).push(l);
              return acc;
            }, {})).map(([subject, ls]) => {
              const ticked = ls.filter((l) => picks[l.item_id]).length;
              const single = ls.length === 1 || subject === "Uniform";
              const risk = ls.every((l) => l.keep === "at_risk");
              const rows = <ul className={single ? "" : "border-t border-dashed border-line bg-wall/40"}>
                {ls.map((l) => <GiveLine key={l.item_id} l={l} p={picks[l.item_id]} open={open === l.item_id} tick={tick}
                  setOpen={setOpen} setPick={(v) => setPicks({ ...picks, [l.item_id]: v })} />)}
              </ul>;
              if (single) return <div key={subject} className="border-b border-line last:border-b-0">{rows}</div>;
              return (
                <details key={subject} open={ticked > 0} className="group border-b border-line last:border-b-0">
                  {(
                    <summary className="flex cursor-pointer list-none items-center gap-3 px-3 py-3 hover:bg-wall">
                      <ItemArt itemKey="" kind="book" subject={subject} size={34} />
                      <span className="min-w-0 flex-1">
                        <span className="block font-bold">{subject}</span>
                        <span className={`block text-sm ${risk ? "text-wine" : "text-ink-soft"}`}>
                          {ls.length} books{ticked ? `, ${ticked} ticked` : ""}{risk ? ". The school often changes these" : ""}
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
      ))}

      {error && <div className="mt-4"><ErrorNote>{error}</ErrorNote></div>}

      <div className="fixed inset-x-0 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-30 border-t-2 border-ink/15 bg-paper md:bottom-0">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 py-3">
          <div>
            <p className="font-bold">{count} item{count === 1 ? "" : "s"} ticked{donating ? `, ${donating} to donate` : ""}</p>
            <p className="text-sm text-wine">Could earn {naira(total)}</p>
          </div>
          <button className="stitch stitch-board" disabled={!count || busy} onClick={save}>{busy ? "Saving…" : "Pass them on"}</button>
        </div>
      </div>
    </div>
  );
}

function GiveLine({ l, p, open, tick, setOpen, setPick }: {
  l: PassLine; p: Pick | undefined; open: boolean; tick: (l: PassLine) => void; setOpen: (id: number | null) => void; setPick: (p: Pick) => void;
}) {
  const locked = !!l.listing && !["available", "donated"].includes(l.listing.status);
  return (
    <li className={`border-b border-line last:border-b-0 ${p ? "bg-gold-tint/40" : ""}`}>
      <div className="flex items-center gap-3 px-3 py-3">
        <button role="checkbox" aria-checked={!!p} aria-label={`I have ${l.title}`} disabled={locked} onClick={() => tick(l)}
          className={`grid h-9 w-9 shrink-0 place-items-center rounded-[5px] border-2 ${p ? "border-board bg-board text-white" : "border-ink/40 bg-paper"} disabled:opacity-40`}>
          {p && <svg width="18" height="18" viewBox="0 0 18 18" aria-hidden><path d="M3 9.5 7 13l8-9" stroke="currentColor" strokeWidth="2.6" fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>}
        </button>
        <ItemArt itemKey={l.key} kind={l.kind} subject={l.subject} size={40} />
        <button className="min-w-0 flex-1 text-left" onClick={() => (p ? setOpen(open ? null : l.item_id) : tick(l))}>
          <span className="block font-bold leading-snug [overflow-wrap:anywhere]">{l.title}</span>
          <span className={`block text-sm ${KEEP_COPY[l.keep].tone}`}>
            {l.kind === "uniform" ? `Size ${l.size}. Uniforms rarely change.` : KEEP_COPY[l.keep].text}
          </span>
          <span className="block text-sm text-ink-soft">
            {locked ? `Already ${l.listing!.status}` : p ? (p.donate ? "Donating to a public school" : `${CONDITION_LABEL[p.condition]}: ${naira(l.prices[p.condition])}`) : `About ${naira(l.prices.good)} in good condition`}
          </span>
        </button>
      </div>
      {l.kind === "book" && <div className="-mt-2 pb-2 pl-[6.75rem] pr-3"><WhyList why={l.why} chance={l.keep_p} /></div>}
      {p && open && !locked && (
        <div className="grid gap-3 px-4 pb-4 pl-[4.5rem]">
          <fieldset>
            <legend className="text-sm font-bold">Condition</legend>
            <div className="mt-1 grid gap-1.5">
              {(["like_new", "good", "fair"] as Condition[]).map((c) => (
                <label key={c} className={`flex cursor-pointer items-center justify-between gap-3 rounded border-2 px-3 py-2 ${p.condition === c && !p.donate ? "border-board bg-paper" : "border-line bg-paper/70"}`}>
                  <input type="radio" name={`c-${l.item_id}`} className="sr-only" checked={p.condition === c && !p.donate} onChange={() => setPick({ condition: c, donate: false })} />
                  <span><span className="font-bold">{CONDITION_LABEL[c]}</span><span className="block text-xs text-ink-soft">{CONDITION_HINT[c]}</span></span>
                  <span className="font-sign text-lg">{naira(l.prices[c])}</span>
                </label>
              ))}
              <label className={`flex cursor-pointer items-center justify-between gap-3 rounded border-2 px-3 py-2 ${p.donate ? "border-leaf bg-leaf-tint" : "border-line bg-paper/70"}`}>
                <input type="radio" name={`c-${l.item_id}`} className="sr-only" checked={p.donate} onChange={() => setPick({ ...p, donate: true })} />
                <span><span className="font-bold">Donate it</span><span className="block text-xs text-ink-soft">Goes to a public school that asked for it</span></span>
                <span className="font-chalk text-xl text-leaf">free</span>
              </label>
            </div>
          </fieldset>
          <p className="text-xs text-ink-soft">Suggested from the new price, its condition, and {l.demand} families needing it against {l.supply} already on offer.</p>
        </div>
      )}
    </li>
  );
}
