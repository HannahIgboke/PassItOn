"use client";

import { Pause, Play } from "lucide-react";
import { useEffect, useState } from "react";

const SCENES = [
  { when: "June", title: "Families tick what they're done with", body: "Term ends. Each family ticks the books and uniforms their child has finished with. PassItOn suggests a fair price." },
  { when: "August", title: "The class below reserves them", body: "Parents of children moving up see exactly what's available at their own school, and reserve it in one tap." },
  { when: "September", title: "Swap Day at school", body: "Families meet in the school hall. Show your ticket, collect your items, and the seller is paid instantly." },
  { when: "After", title: "What's left goes to public schools", body: "Unsold and donated books travel to public schools where five pupils share one textbook." },
] as const;

const FLOORS = ["JSS 1", "JSS 2", "JSS 3", "SS 1"];
const FLOOR_Y = (i: number) => 330 - i * 78;

/** The relay, animated: books and uniforms move down the class ladder, leftovers go to a public school. */
export function ClassLadder() {
  const [scene, setScene] = useState(0);
  const [playing, setPlaying] = useState(true);

  useEffect(() => {
    if (!playing) return;
    const t = window.setInterval(() => setScene((s) => (s + 1) % SCENES.length), 3600);
    return () => window.clearInterval(t);
  }, [playing]);

  // Each moving item: start floor, where it ends up after the handover.
  const moved = scene >= 2;
  const donated = scene >= 3;
  const lit = scene >= 0;
  const reserved = scene >= 1;

  return (
    <div className="grid items-center gap-8 lg:grid-cols-[1.15fr_1fr]">
      <div className="relative">
        <svg viewBox="0 0 640 400" className="w-full" role="img" aria-label={`Class ladder: ${SCENES[scene].title}`}>
          {/* building floors */}
          {FLOORS.map((f, i) => (
            <g key={f}>
              <rect x="40" y={FLOOR_Y(i)} width="330" height="62" rx="6" fill="rgb(242 247 243 / 0.06)" stroke="rgb(242 247 243 / 0.35)" strokeWidth="1.5" strokeDasharray="5 5" />
              <text x="58" y={FLOOR_Y(i) + 37} fill="#f2f7f3" style={{ font: "22px var(--font-chalk)" }}>{f}</text>
              {/* pupils on each floor */}
              {[0, 1, 2].map((k) => (
                <g key={k} transform={`translate(${150 + k * 34} ${FLOOR_Y(i) + 14})`} opacity=".85">
                  <circle cx="10" cy="8" r="7" fill="#f2f7f3" />
                  <path d="M0 34c0-9 4-14 10-14s10 5 10 14Z" fill={i % 2 ? "#ffc845" : "#f2f7f3"} />
                </g>
              ))}
            </g>
          ))}
          {/* the ladder rail */}
          <path d="M395 40v320M425 40v320" stroke="#f2f7f3" strokeOpacity=".55" strokeWidth="3" />
          {[0, 1, 2, 3, 4, 5, 6].map((r) => (
            <path key={r} d={`M395 ${60 + r * 48}h30`} stroke="#f2f7f3" strokeOpacity=".55" strokeWidth="3" />
          ))}

          {/* public school */}
          <g transform="translate(470 250)" opacity={scene >= 3 ? 1 : 0.45} style={{ transition: "opacity .6s" }}>
            <path d="M0 40 60 6l60 34" stroke="#f2f7f3" strokeWidth="3" fill="none" />
            <rect x="10" y="38" width="100" height="70" fill="rgb(242 247 243 / 0.08)" stroke="#f2f7f3" strokeWidth="2.5" />
            <rect x="50" y="72" width="20" height="36" stroke="#f2f7f3" strokeWidth="2" fill="none" />
            <text x="60" y="130" textAnchor="middle" fill="#f2f7f3" style={{ font: "17px var(--font-chalk)" }}>Public school</text>
          </g>

          {/* moving items: book JSS2 -> JSS1, book JSS3 -> JSS2, shirt SS1 -> JSS3, spare book JSS1 -> public school */}
          {[
            { from: 1, to: 0, x: 300, colour: "#5a4fcf", kind: "book" },
            { from: 2, to: 1, x: 300, colour: "#2b8a57", kind: "book" },
            { from: 3, to: 2, x: 300, colour: "#ffc845", kind: "shirt" },
          ].map((m, idx) => {
            const y = (moved ? FLOOR_Y(m.to) : FLOOR_Y(m.from)) + 12;
            return (
              <g key={idx} style={{ transform: `translate(${m.x}px, ${y}px)`, transition: "transform 1.1s cubic-bezier(.5,0,.2,1)" }}>
                {reserved && !moved && <rect x="-6" y="-6" width="50" height="50" rx="8" fill="none" stroke="#ffc845" strokeWidth="2.5" strokeDasharray="4 4" />}
                {m.kind === "book" ? (
                  <g>
                    <rect x="2" y="2" width="30" height="36" rx="3" fill={m.colour} />
                    <rect x="8" y="8" width="18" height="7" rx="1.5" fill="#fff" fillOpacity=".9" />
                    <rect x="2" y="32" width="30" height="6" fill="#fff" />
                  </g>
                ) : (
                  <path d="M10 2 2 7l-1 9 6 2 1-3v20h20V15l1 3 6-2-1-9-8-5c-1 3-3 5-6 5s-5-2-6-5Z" fill={m.colour} stroke="#25324a" strokeWidth="1.5" />
                )}
                {lit && !reserved && <circle cx="38" cy="0" r="5" fill="#ffc845" />}
              </g>
            );
          })}
          <g style={{ transform: donated ? "translate(510px, 300px)" : "translate(250px, 342px)", transition: "transform 1.3s cubic-bezier(.5,0,.2,1)" }}>
            <rect x="0" y="0" width="30" height="36" rx="3" fill="#3567d6" />
            <rect x="6" y="6" width="18" height="7" rx="1.5" fill="#fff" fillOpacity=".9" />
            <rect x="0" y="30" width="30" height="6" fill="#fff" />
          </g>

          {/* chalk note */}
          <text x="470" y="70" fill="#ffc845" style={{ font: "26px var(--font-chalk)", transition: "opacity .5s" }} opacity={scene >= 2 ? 1 : 0}>
            ₦55,000 saved
          </text>
          <text x="470" y="98" fill="#f2f7f3" style={{ font: "18px var(--font-chalk)" }} opacity={scene >= 2 ? 0.85 : 0}>
            for one JSS 2 family
          </text>
        </svg>
      </div>

      <div>
        <ol className="grid gap-3">
          {SCENES.map((s, i) => (
            <li key={s.when}>
              <button
                onClick={() => {
                  setScene(i);
                  setPlaying(false);
                }}
                aria-current={scene === i ? "step" : undefined}
                className={`w-full rounded-2xl border-l-4 px-4 py-3 text-left transition-colors ${
                  scene === i ? "border-gold bg-white/10" : "border-transparent hover:bg-white/5"
                }`}
              >
                <span className="font-chalk text-lg text-gold">{s.when}</span>
                <span className="block text-lg font-bold text-chalk">{s.title}</span>
                {scene === i && <span className="mt-1 block text-chalk/80">{s.body}</span>}
              </button>
            </li>
          ))}
        </ol>
        <button
          onClick={() => setPlaying((p) => !p)}
          className="mt-4 inline-flex items-center gap-2 text-sm font-bold text-chalk/80 hover:text-chalk"
        >
          {playing ? <Pause size={16} /> : <Play size={16} />} {playing ? "Pause the story" : "Play the story"}
        </button>
      </div>
    </div>
  );
}
