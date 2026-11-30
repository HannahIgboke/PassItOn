/** Page heading: a large, quiet title with an optional line under it, or over a photo. */
export function ChalkHeading({ children, sub, photo }: { children: React.ReactNode; sub?: React.ReactNode; photo?: string }) {
  if (photo) {
    return (
      <div className="relative overflow-hidden rounded-3xl">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={photo} alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="photo-shade absolute inset-0" />
        <div className="relative px-6 pb-6 pt-28 text-white sm:pt-36">
          <h1 className="font-sign text-3xl leading-tight sm:text-4xl">{children}</h1>
          {sub && <p className="mt-2 max-w-2xl text-white/90">{sub}</p>}
        </div>
      </div>
    );
  }
  return (
    <div>
      <h1 className="font-sign text-3xl leading-tight sm:text-4xl">{children}</h1>
      {sub && <p className="mt-2 max-w-2xl text-ink-soft">{sub}</p>}
    </div>
  );
}

/** A card for notices and highlights. */
export function Notice({ children, className = "" }: { children: React.ReactNode; tilt?: number; className?: string }) {
  return <div className={`notice rounded-2xl px-5 py-4 ${className}`}>{children}</div>;
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="grid place-items-center py-16 text-center" aria-busy="true">
      <div className="flex gap-1.5" aria-hidden>
        {[0, 1, 2].map((i) => (
          <span key={i} className="h-2.5 w-2.5 animate-bounce rounded-full bg-wine" style={{ animationDelay: `${i * 120}ms` }} />
        ))}
      </div>
      <p className="mt-3 text-ink-soft">{label}</p>
    </div>
  );
}

export function ErrorNote({ children }: { children: React.ReactNode }) {
  return (
    <p role="alert" className="rounded-xl border-l-4 border-alert bg-alert-tint px-4 py-3 text-ink">
      {children}
    </p>
  );
}

/** Small label chip. */
export function NameLabel({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return (
    <span className={`inline-block rounded-full bg-wine-tint px-2.5 py-0.5 text-xs font-bold text-wine ${className}`}>
      {children}
    </span>
  );
}

/** A photo with an optional caption. */
export function Photo({ src, alt, className = "", caption, position }: { src: string; alt: string; className?: string; caption?: string; position?: string }) {
  return (
    <figure className={`${className.includes("absolute") ? "" : "relative "}overflow-hidden rounded-3xl bg-sand ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} className="h-full w-full object-cover" style={position ? { objectPosition: position } : undefined} loading="lazy" />
      {caption && <figcaption className="absolute bottom-3 left-3 rounded-full bg-black/55 px-3 py-1 text-xs text-white">{caption}</figcaption>}
    </figure>
  );
}
