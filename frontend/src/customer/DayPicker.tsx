import { useState } from "react";
import { Button } from "../shared/Button";
import type { CustomerChat } from "./CustomerPage";
import { WORDS } from "./words";

export function DayPicker({ chat, onChoose }: { chat: CustomerChat; onChoose: (text: string) => void }) {
  const words = WORDS[chat.language];
  const [chosenDay, setDay] = useState("");
  const [chosenSlot, setSlot] = useState("");
  // Start with the first day and the evening. The language can change, so check the choice still exists.
  const day = chat.days.find((d) => d.name === chosenDay)?.name ?? chat.days[0].name;
  const slot = chat.slots.find((s) => s === chosenSlot) ?? chat.slots[2];

  const option = "min-h-12 rounded-lg border border-[#d9d0d3] leading-tight font-medium transition-colors hover:border-wine aria-pressed:border-[#d59a12] aria-pressed:bg-[#fdf0cb] aria-pressed:font-semibold";
  return (
    <section className="w-full max-w-[430px] rounded-[4px_14px_14px_14px] bg-white p-3.5 shadow-sm">
      <fieldset className="mb-3">
        <legend className="mb-1.5 font-semibold">{words.day}</legend>
        <div className="grid auto-cols-fr grid-flow-col gap-2">
          {chat.days.map((d) => (
            <button key={d.name} aria-pressed={d.name === day} onClick={() => setDay(d.name)} className={option}>
              {d.name}<span className="block text-sm text-soft">{d.date}</span>
            </button>
          ))}
        </div>
      </fieldset>
      <fieldset className="mb-3">
        <legend className="mb-1.5 font-semibold">{words.time}</legend>
        <div className="grid grid-cols-3 gap-2">
          {chat.slots.map((s) => (
            <button key={s} aria-pressed={s === slot} onClick={() => setSlot(s)} className={`${option} first-letter:uppercase`}>{s}</button>
          ))}
        </div>
      </fieldset>
      <Button main className="min-h-12 w-full" onClick={() => onChoose(`${day} ${slot}`)}>{words.request} {day} {slot}</Button>
    </section>
  );
}
