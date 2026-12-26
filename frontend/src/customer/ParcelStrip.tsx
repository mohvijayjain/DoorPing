import { Package } from "lucide-react";
import { rupees } from "../shared/format";
import type { CustomerChat } from "./CustomerPage";
import { WORDS } from "./words";

export function ParcelStrip({ chat }: { chat: CustomerChat }) {
  const words = WORDS[chat.language];
  const steps = chat.booked ? [...words.steps.slice(0, 3), chat.booked.day] : words.steps;
  const stepsDone = chat.booked ? 4 : 3;
  return (
    <section className="border-b border-line bg-white">
      <div className="mx-auto flex max-w-[860px] flex-wrap items-center gap-x-4 gap-y-2.5 px-4 py-2.5">
        <span className="grid size-11 flex-none place-items-center rounded-xl bg-[#fdf0cb] text-[#8a5a00]"><Package size={24} aria-hidden /></span>
        <div className="min-w-0 flex-1 leading-tight">
          <b className="block font-semibold">{chat.brand}</b>
          <span className="text-sm text-soft">{chat.awb}, {chat.cash_to_pay > 0 ? `${rupees(chat.cash_to_pay)} ${words.toPay}` : words.paid}</span>
        </div>
        <ol className="grid basis-full grid-cols-[1.25fr_1.1fr_1fr_1fr] text-[13px] leading-tight md:basis-[52%]">
          {steps.map((step, index) => {
            const done = index < stepsDone;
            return (
              <li key={index} className={`relative min-w-0 pt-[19px] pr-1 wrap-anywhere ${done ? "" : "text-soft"}`}>
                {index < 3 && <i className={`absolute top-[5px] right-0 left-0 h-[3px] ${index + 1 < stepsDone ? "bg-wine" : "bg-line"}`} />}
                <i className={`absolute top-0 left-0 size-[13px] rounded-full border-2 ${done ? "border-wine bg-wine" : "border-[#cfc6c9] bg-white"}`} />
                {step}
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
