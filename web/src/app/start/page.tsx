"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { ErrorNote, Photo } from "@/components/bits";
import { api, ApiError, type Role } from "@/lib/api";
import { homeFor, useSession } from "@/lib/session";

const ROLES: { id: Role; label: string; hint: string; photo: string }[] = [
  { id: "parent", label: "Parent or guardian", hint: "Get and pass on books and uniforms", photo: "/photos/pupil-portrait.jpg" },
  { id: "school_admin", label: "School or PTA", hint: "Run Swap Day and see your school's numbers", photo: "/photos/pta-office.jpg" },
  { id: "receiver", label: "Public school head", hint: "Request donated books for your pupils", photo: "/photos/public-school.jpg" },
];

const DEMO = [
  { phone: "08010000001", label: "Mrs Folake Adebayo", note: "Parent of Tolu (JSS 1) and Kemi (SS 1), Goodness and Mercy Secondary School" },
  { phone: "08010000002", label: "Alhaji Ibrahim Bello", note: "PTA chair, Goodness and Mercy Secondary School" },
  { phone: "08010000003", label: "Mrs Halima Musa", note: "Head teacher asking for books, Kaduna South" },
];

export default function StartPage() {
  return (
    <Suspense>
      <Start />
    </Suspense>
  );
}

function Start() {
  const params = useSearchParams();
  const router = useRouter();
  const { me, signIn } = useSession();
  const [role, setRole] = useState<Role | null>((params.get("as") as Role) || null);
  const invitedSchool = params.get("school");
  useEffect(() => {
    if (!invitedSchool) return;
    try { localStorage.setItem("pio-school", invitedSchool); } catch { /* private mode */ }
  }, [invitedSchool]);
  const [phone, setPhone] = useState("");
  const [step, setStep] = useState<"phone" | "code">("phone");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [isNew, setIsNew] = useState(false);
  const [devCode, setDevCode] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (me) router.replace(homeFor(me.role));
  }, [me, router]);

  const send = async (p = phone) => {
    setError(null);
    setBusy(true);
    try {
      const r = await api.start(p);
      setIsNew(r.is_new);
      setDevCode(r.dev_code);
      setStep("code");
      setCode("");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't send a code.");
    } finally {
      setBusy(false);
    }
  };

  const verify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (code.replace(/\D/g, "").length !== 6) return setError("Enter the 6-digit code.");
    if (isNew && !name.trim()) return setError("Tell us your name.");
    if (isNew && !role) return setError("Choose who you are first.");
    setBusy(true);
    try {
      const r = await api.verify({ phone, code: code.replace(/\D/g, ""), name, role: role ?? "parent" });
      signIn(r.token, r.user);
      router.replace(homeFor(r.user.role));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't sign you in.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto grid max-w-6xl gap-10 px-4 py-10 sm:px-6 md:grid-cols-[1.1fr_1fr]">
      <div className="order-2 md:order-1">
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight">Sign in with your phone number</h1>
        <p className="mt-2 text-ink-soft">No password to remember. We send a 6-digit code.</p>

        {step === "phone" ? (
          <form
            className="mt-8 grid gap-6"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <fieldset>
              <legend className="font-bold">I am a…</legend>
              <div className="mt-3 grid gap-3">
                {ROLES.map((r) => (
                  <label key={r.id}
                    className={`flex cursor-pointer items-center gap-4 rounded-2xl border-2 bg-paper p-3 ${role === r.id ? "border-wine bg-wine-tint/50" : "border-line hover:border-ink/30"}`}>
                    <input type="radio" name="role" value={r.id} checked={role === r.id} onChange={() => setRole(r.id)} className="sr-only" />
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={r.photo} alt="" className="h-14 w-14 flex-none rounded-xl object-cover" />
                    <span>
                      <span className="block font-bold">{r.label}</span>
                      <span className="block text-sm text-ink-soft">{r.hint}</span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>
            <label className="block">
              <span className="font-bold">Phone number</span>
              <input value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="tel" autoComplete="tel"
                placeholder="0803 123 4567"
                className="mt-2 w-full rounded-xl border-2 border-line bg-paper px-4 py-3 text-lg tracking-wide focus:border-wine focus:outline-none" />
            </label>
            {error && <ErrorNote>{error}</ErrorNote>}
            <button className="stitch w-full sm:w-auto" disabled={busy}>{busy ? "Sending…" : "Send my code"}</button>
          </form>
        ) : (
          <form className="mt-8 grid gap-6" onSubmit={verify}>
            <p>
              We sent a code to <strong>{phone}</strong>.{" "}
              <button type="button" onClick={() => setStep("phone")} className="biro-link">Change number</button>
            </p>
            {devCode && (
              <p className="rounded-lg bg-gold-tint px-4 py-3 text-sm">
                Demo mode: SMS isn&apos;t connected yet, so here&apos;s your code: <strong className="tracking-widest">{devCode}</strong>
              </p>
            )}
            <label className="block">
              <span className="font-bold">6-digit code</span>
              <input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric" autoComplete="one-time-code" autoFocus
                maxLength={7} placeholder="••••••"
                className="mt-2 w-full rounded-xl border-2 border-line bg-paper px-4 py-3 text-center text-3xl font-bold tracking-[0.5em] focus:border-wine focus:outline-none" />
            </label>
            {isNew && (
              <label className="block">
                <span className="font-bold">Your name</span>
                <input value={name} onChange={(e) => setName(e.target.value)} autoComplete="name" placeholder="e.g. Mrs Ngozi Eze"
                  className="mt-2 w-full rounded-xl border-2 border-line bg-paper px-4 py-3 focus:border-wine focus:outline-none" />
              </label>
            )}
            {error && <ErrorNote>{error}</ErrorNote>}
            <div className="flex flex-wrap gap-3">
              <button className="stitch" disabled={busy}>{busy ? "Checking…" : "Sign in"}</button>
              <button type="button" onClick={() => send()} className="stitch stitch-light" disabled={busy}>Send a new code</button>
            </div>
          </form>
        )}
      </div>

      <aside className="order-1 md:order-2">
        <Photo src="/photos/parents-chat.jpg" alt="Three parents outside a school gate, laughing and comparing their phones" className="hidden aspect-[4/3] md:block" />
        <div className="rounded-3xl bg-sand p-5 md:-mt-16 md:ml-6 md:mr-6 md:relative md:bg-white md:shadow-[0_24px_50px_-28px_rgb(22_36_29/0.6)]">
          <p className="text-lg font-bold">Judges and visitors</p>
          <p className="mt-1 text-sm text-ink-soft">Try PassItOn as one of our demo users. Tap a name, then sign in with the code shown.</p>
          <ul className="mt-4 grid gap-2">
            {DEMO.map((d) => (
              <li key={d.phone}>
                <button
                  onClick={() => {
                    setPhone(d.phone);
                    send(d.phone);
                  }}
                  className="w-full rounded-xl border border-line bg-paper px-4 py-2.5 text-left hover:border-wine"
                >
                  <span className="font-bold">{d.label}</span>
                  <span className="block text-sm text-ink-soft">{d.note}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </aside>
    </div>
  );
}
