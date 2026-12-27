import { timeLeft } from "../shared/format";
import { type Delivery, PROGRESS_NAMES, type Status, STATUS_NAMES } from "./types";

const COLORS: Record<Status, string> = {
  attention: "bg-gold text-[#3a2600]",
  talking: "bg-[#e2f1f0] text-[#0f6a68]",
  waiting: "bg-[#eeebec] text-[#55494d]",
  silent: "bg-[#eeebec] text-[#55494d]",
  resolved: "bg-[#e7f3e8] text-[#256b32]",
};

export const StatusBadge = ({ status }: { status: Status }) => (
  <span className={`rounded-md px-2.5 py-0.5 text-sm font-semibold whitespace-nowrap ${COLORS[status]}`}>{STATUS_NAMES[status]}</span>
);

export function Priority({ delivery }: { delivery: Delivery }) {
  if (delivery.status === "resolved") return null;
  const level = { Low: 1, Medium: 2, High: 3 }[delivery.priority];
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-semibold ${level === 3 ? "text-[#a3182c]" : "text-soft"}`}>
      <svg width="15" height="13" aria-hidden="true">
        {[4, 8, 13].map((height, index) => (
          <rect key={height} x={index * 5.5} y={13 - height} width="4" height={height} rx="1" fill="currentColor" opacity={index < level ? 1 : 0.25} />
        ))}
      </svg>
      {delivery.priority}
    </span>
  );
}

export function NextStep({ delivery }: { delivery: Delivery }) {
  if (delivery.taken_over) return <>You are handling this</>;
  if (!delivery.next) return null;
  const left = timeLeft(delivery.next.at);
  if (delivery.next.name === "Critical" && left === "now") return <b className="font-semibold text-[#a3182c]">Critical</b>;
  return <>{delivery.next.name} {left}</>;
}

export function Progress({ step }: { step: number }) {
  return (
    <span className="block text-sm text-soft">
      <span className="mb-1 grid grid-cols-4 gap-[3px] overflow-hidden rounded-full">
        {[1, 2, 3, 4].map((n) => <i key={n} className={`h-1.5 ${n <= step ? "bg-wine" : "bg-line"}`} />)}
      </span>
      {PROGRESS_NAMES[step]}
    </span>
  );
}
