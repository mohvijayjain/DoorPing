import { Lightbulb } from "lucide-react";
import type { Reason } from "../data/report";
import { problemName } from "../shared/labels";
import { Card } from "./Card";

const INSIGHTS: Record<string, string> = {
  CUSTOMER_NOT_REACHABLE: "Unreachable customers",
  FUTURE_DELIVERY_REQUESTED: "Later-delivery requests",
  ADDRESS_ISSUE: "Address issues",
  COD_NOT_READY: "Payment issues",
  CUSTOMER_REFUSED: "Refusals",
};

export function FailureReasons({ reasons }: { reasons: Reason[] }) {
  if (reasons.length === 0) return <Card title="Rescue rate by failure reason"><p className="text-soft">Appears after the first customers are contacted.</p></Card>;

  const lowest = reasons.reduce((worst, reason) => (reason.rescueRate < worst.rescueRate ? reason : worst));
  return (
    <Card title="Rescue rate by failure reason">
      <ul className="grid gap-4">
        {reasons.map((reason) => (
          <li key={reason.code} className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1.5 sm:grid-cols-[190px_1fr_48px]">
            <span>{problemName(reason.code)}</span>
            <span className="order-3 col-span-2 h-3 overflow-hidden rounded-full bg-[#f0ebec] sm:order-none sm:col-span-1">
              <span
                className={`block h-full rounded-full transition-[width] duration-500 ${reason === lowest ? "bg-amber" : "bg-teal"}`}
                style={{ width: `${reason.rescueRate}%` }}
              />
            </span>
            <b className="text-right font-semibold">{reason.rescueRate}%</b>
          </li>
        ))}
      </ul>
      <p className="mt-6 flex gap-3 rounded-xl bg-[#fef6e0] px-4 py-3.5 leading-normal text-[#4a3300]">
        <Lightbulb size={21} className="mt-0.5 flex-none text-[#8a5a00]" aria-hidden />
        <span>
          <b className="font-semibold">{INSIGHTS[lowest.code] ?? problemName(lowest.code)} had the lowest rescue rate at {lowest.rescueRate}%.</b>{" "}
          {lowest.code === "CUSTOMER_REFUSED" ? "Review these conversations for missed order disputes." : "Read a few of these conversations to see why."}
        </span>
      </p>
    </Card>
  );
}
