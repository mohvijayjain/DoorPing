import { problemName } from "../shared/labels";
import { NextStep, Priority, Progress, StatusBadge } from "./Badges";
import type { Delivery } from "./types";

export function DeliveryRow({ delivery, open, onOpen }: { delivery: Delivery; open: boolean; onOpen: () => void }) {
  return (
    <button
      onClick={onOpen}
      aria-current={open}
      className="grid w-full grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 border-t border-line px-1 py-3.5 text-left transition-colors hover:bg-paper aria-current:bg-[#f9eef2] sm:px-3.5 md:grid-cols-[80px_minmax(120px,1.2fr)_minmax(120px,1fr)_minmax(120px,1.1fr)_150px]"
    >
      <span className="order-3 md:order-none"><Priority delivery={delivery} /></span>
      <span className="min-w-0 leading-snug">
        <b className="block truncate text-[17px] font-semibold">{delivery.name}</b>
        <span className="block text-sm break-words text-soft">{delivery.awb}{delivery.city && `, ${delivery.city}`}</span>
      </span>
      <span className="hidden leading-snug md:block">
        {problemName(delivery.problem)}
        <span className="block text-sm text-soft">{delivery.brand}</span>
      </span>
      <span className="hidden md:block"><Progress step={delivery.progress} /></span>
      <span className="grid justify-items-end gap-1 text-sm text-soft">
        <StatusBadge status={delivery.status} />
        <span className="whitespace-nowrap"><NextStep delivery={delivery} /></span>
      </span>
      {delivery.reasons.length > 0 && <span className="order-4 col-span-full text-sm text-soft md:-mt-1 md:pl-24">{delivery.reasons.join(". ")}</span>}
    </button>
  );
}
