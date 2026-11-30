"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Loading } from "@/components/bits";
import { api, naira, type Projection, type PublicImpact } from "@/lib/api";

const STEPS = [
  { pupils: 135, label: "One school's JSS classes (3 classes of 45)" },
  { pupils: 1_000, label: "About 7 schools" },
  { pupils: 10_000, label: "A city's worth of schools" },
  { pupils: 100_000, label: "A state's worth" },
  { pupils: 1_000_000, label: "One million pupils" },
];

/** "If more schools did this": projected from measurements on real school lists, not from demo activity. */
function ProjectionCard({ basis, split }: { basis: Projection; split: PublicImpact["fee_split"] }) {
  const [i, setI] = useState(1);
  const pupils = STEPS[i].pupils;
  const books = pupils * basis.books_per_pupil * basis.share_still_on_list;
  const saved = books * basis.median_new_price * (1 - basis.resale_share);
  const earned = books * basis.median_new_price * basis.resale_share;
  const fmt = (n: number) => n >= 1e9 ? `₦${(n / 1e9).toFixed(1)}bn` : n >= 1e6 ? `₦${(n / 1e6).toFixed(1)}m` : naira(n);
  const tonnes = (kg: number) => kg >= 1000 ? `${(kg / 1000).toLocaleString("en-NG", { maximumFractionDigits: 1 })} tonnes` : `${Math.round(kg)} kg`;
  const rows: [string, string][] = [
    ["Books passed down instead of bought new", Math.round(books).toLocaleString()],
    ["Saved by families buying", fmt(saved)],
    ["Earned back by families passing on", fmt(earned)],
    ["Paper kept in use", tonnes(books * basis.kg_paper_per_book)],
    ["CO₂e avoided", tonnes(books * basis.kg_co2e_per_book)],
    ["Raised for PTA funds", fmt(books * split.pta_fund)],
    ["Set aside to deliver donated books", fmt(books * split.delivery_fund)],
  ];
  return (
    <section className="mt-10 overflow-hidden rounded-xl border border-line bg-paper">
      <div className="border-b-2 border-ink/15 px-6 py-5">
        <h2 className="font-sign text-3xl leading-tight">What it adds up to</h2>
        <p className="text-ink-soft">
          Projected from real school lists, not demo activity: a JSS pupil needs about {basis.books_per_pupil.toFixed(0)} textbooks,
          {" "}{Math.round(basis.share_still_on_list * 100)}% of them are still on the list the next year, and the median new
          price is {naira(basis.median_new_price)}. Books only; uniforms would add more.
        </p>
      </div>
      <div className="px-6 py-5">
        <label className="block">
          <span className="font-bold">Pupils getting hand-me-downs: <span className="font-sign text-xl text-wine">{pupils.toLocaleString()}</span></span>
          <input type="range" min={0} max={STEPS.length - 1} step={1} value={i} onChange={(e) => setI(Number(e.target.value))}
            className="mt-3 w-full accent-[var(--wine)]" aria-valuetext={`${pupils.toLocaleString()} pupils`} />
          <span className="text-sm text-ink-soft">{STEPS[i].label}</span>
        </label>
        <dl className="mt-5 grid gap-x-8 gap-y-3 sm:grid-cols-2">
          {rows.map(([k, v]) => (
            <div key={k} className="flex items-baseline justify-between gap-3 border-b border-dashed border-line pb-2">
              <dt>{k}</dt>
              <dd className="font-sign text-xl text-wine tabular-nums">{v}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-xs text-ink-soft">{basis.source} Re-run the notebook to update these numbers.</p>
      </div>
    </section>
  );
}

export default function ImpactPage() {
  const [d, setD] = useState<PublicImpact | null>(null);
  useEffect(() => { api.impact().then(setD).catch(() => {}); }, []);
  if (!d) return <Loading label="Adding up the report…" />;
  const t = d.totals;

  const rows: [string, string, string][] = [
    ["Items passed on", t.items_reused.toLocaleString(), `${t.books} books, ${t.uniforms} uniform items`],
    ["Saved by families", naira(t.naira_saved), "against buying the same items new"],
    ["Paper kept in use", `${t.paper_kg} kg`, "books that didn't need reprinting"],
    ["Textiles kept in use", `${t.textile_kg} kg`, "uniforms, sandals and bags"],
    ["CO₂e avoided", `${Math.round(t.co2e_kg).toLocaleString()} kg`, "from published life-cycle studies"],
    ["Books delivered to public schools", t.donated.toLocaleString(), `${d.requests.books_requested.toLocaleString()} requested so far`],
  ];

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <div className="overflow-hidden rounded-xl border border-line bg-paper">
        <div className="gingham h-5" aria-hidden />
        <div className="flex flex-wrap items-end justify-between gap-4 border-b-2 border-ink/15 px-6 py-5">
          <div>
            <p className="font-chalk text-2xl text-wine">PassItOn</p>
            <h1 className="font-sign text-4xl leading-tight">Termly impact report</h1>
            <p className="text-ink-soft">{t.schools} schools, {t.families} families. Activity so far, including demo families while we pilot.</p>
          </div>
          <p className="font-chalk text-xl text-ink-soft">SDG 12: responsible consumption</p>
        </div>
        <table className="w-full text-left">
          <caption className="sr-only">Impact so far</caption>
          <thead className="text-sm text-ink-soft"><tr><th className="px-6 py-2 font-normal">Subject</th><th className="px-3 py-2 font-normal">Score</th><th className="hidden px-6 py-2 font-normal sm:table-cell">Remark</th></tr></thead>
          <tbody>
            {rows.map(([k, v, r]) => (
              <tr key={k} className="border-t border-line">
                <th scope="row" className="px-6 py-3 font-bold">{k}</th>
                <td className="px-3 py-3 font-sign text-2xl text-wine">{v}</td>
                <td className="hidden px-6 py-3 font-chalk text-lg text-biro sm:table-cell">{r}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="border-t-2 border-ink/15 px-6 py-4">
          <p className="font-bold">By school</p>
          <ul className="mt-2 grid gap-2 sm:grid-cols-2">
            {d.by_school.map((s) => (
              <li key={s.school.id} className="flex items-center gap-3">
                <span className="grid h-9 w-9 place-items-center rounded font-sign text-white" style={{ background: s.school.colour }}>{s.school.short_name[0]}</span>
                <span><span className="block font-bold leading-tight">{s.school.short_name}</span><span className="text-sm text-ink-soft">{s.items_reused} items, {naira(s.naira_saved)} saved</span></span>
              </li>
            ))}
          </ul>
        </div>
        <p className="border-t border-line px-6 py-3 text-sm text-ink-soft">
          {d.requests.pupils_waiting.toLocaleString()} public-school pupils are still waiting for books.{" "}
          <Link href="/start?as=parent" className="biro-link">Pass yours on</Link>
        </p>
      </div>
      <ProjectionCard basis={d.projection} split={d.fee_split} />
      <div className="mt-4 text-xs text-ink-soft">
        <p>
          CO₂e: {d.factors.kg_co2e_per_book} kg per new textbook not printed, {d.factors.kg_co2e_per_kg_textile} kg per kg of
          new uniform not made. Book and garment weights are our estimates.
        </p>
        <ul className="mt-1 list-disc pl-5">{d.sources.map((s) => <li key={s}>{s}</li>)}</ul>
      </div>
    </div>
  );
}
