"use client";

import { Download, Share, SquarePlus, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

// Chrome/Edge/Samsung Internet fire this event when the site is installable.
type BeforeInstallPromptEvent = Event & {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
};

const SNOOZE_KEY = "br-install-snoozed-until";
const SNOOZE_DAYS = 3;
export const VALUE_EVENT = "passiton:value"; // fired after a parent gets a useful result

function isStandalone() {
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

function isIOS() {
  const ua = navigator.userAgent;
  return /iphone|ipad|ipod/i.test(ua) || (ua.includes("Macintosh") && navigator.maxTouchPoints > 1);
}

function isPhone() {
  return window.matchMedia("(pointer: coarse)").matches && window.innerWidth < 900;
}

function snoozed() {
  try {
    return Date.now() < Number(localStorage.getItem(SNOOZE_KEY) ?? 0);
  } catch {
    return false;
  }
}

export function InstallPrompt() {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);
  const [mode, setMode] = useState<"hidden" | "android" | "ios">("hidden");
  const [reason, setReason] = useState<"visit" | "value">("visit");

  const show = useCallback(
    (why: "visit" | "value", evt: BeforeInstallPromptEvent | null) => {
      if (isStandalone() || !isPhone()) return;
      if (why === "visit" && snoozed()) return;
      if (evt) {
        setReason(why);
        setMode("android");
      } else if (isIOS()) {
        setReason(why);
        setMode("ios");
      }
    },
    [],
  );

  useEffect(() => {
    let evtRef: BeforeInstallPromptEvent | null = null;
    const onBip = (e: Event) => {
      e.preventDefault();
      evtRef = e as BeforeInstallPromptEvent;
      setDeferred(evtRef);
    };
    const onValue = () => show("value", evtRef);
    const onInstalled = () => setMode("hidden");
    window.addEventListener("beforeinstallprompt", onBip);
    window.addEventListener(VALUE_EVENT, onValue);
    window.addEventListener("appinstalled", onInstalled);
    // First visit on a phone: invite after a short pause, once the page has been seen.
    const t = window.setTimeout(() => show("visit", evtRef), 3500);
    return () => {
      window.clearTimeout(t);
      window.removeEventListener("beforeinstallprompt", onBip);
      window.removeEventListener(VALUE_EVENT, onValue);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, [show]);

  const dismiss = () => {
    try {
      localStorage.setItem(SNOOZE_KEY, String(Date.now() + SNOOZE_DAYS * 864e5));
    } catch {
      /* private mode */
    }
    setMode("hidden");
  };

  const install = async () => {
    if (!deferred) return;
    await deferred.prompt();
    const choice = await deferred.userChoice;
    setDeferred(null);
    if (choice.outcome === "accepted") setMode("hidden");
    else dismiss();
  };

  if (mode === "hidden") return null;

  const headline =
    reason === "value" ? "Keep PassItOn on your phone" : "Add PassItOn to your home screen";
  const body =
    reason === "value"
      ? "Your Swap Day ticket lives here. Install the app so it opens instantly at the school gate, even with poor network."
      : "Get your September list, your Swap Day ticket and your earnings in one tap. It takes up almost no space.";

  return (
    <div
      role="dialog"
      aria-labelledby="install-title"
      className="fixed inset-x-3 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-50 mx-auto max-w-md rounded-2xl border border-ink/10 bg-white p-4 shadow-[0_12px_40px_-12px_rgb(29_43_79/0.45)] ink-in"
    >
      <button
        onClick={dismiss}
        aria-label="Not now"
        className="absolute right-2 top-2 rounded-full p-2 text-ink-soft hover:bg-paper-2"
      >
        <X size={18} />
      </button>
      <div className="flex gap-3 pr-6">
        <img src="/icons/icon-192.png" alt="" className="h-12 w-12 rounded-xl" />
        <div>
          <p id="install-title" className="font-semibold leading-snug">
            {headline}
          </p>
          <p className="mt-1 text-sm text-ink-soft">{body}</p>
        </div>
      </div>
      {mode === "android" ? (
        <div className="mt-4 flex gap-2">
          <button
            onClick={install}
            className="stitch flex-1"
          >
            <Download size={18} /> Install app
          </button>
          <button onClick={dismiss} className="rounded-xl px-4 py-3 font-medium text-ink-soft hover:bg-paper-2">
            Not now
          </button>
        </div>
      ) : (
        <ol className="mt-4 space-y-2 rounded-xl bg-paper-2 p-3 text-sm">
          <li className="flex items-center gap-2">
            <span className="grid h-6 w-6 place-items-center rounded-full bg-white text-xs font-bold">1</span>
            Tap <Share size={16} aria-label="Share" className="inline text-[#0a84ff]" /> in Safari&apos;s toolbar
          </li>
          <li className="flex items-center gap-2">
            <span className="grid h-6 w-6 place-items-center rounded-full bg-white text-xs font-bold">2</span>
            Choose <SquarePlus size={16} className="inline" /> <strong>Add to Home Screen</strong>
          </li>
        </ol>
      )}
    </div>
  );
}
