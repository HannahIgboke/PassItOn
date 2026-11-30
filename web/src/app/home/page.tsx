"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { AddChild } from "@/components/AddChild";
import { AIBadge } from "@/components/AI";
import { FilmButton } from "@/components/Film";
import { LaunchMeter } from "@/components/LaunchMeter";
import { Loading } from "@/components/bits";
import { api, CLASS_LABEL, fmtDate, naira, type ChildInfo, type PassOn, type Plan } from "@/lib/api";
import { useRequire } from "@/lib/session";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export default function ParentHome() {
  const { me, loading, refresh } = useRequire("parent");
  const [adding, setAdding] = useState(false);

  if (loading || !me) return <Loading />;
  const first = me.name.replace(/^(mrs|mr|miss|ms|dr|chief|alhaji|hajiya)\.?\s+/i, "").split(" ")[0];
  const school = me.children[0]?.school;

  return (
    <div className="mx-auto max-w-4xl px-4 pb-24 pt-6 sm:px-6">
      {/* Photo header */}
      <section className="relative overflow-hidden rounded-3xl">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/photos/pupil-portrait.jpg" alt="" className="absolute inset-0 h-full w-full object-cover object-[50%_25%]" />
        <div className="photo-shade absolute inset-0" />
        <div className="relative px-6 pb-6 pt-32 text-white sm:pt-40">
          <p className="text-white/85">{greeting()}, {first}</p>
          <h1 className="mt-1 text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl">
            {school?.swap_day ? `Swap Day is ${fmtDate(school.swap_day)}` : "Ready for the new term"}
          </h1>
          {school && <p className="mt-1 text-white/85">{school.swap_venue}, <Link href={`/schools/${school.slug}`} className="underline underline-offset-4">{school.short_name}</Link></p>}
        </div>
      </section>

      <dl className="mt-4 grid grid-cols-3 gap-3">
        {[
          ["Earned", naira(me.wallet.earned)],
          ["Waiting for Swap Day", naira(me.wallet.pending)],
          ["Items on offer", String(me.wallet.listed)],
        ].map(([k, v]) => (
          <div key={k} className="rounded-2xl bg-sand px-4 py-3">
            <dt className="text-xs font-semibold text-ink-soft sm:text-sm">{k}</dt>
            <dd className="mt-0.5 text-xl font-extrabold sm:text-2xl">{v}</dd>
          </div>
        ))}
      </dl>

      {me.children.length === 0 || adding ? (
        <div className="mt-8">
          {me.children.length === 0 && (
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <p className="text-lg">Add your child to see what they need for September, and what you can pass on.</p>
              <FilmButton name="parents" label="See it step by step" className="!shadow-none ring-1 ring-line" />
            </div>
          )}
          <AddChild onDone={() => { setAdding(false); refresh(); }} onCancel={me.children.length ? () => setAdding(false) : undefined} />
        </div>
      ) : (
        <>
          {[...new Map(me.children.map((c) => [c.school.id, c.school])).values()]
            .filter((s) => s.status === "starting")
            .map((s) => (
              <div key={s.id} className="mt-6">
                <p className="mb-2 font-semibold text-gold-ink">Help {s.short_name} get going</p>
                <LaunchMeter school={s} families={s.families ?? 0} />
              </div>
            ))}
          <div className="mt-8 grid gap-6">
            {me.children.map((c, i) => <ChildCard key={c.id} child={c} index={i} />)}
          </div>
          <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
            <button onClick={() => setAdding(true)} className="biro-link">Add another child</button>
            <FilmButton name="parents" label="See it step by step" className="!shadow-none ring-1 ring-line" />
          </div>
        </>
      )}
    </div>
  );
}

function ChildCard({ child, index }: { child: ChildInfo; index: number }) {
  const [plan, setPlan] = useState<Plan | null>(null);
  const [give, setGive] = useState<PassOn | null>(null);

  useEffect(() => {
    api.plan(child.id).then(setPlan).catch(() => {});
    api.passOn(child.id).then(setGive).catch(() => {});
  }, [child.id]);

  const move = child.finished_class ? `${CLASS_LABEL[child.finished_class]} to ${CLASS_LABEL[child.next_class]}` : `Starting ${CLASS_LABEL[child.next_class]}`;

  return (
    <article className="rise overflow-hidden rounded-3xl border border-line" style={{ ["--i" as string]: index }}>
      <header className="flex items-center justify-between gap-3 px-6 pb-2 pt-5">
        <div>
          <h2 className="text-2xl font-extrabold tracking-tight">{child.name}</h2>
          <p className="text-sm text-ink-soft">{child.school.short_name}</p>
        </div>
        <span className="rounded-full bg-wine-tint px-3 py-1 text-sm font-semibold text-wine">{move}</span>
      </header>

      <div className="grid gap-3 p-3 sm:grid-cols-2">
        <section id="get" className="flex flex-col rounded-2xl bg-sand p-5">
          <h3 className="font-semibold text-ink-soft">Get for {CLASS_LABEL[child.next_class]}</h3>
          {plan ? (
            <>
              <p className="mt-1 text-3xl font-extrabold tracking-tight text-wine">Save {naira(plan.savings)}</p>
              <p className="mt-1 text-sm text-ink-soft">
                {plan.available} of {plan.required} items available from families. New {naira(plan.new_total)}, with PassItOn {naira(plan.relay_total)}.
              </p>
            </>
          ) : <div className="mt-2 h-16 animate-pulse rounded-xl bg-sand-2" />}
          <Link href={`/child/${child.id}/get`} className="stitch w-full [margin-top:1.25rem]">See {child.name}&apos;s list</Link>
        </section>

        <section id="give" className="flex flex-col rounded-2xl bg-gold-tint p-5">
          <h3 className="font-semibold text-ink-soft">Pass on {child.finished_class ? CLASS_LABEL[child.finished_class] : ""}</h3>
          {give ? (
            give.lines.length ? (
              <>
                <p className="mt-1 text-3xl font-extrabold tracking-tight text-gold-ink">Earn up to {naira(give.potential)}</p>
                <p className="mt-1 text-sm text-ink-soft">{give.families_waiting} families in the class below need these. Or donate to a public school.</p>
                {(() => {
                  const books = give.lines.filter((l) => l.kind === "book");
                  const ok = books.filter((l) => l.keep !== "at_risk").length;
                  return books.length ? (
                    <p className="mt-2 flex flex-wrap items-center gap-1.5 text-sm"><AIBadge>Prediction</AIBadge> {ok} of {books.length} books likely to stay on next year&apos;s list</p>
                  ) : null;
                })()}
              </>
            ) : <p className="mt-2 text-ink-soft">{give.note ?? "Nothing to pass on yet."}</p>
          ) : <div className="mt-2 h-16 animate-pulse rounded-xl bg-sand-2" />}
          {!!give?.lines.length && <Link href={`/child/${child.id}/give`} className="stitch stitch-gold w-full [margin-top:1.25rem]">Tick what you have</Link>}
        </section>
      </div>
    </article>
  );
}
