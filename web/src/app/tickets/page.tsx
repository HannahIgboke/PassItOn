"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { ItemArt } from "@/components/Art";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { IdCard } from "@/components/IdCard";
import { api, ApiError, CLASS_LABEL, CONDITION_LABEL, naira, type ListingInfo, type OrderInfo } from "@/lib/api";
import { useRequire } from "@/lib/session";

const CACHE = "pio-tickets";
const STATUS: Record<string, { label: string; tone: string }> = {
  available: { label: "On offer", tone: "text-ink-soft" },
  reserved: { label: "Reserved: bring it to Swap Day", tone: "text-wine font-bold" },
  collected: { label: "Collected, you've been paid", tone: "text-leaf" },
  donated: { label: "Donating", tone: "text-leaf" },
  delivered: { label: "Delivered to a public school", tone: "text-leaf font-bold" },
};

export default function TicketsPage() {
  return (
    <Suspense>
      <Tickets />
    </Suspense>
  );
}

function Tickets() {
  const { me, refresh } = useRequire("parent");
  const params = useSearchParams();
  const fresh = Number(params.get("new") || 0);
  const [orders, setOrders] = useState<OrderInfo[] | null>(null);
  const [listings, setListings] = useState<ListingInfo[] | null>(null);
  const [offline, setOffline] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api.myOrders().then((o) => {
      setOrders(o);
      try { localStorage.setItem(CACHE, JSON.stringify(o)); } catch { /* full */ }
    }).catch(() => {
      try {
        const cached = localStorage.getItem(CACHE);
        if (cached) { setOrders(JSON.parse(cached)); setOffline(true); }
      } catch { /* ignore */ }
    });
    api.myListings().then(setListings).catch(() => {});
  };
  useEffect(() => {
    if (me) load();
  }, [me]);

  const withdraw = async (l: ListingInfo) => {
    setError(null);
    try {
      await api.withdraw(l.id);
      load();
      refresh();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't withdraw that item.");
    }
  };

  if (!me || orders === null) return <Loading />;
  const active = orders.filter((o) => o.status !== "collected");
  const past = orders.filter((o) => o.status === "collected");

  return (
    <div className="mx-auto max-w-3xl px-4 pb-10 pt-6">
      <ChalkHeading sub="Show your card at the PassItOn table on Swap Day. It works without data once you've opened it here.">
        Your Swap Day tickets
      </ChalkHeading>
      {offline && <p className="mt-3 rounded-md bg-gold-tint px-3 py-2 text-sm">You&apos;re offline. Showing the tickets saved on this phone.</p>}

      {fresh > 0 && (
        <p className="mt-6 text-center font-chalk text-3xl text-leaf">Reserved! Here&apos;s your ticket.</p>
      )}
      <div className="mt-6 grid gap-10 sm:grid-cols-2">
        {active.length === 0 && <p className="text-ink-soft">No reservations yet. Open your child&apos;s list on the home screen to reserve items.</p>}
        {active.map((o) => (
          <div key={o.id}>
            <IdCard order={o} highlight={o.id === fresh} />
            <details className="mx-auto mt-3 max-w-sm">
              <summary className="cursor-pointer font-bold">What you&apos;re collecting ({o.items.length})</summary>
              <ul className="mt-2 grid gap-1 text-sm">
                {o.items.map((it) => (
                  <li key={it.id} className="flex justify-between gap-3 border-b border-dashed border-line py-1">
                    <span>{it.title}{it.size ? `, ${it.size}` : ""} <span className="text-ink-soft">from {it.seller}</span></span>
                    <span className="font-bold">{naira(it.price)}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-sm text-leaf">You saved {naira(o.saved)} against buying new.</p>
            </details>
          </div>
        ))}
      </div>

      {past.length > 0 && (
        <p className="mt-8 text-sm text-ink-soft">{past.length} earlier ticket{past.length === 1 ? "" : "s"} collected.</p>
      )}

      <section className="mt-12">
        <h2 className="font-sign text-2xl">What you&apos;re passing on</h2>
        {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}
        {listings && listings.length === 0 && <p className="mt-2 text-ink-soft">Nothing yet. Tick what your child finished with from the home screen.</p>}
        {!!listings?.length && <ul className="ruled mt-3 rounded-2xl border border-line bg-paper">
          {listings?.map((l) => (
            <li key={l.id} className="flex min-h-[3.25rem] items-center gap-3 px-3 py-1">
              <ItemArt itemKey={l.item_key} kind={l.kind} subject={l.title} size={30} />
              <div className="min-w-0 flex-1">
                <p className="truncate font-bold">{l.title}</p>
                <p className={`text-sm ${STATUS[l.status]?.tone}`}>
                  {STATUS[l.status]?.label}
                  <span className="text-ink-soft">{l.donate ? "" : `, ${naira(l.price)}`}, {CONDITION_LABEL[l.condition].toLowerCase()}, {CLASS_LABEL[l.class_level]}</span>
                </p>
              </div>
              {(l.status === "available" || (l.status === "donated" && !l.request_id)) && (
                <button onClick={() => withdraw(l)} className="text-sm font-bold text-ink-soft hover:text-wine">Withdraw</button>
              )}
            </li>
          ))}
        </ul>}
      </section>
    </div>
  );
}
