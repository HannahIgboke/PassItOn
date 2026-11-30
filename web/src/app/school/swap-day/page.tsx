"use client";

import { useState } from "react";

import { Bell, ItemArt } from "@/components/Art";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { api, ApiError, CONDITION_LABEL, naira, type OrderInfo } from "@/lib/api";
import { useRequire } from "@/lib/session";

export default function SwapDay() {
  const { me, refresh } = useRequire("school_admin");
  const [code, setCode] = useState("");
  const [order, setOrder] = useState<OrderInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [dateEdit, setDate] = useState<string | null>(null);
  const [venueEdit, setVenue] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  if (!me?.school) return <Loading />;
  const date = dateEdit ?? me.school.swap_day ?? "";
  const venue = venueEdit ?? me.school.swap_venue;

  const look = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setDone(null);
    setOrder(null);
    if (code.replace(/\D/g, "").length !== 6) return setError("Enter the 6-digit code on the parent's ticket.");
    try {
      setOrder(await api.checkin(code));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't find that code.");
    }
  };

  const confirm = async () => {
    if (!order) return;
    try {
      const o = await api.confirmCheckin(order.id);
      setDone(`Handed over to ${o.buyer}. ${o.items.length} sellers have been paid.`);
      setOrder(null);
      setCode("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't confirm.");
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 pb-10 pt-6">
      <ChalkHeading sub="At the PassItOn table: type the code on the parent's ticket, hand over the items, confirm.">Swap Day check-in</ChalkHeading>

      <div className="mt-6 grid grid-cols-[minmax(0,1fr)] gap-8 md:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
        <section>
          <form onSubmit={look} className="flex gap-2">
            <label className="sr-only" htmlFor="code">Pickup code</label>
            <input id="code" value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric" maxLength={7} placeholder="Code"
              className="min-w-0 flex-1 rounded-2xl border-2 border-line bg-paper px-4 py-3 text-center font-sign text-2xl tracking-[0.3em] focus:border-wine" />
            <button className="stitch">Find</button>
          </form>
          {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}
          {done && (
            <div className="mt-4 flex items-center gap-3 rounded-lg bg-leaf-tint px-4 py-3">
              <Bell size={36} />
              <p className="font-bold text-leaf">{done}</p>
            </div>
          )}
          {order && (
            <div className="mt-4 overflow-hidden rounded-2xl border border-line bg-paper">
              <div className="gingham h-3" aria-hidden />
              <div className="p-4">
                <p className="font-sign text-2xl">{order.buyer}</p>
                <p className="text-ink-soft">For {order.child}. Paid {naira(order.items_total + order.fee)}.</p>
                {order.status === "collected" && <p className="mt-2 font-bold text-wine">Already collected on an earlier visit.</p>}
                <ul className="mt-3 grid gap-2">
                  {order.items.map((it) => (
                    <li key={it.id} className="flex items-center gap-3 border-b border-dashed border-line pb-2">
                      <ItemArt itemKey={it.item_key} kind={it.kind} subject={it.title} size={30} />
                      <span className="flex-1">{it.title}{it.size ? `, ${it.size}` : ""}<span className="block text-sm text-ink-soft">from {it.seller}, {CONDITION_LABEL[it.condition].toLowerCase()}</span></span>
                      <span className="font-bold">{naira(it.price)}</span>
                    </li>
                  ))}
                </ul>
                {order.status !== "collected" && (
                  <button className="stitch stitch-board mt-4 w-full" onClick={confirm}>Items handed over: pay the sellers</button>
                )}
              </div>
            </div>
          )}
        </section>

        <aside>
          <form
            className="rounded-2xl border border-line bg-paper p-4"
            onSubmit={async (e) => {
              e.preventDefault();
              setSaved(false);
              try { await api.setSwapDay(date, venue); await refresh(); setSaved(true); } catch (err) { setError(err instanceof ApiError ? err.message : "Couldn't save."); }
            }}
          >
            <p className="font-sign text-xl">Date and place</p>
            <label className="mt-3 block text-sm font-bold">Date
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="mt-1 w-full rounded-md border-2 border-line px-3 py-2 font-normal" />
            </label>
            <label className="mt-3 block text-sm font-bold">Where and when
              <input value={venue} onChange={(e) => setVenue(e.target.value)} className="mt-1 w-full rounded-md border-2 border-line px-3 py-2 font-normal" />
            </label>
            <button className="stitch stitch-light mt-4 w-full">Save Swap Day</button>
            {saved && <p className="mt-2 text-sm text-leaf">Saved. Parents see the new date on their tickets.</p>}
          </form>
        </aside>
      </div>
    </div>
  );
}
