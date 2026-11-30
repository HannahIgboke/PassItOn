/** A hand-painted Nigerian school signboard, with legs. */
export function Signboard({ compact = false }: { compact?: boolean }) {
  return (
    <figure className={`mx-auto ${compact ? "w-full max-w-xs" : "w-full max-w-md"}`} aria-label="PassItOn signboard">
      <div className="relative rounded-[10px] border-[6px] border-wine bg-paper px-5 pb-5 pt-4 text-center shadow-[0_18px_30px_-18px_rgb(37_50_74/0.6)]">
        <div className="absolute inset-1.5 rounded-[5px] border border-wine/30" aria-hidden />
        <p className="text-[11px] font-bold tracking-[0.18em] text-wine">EST. 2026</p>
        <p className={`font-sign leading-none text-wine ${compact ? "mt-1 text-4xl" : "mt-2 text-[3.4rem]"}`}>PassItOn</p>
        <p className="mt-1 font-bold text-ink">Schools Relay</p>
        <div className="relative mx-auto mt-3 w-fit bg-gold px-4 py-1 text-sm font-bold text-ink">
          <span className="absolute -left-2 top-0 h-full w-2 bg-[#e0a526] [clip-path:polygon(100%_0,0_50%,100%_100%)]" aria-hidden />
          Motto: Nothing wasted, everyone learns
          <span className="absolute -right-2 top-0 h-full w-2 bg-[#e0a526] [clip-path:polygon(0_0,100%_50%,0_100%)]" aria-hidden />
        </div>
        {!compact && (
          <p className="mt-3 text-[13px] text-ink-soft">Books, uniforms, sandals and bags</p>
        )}
      </div>
      <div className="mx-auto flex w-[62%] justify-between" aria-hidden>
        <span className="h-10 w-2.5 rounded-b bg-[#3b3f45]" />
        <span className="h-10 w-2.5 rounded-b bg-[#3b3f45]" />
      </div>
    </figure>
  );
}
