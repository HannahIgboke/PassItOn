import { CLASS_LABEL, fmtDate, naira, type OrderInfo } from "@/lib/api";

/** Swap Day ticket drawn as a school ID card on a lanyard. */
export function IdCard({ order, highlight = false }: { order: OrderInfo; highlight?: boolean }) {
  const collected = order.status === "collected";
  const initials = order.buyer.replace(/^(mrs|mr|miss|ms|dr)\.?\s+/i, "").split(" ").map((w) => w[0]).slice(0, 2).join("");
  return (
    <article className={`relative mx-auto w-full max-w-sm ${highlight ? "rise" : ""}`} aria-label={`Ticket ${order.pickup_code}`}>
      <div className="mx-auto h-8 w-16 rounded-b-md border-x-4 border-b-4 border-wine/80" aria-hidden />
      <div className={`-mt-1 overflow-hidden rounded-2xl border border-line bg-paper shadow-[0_16px_30px_-18px_rgb(37_50_74/0.6)] ${collected ? "opacity-70" : ""}`}>
        <div className="gingham flex items-center justify-between border-b-2 border-ink/15 px-4 py-2">
          <span className="rounded bg-paper px-2 font-sign text-wine">PassItOn</span>
          <span className="rounded bg-paper px-2 text-xs font-bold">{order.school.short_name}</span>
        </div>
        <div className="flex gap-4 p-4">
          <div className="grid h-20 w-16 shrink-0 place-items-center rounded-md bg-wine-tint font-sign text-2xl text-wine">{initials}</div>
          <div className="min-w-0">
            <p className="font-bold leading-tight">{order.buyer}</p>
            <p className="text-sm text-ink-soft">For {order.child}, {CLASS_LABEL[order.class_level] ?? ""}</p>
            <p className="text-sm text-ink-soft">{order.items.length} items, {naira(order.items_total)}</p>
          </div>
        </div>
        <div className="border-y-2 border-dashed border-line px-4 py-3 text-center">
          <p className="text-xs font-bold text-ink-soft">PICKUP CODE</p>
          <p className="font-sign text-4xl tracking-[0.2em]">{order.pickup_code}</p>
          <div className="mx-auto mt-2 flex h-8 w-48 items-end justify-center gap-[2px]" aria-hidden>
            {order.pickup_code.split("").flatMap((d, i) => [Number(d) % 3 + 1, (Number(d) + i) % 2 + 1, 1]).map((w, i) => (
              <span key={i} className="h-full bg-ink" style={{ width: w * 1.5 }} />
            ))}
          </div>
        </div>
        <div className="px-4 py-3 text-sm">
          {collected ? (
            <p className="font-chalk text-2xl text-leaf">Collected. Enjoy the new term!</p>
          ) : (
            <p>
              <strong>Swap Day: {fmtDate(order.school.swap_day)}</strong>
              <br />
              <span className="text-ink-soft">{order.school.swap_venue}. Show this card at the PassItOn table.</span>
            </p>
          )}
        </div>
      </div>
    </article>
  );
}
