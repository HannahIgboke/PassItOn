"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Photo } from "@/components/bits";
import { SiteFooter } from "@/components/SiteFooter";
import { api, naira, type PublicImpact } from "@/lib/api";

const kg = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(1)} tonnes` : `${Math.round(n).toLocaleString()} kg`);

/** One textbook's life, start to finish. A real sequence, so it is numbered by time. */
const JOURNEY = [
  { when: "Sept 2026: JSS 1 starts", what: "A family buys a new JSS 1 Mathematics textbook for ₦4,600.", tag: "" },
  { when: "June 2027: JSS 1 ends", what: "The pupil finishes JSS 1. On PassItOn, the model says the book is very likely to stay on next year's list, so the family lists it at a suggested ₦2,300.", tag: "12.8" },
  { when: "Sept 2027: new JSS 1 starts", what: "On Swap Day, a family whose child is starting JSS 1 collects it at school. One less new book printed; ₦2,300 saved.", tag: "12.5" },
  { when: "2028 and 2029", what: "It passes down twice more. Under the 2026 federal policy, textbooks should last four to six years.", tag: "12.2" },
  { when: "When the list changes", what: "Nobody at the school needs it any more, so PassItOn matches it to a public school that asked for JSS 1 Mathematics.", tag: "12.5" },
];

export default function SdgPage() {
  const [d, setD] = useState<PublicImpact | null>(null);
  useEffect(() => { api.impact().then(setD).catch(() => {}); }, []);
  const t = d?.totals;
  const p = d?.projection;
  const per10k = p ? 10_000 * p.books_per_pupil * p.share_still_on_list : 0;

  const TARGETS = [
    {
      n: "12.2", name: "Use natural resources efficiently",
      plain: "Get more use out of the paper, cotton and energy that have already gone into things we make.",
      we: "Every textbook and uniform passed down is one that doesn't need to be made. A textbook is used for four or five years instead of one.",
      live: t ? `${kg(t.paper_kg)} of paper and ${kg(t.textile_kg)} of fabric kept in use so far` : "",
      scale: p ? `At 10,000 pupils: about ${kg(per10k * p.kg_paper_per_book)} of paper a year` : "",
    },
    {
      n: "12.5", name: "Cut waste through prevention and reuse",
      plain: "Throw away less, mainly by keeping things in use for longer.",
      we: "Books and uniforms move to the class below instead of a cupboard or the bin, and what nobody buys goes to a public school.",
      live: t ? `${t.items_reused.toLocaleString()} items reused, ${kg(t.co2e_kg)} CO₂e avoided` : "",
      scale: p ? `At 10,000 pupils: about ${Math.round(per10k).toLocaleString()} books reused a year` : "",
    },
    {
      n: "12.8", name: "Give people the information to live sustainably",
      plain: "Make sure people know what they need to make a less wasteful choice.",
      we: "Parents see which books will still be needed before they decide to keep, sell or donate, and every school gets a public impact report.",
      live: d ? `Every parent sees a "Very likely / Likely / At risk" label on each book` : "",
      scale: "The model is right about the order of books 77% of the time (AUC 0.77)",
    },
  ];

  return (
    <div>
      <section className="relative overflow-hidden">
        <Photo src="/photos/sdg-hands.jpg" alt="" className="absolute inset-0 rounded-none" />
        <div className="absolute inset-0 bg-gradient-to-r from-black/75 via-black/45 to-black/10" />
        <div className="relative mx-auto max-w-6xl px-4 py-24 text-white sm:px-6 md:py-32">
          <p className="font-semibold text-[#f3c77d]">Sustainable Development Goal 12</p>
          <h1 className="mt-3 max-w-2xl text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl">Responsible consumption, one textbook at a time.</h1>
          <p className="mt-5 max-w-xl text-lg text-white/90">
            SDG 12 asks the world to make less, waste less and use what we have for longer. For a Nigerian family,
            that starts in September, with the school book list.
          </p>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <h2 className="text-4xl font-extrabold tracking-tight">Follow one book</h2>
        <p className="mt-2 max-w-2xl text-lg text-ink-soft">Where each SDG target shows up in a single textbook&apos;s life on PassItOn.</p>
        <ol className="relative mt-10 border-l-2 border-line pl-8">
          {JOURNEY.map((j) => (
            <li key={j.when} className="relative pb-9 last:pb-0">
              <span className="absolute -left-[2.55rem] top-1 h-4 w-4 rounded-full border-4 border-white bg-wine ring-2 ring-wine" />
              <p className="text-sm font-semibold text-gold-ink">{j.when}</p>
              <p className="mt-1 max-w-2xl text-lg">{j.what}</p>
              {j.tag && <a href={`#t${j.tag}`} className="mt-2 inline-block rounded-full bg-wine-tint px-3 py-1 text-sm font-bold text-wine">Target {j.tag}</a>}
            </li>
          ))}
        </ol>
      </section>

      <section className="bg-sand py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-4xl font-extrabold tracking-tight">The three targets PassItOn moves</h2>
          <div className="mt-10 grid gap-6 lg:grid-cols-3">
            {TARGETS.map((x) => (
              <article key={x.n} id={`t${x.n}`} className="scroll-mt-24 rounded-3xl bg-white p-7">
                <p className="text-5xl font-extrabold tracking-tight text-wine">{x.n}</p>
                <h3 className="mt-2 text-xl font-bold">{x.name}</h3>
                <p className="mt-3 text-ink-soft"><span className="font-semibold text-ink">In plain words: </span>{x.plain}</p>
                <p className="mt-3 text-ink-soft"><span className="font-semibold text-ink">What PassItOn does: </span>{x.we}</p>
                <div className="mt-5 space-y-1 border-t border-line pt-4 text-sm">
                  {x.live && <p><span className="font-semibold">So far:</span> {x.live}</p>}
                  {x.scale && <p className="text-ink-soft">{x.scale}</p>}
                </div>
              </article>
            ))}
          </div>
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            <div className="rounded-3xl bg-white p-7">
              <p className="font-bold">It also helps SDG 4, Quality Education</p>
              <p className="mt-2 text-ink-soft">
                Target 4.1 is free, equitable, quality primary and secondary education for every child. Donated books reach public-school
                classrooms where pupils share textbooks, and lower costs help keep children in school.
              </p>
            </div>
            <div className="rounded-3xl bg-white p-7">
              <p className="font-bold">And sits alongside target 12.7</p>
              <p className="mt-2 text-ink-soft">
                12.7 is about sustainable public procurement. Nigeria&apos;s 2026 reusable-textbook policy asks schools to buy books that last
                four to six years. PassItOn is how families and public schools actually get those extra years out of every copy.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <h2 className="text-3xl font-extrabold tracking-tight">How we count</h2>
        <ul className="mt-6 grid gap-4 text-ink-soft md:grid-cols-2">
          <li><span className="font-semibold text-ink">Books reused and naira saved</span> come from real swaps in the app (demo families in this version).</li>
          <li><span className="font-semibold text-ink">Paper</span>: 0.25 kg (primary) to 0.55 kg (senior secondary) per textbook, an estimate.</li>
          <li><span className="font-semibold text-ink">CO₂e per textbook</span>: {d?.factors.kg_co2e_per_book ?? 2.71} kg (Wells et al. 2012, paperback life-cycle study).</li>
          <li><span className="font-semibold text-ink">CO₂e per kg of uniform fabric</span>: {d?.factors.kg_co2e_per_kg_textile ?? 14.1} kg (cotton garment life-cycle study, 2026).</li>
          <li><span className="font-semibold text-ink">Projections</span>: {p ? `${p.books_per_pupil.toFixed(0)} books per JSS pupil, ${Math.round(p.share_still_on_list * 100)}% still on the list, ${naira(p.median_new_price)} median price` : "measured from real school lists"}, from the project notebook.</li>
        </ul>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/impact" className="stitch">See the live impact report</Link>
          <Link href="/start" className="stitch stitch-light">Join PassItOn</Link>
        </div>
      </section>
      <SiteFooter />
    </div>
  );
}
