"use client";

import { useEffect, useState } from "react";

import { HandsBook } from "@/components/Art";
import { ChalkHeading, ErrorNote, Loading } from "@/components/bits";
import { api, ApiError, type AdminOverview, type PublicImpact } from "@/lib/api";
import { useRequire } from "@/lib/session";

export default function Donations() {
  const { me } = useRequire("school_admin");
  const [data, setData] = useState<AdminOverview | null>(null);
  const [impact, setImpact] = useState<PublicImpact | null>(null);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    api.adminOverview().then(setData).catch(() => {});
    api.impact().then(setImpact).catch(() => {});
  };
  useEffect(() => {
    if (me?.school) load();
  }, [me]);

  if (!data || !impact) return <Loading />;

  const send = async () => {
    setError(null);
    try {
      const r = await api.sendDonations();
      setResult(r.matched ? `${r.matched} books matched to public schools. The head teachers will confirm when they arrive.` : "No requests match the books you have right now. We'll keep them for the next request.");
      load();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't match donations.");
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 pb-10 pt-6">
      <ChalkHeading sub="Books families donated, and books nobody bought, go to public schools that asked for them.">Donations</ChalkHeading>

      <div className="mt-6 flex items-center gap-4 rounded-2xl border border-line bg-paper p-5">
        <HandsBook size={52} className="text-leaf" />
        <div className="flex-1">
          <p className="font-sign text-3xl text-leaf">{data.donations_waiting}</p>
          <p className="text-ink-soft">donated items waiting at {data.school.short_name}</p>
        </div>
        <button className="stitch stitch-board" onClick={send} disabled={!data.donations_waiting}>Match to schools</button>
      </div>
      {result && <p className="mt-3 rounded-md bg-leaf-tint px-4 py-3 font-bold text-leaf">{result}</p>}
      {error && <div className="mt-3"><ErrorNote>{error}</ErrorNote></div>}

      <h2 className="mt-10 font-sign text-2xl">Public schools asking</h2>
      <p className="text-ink-soft">{impact.requests.pupils_waiting.toLocaleString()} pupils are waiting for {impact.requests.books_requested - impact.requests.books_matched} more books.</p>
      <p className="mt-2 text-sm text-ink-soft">
        Matching is by class and subject: a donated JSS 1 maths book goes to a JSS 1 class that asked for maths.
      </p>
    </div>
  );
}
