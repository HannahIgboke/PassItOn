"use client";

import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { api, ApiError, type ChatTurn } from "@/lib/api";
import { useSession } from "@/lib/session";

const STARTERS: Record<string, string[]> = {
  visitor: ["How does PassItOn work?", "What does it cost?", "My school isn't on PassItOn"],
  parent: ["When is Swap Day?", "How much can I earn from Tolu's books?", "What is the ₦200 fee for?"],
  school_admin: ["How do I set up Swap Day?", "How do I upload next year's list?", "Where does the PTA fund come from?"],
  receiver: ["How do I ask for books?", "When will my books arrive?", "Who pays for delivery?"],
};

type Msg = ChatTurn & { voice?: boolean; offline?: boolean };

/** "Ask PassItOn": a helper that answers by text or voice, from any page. */
export function Helper({ raised }: { raised: boolean }) {
  const path = usePathname();
  const { me } = useSession();
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [rec, setRec] = useState<MediaRecorder | null>(null);
  const [error, setError] = useState<string | null>(null);
  const chunks = useRef<Blob[]>([]);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy]);

  if (path === "/start") return null;
  const starters = STARTERS[me?.role ?? "visitor"] ?? STARTERS.visitor;
  const history = (list: Msg[]) => list.map(({ role, text }) => ({ role, text }));

  function speak(t: string) {
    try {
      const u = new SpeechSynthesisUtterance(t.replace(/[*_#]/g, ""));
      const v = speechSynthesis.getVoices().find((x) => /en-(NG|GB|ZA)/.test(x.lang)) ?? null;
      if (v) u.voice = v;
      u.rate = 1;
      speechSynthesis.cancel();
      speechSynthesis.speak(u);
    } catch { /* no speech synthesis */ }
  }

  async function ask(q: string) {
    if (!q.trim() || busy) return;
    const next: Msg[] = [...msgs, { role: "user", text: q.trim() }];
    setMsgs(next);
    setText("");
    setBusy(true);
    setError(null);
    try {
      const r = await api.chat(history(next), path);
      setMsgs([...next, { role: "assistant", text: r.reply, offline: r.offline }]);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't reach the helper.");
    } finally {
      setBusy(false);
    }
  }

  async function toggleMic() {
    if (rec) { rec.stop(); return; }
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const type = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg"].find((t) => MediaRecorder.isTypeSupported?.(t));
      const r = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
      chunks.current = [];
      r.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
      r.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setRec(null);
        const blob = new Blob(chunks.current, { type: r.mimeType || "audio/webm" });
        const pending: Msg[] = [...msgs, { role: "user", text: "Voice note…", voice: true }];
        setMsgs(pending);
        setBusy(true);
        try {
          const res = await api.chatVoice(blob, history(msgs), path);
          const asked: Msg = { role: "user", text: res.heard ? `“${res.heard}” (voice)` : "Voice note", voice: true };
          setMsgs([...msgs, asked, { role: "assistant", text: res.reply, offline: res.offline }]);
          speak(res.reply);
        } catch (e) {
          setMsgs(msgs);
          setError(e instanceof ApiError ? e.message : "Couldn't send your voice note.");
        } finally {
          setBusy(false);
        }
      };
      r.start();
      setRec(r);
      setTimeout(() => r.state === "recording" && r.stop(), 60_000);
    } catch {
      setError("Allow the microphone to ask by voice, or type your question.");
    }
  }

  const overBar = path.startsWith("/child/");   // pages with a sticky action bar at the bottom
  const bottom = overBar ? "bottom-[calc(11rem+env(safe-area-inset-bottom))] md:bottom-28"
    : raised ? "bottom-[calc(5.5rem+env(safe-area-inset-bottom))] md:bottom-6" : "bottom-6";

  return (
    <>
      {!open && (
        <button onClick={() => setOpen(true)}
          aria-label="Ask PassItOn"
          className={`fixed right-4 z-40 flex h-14 w-14 items-center justify-center gap-2 rounded-full bg-ink font-semibold text-white sm:h-auto sm:w-auto sm:px-4 sm:py-3 shadow-[0_14px_30px_-12px_rgb(22_36_29/0.7)] hover:bg-wine sm:right-6 ${bottom}`}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
            <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" strokeLinejoin="round" />
          </svg>
          <span className="hidden sm:inline">Ask PassItOn</span>
        </button>
      )}
      {open && (
        <section role="dialog" aria-label="Ask PassItOn"
          className={`fixed inset-x-3 z-50 flex max-h-[min(36rem,calc(100dvh-7rem))] flex-col overflow-hidden rounded-3xl border border-line bg-white shadow-[0_30px_60px_-20px_rgb(22_36_29/0.5)] sm:inset-x-auto sm:right-6 sm:w-[24rem] ${bottom}`}>
          <header className="flex items-center justify-between bg-board px-5 py-4 text-white">
            <div>
              <p className="font-bold">Ask PassItOn</p>
              <p className="text-sm text-white/75">Type, or tap the mic and speak</p>
            </div>
            <button onClick={() => { setOpen(false); try { speechSynthesis.cancel(); } catch { /* none */ } }}
              aria-label="Close" className="grid h-9 w-9 place-items-center rounded-full hover:bg-white/10">
              <svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2" aria-hidden><path d="M6 6l12 12M18 6L6 18" /></svg>
            </button>
          </header>
          <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4" aria-live="polite">
            {msgs.length === 0 && (
              <div>
                <p className="text-ink-soft">Hello{me ? `, ${me.name.split(" ").slice(-1)[0]}` : ""}. Ask me anything about PassItOn, in English, Pidgin, Hausa, Yoruba or Igbo.</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {starters.map((s) => (
                    <button key={s} onClick={() => ask(s)} className="rounded-full border border-line px-3 py-1.5 text-left text-sm hover:border-wine hover:text-wine">{s}</button>
                  ))}
                </div>
              </div>
            )}
            {msgs.map((m, i) => (
              <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                <div className="max-w-[85%]">
                  <p className={`whitespace-pre-line rounded-2xl px-4 py-2.5 text-[15px] ${m.role === "user" ? "bg-wine text-white" : "bg-sand"}`}>
                    {m.text}
                  </p>
                  {m.offline && <p className="mt-1 px-2 text-xs text-ink-soft">AI is offline, so this is a saved answer.</p>}
                </div>
              </div>
            ))}
            {busy && <p className="text-sm text-ink-soft">Thinking…</p>}
            {error && <p role="alert" className="text-sm text-alert">{error}</p>}
            <div ref={end} />
          </div>
          <form onSubmit={(e) => { e.preventDefault(); ask(text); }} className="flex items-center gap-2 border-t border-line p-3">
            <label className="sr-only" htmlFor="helper-q">Your question</label>
            <input id="helper-q" value={text} onChange={(e) => setText(e.target.value)} placeholder={rec ? "Listening… tap the mic to send" : "Type your question"}
              className="min-w-0 flex-1 rounded-full border border-line px-4 py-2.5 focus:border-wine focus:outline-none" />
            <button type="button" onClick={toggleMic} aria-label={rec ? "Stop and send voice note" : "Ask by voice"} aria-pressed={!!rec}
              className={`grid h-11 w-11 flex-none place-items-center rounded-full ${rec ? "animate-pulse bg-alert text-white" : "bg-gold text-white hover:bg-gold-ink"}`}>
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden>
                {rec ? <rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor" /> : <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></>}
              </svg>
            </button>
            <button type="submit" disabled={!text.trim() || busy} aria-label="Send"
              className="grid h-11 w-11 flex-none place-items-center rounded-full bg-wine text-white disabled:opacity-40">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden><path d="M4 12h15M13 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" /></svg>
            </button>
          </form>
        </section>
      )}
    </>
  );
}
