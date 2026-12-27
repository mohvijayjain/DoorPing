import { ChevronDown } from "lucide-react";
import { getTotals, type Report } from "../data/report";
import { rupees } from "../shared/format";
import { Card } from "./Card";

export function CostSummary({ report }: { report: Report }) {
  const totals = getTotals(report);
  const [low, high] = report.returnCost;
  const answers = [
    ["Rescued", "A new delivery is booked and we checked it in the courier system. Some also needed a corrected address or a switch to prepaid. It does not mean the parcel was delivered."],
    ["Delivered", "Not measured here. Only a later delivery scan from the courier can confirm it."],
    ["Contact rate", `${totals.contacted} customers messaged ÷ ${report.failures} failed deliveries = ${totals.contactRate}%. Of those, ${report.replied} replied (${totals.replyRate}%).`],
    ["Resolution rate", `${report.resolved} chats with a clear ending ÷ ${report.failures} failed deliveries = ${totals.resolutionRate}%. This also counts confirmed returns, customers who said STOP and cases closed by a person, so it is higher than the rescue rate.`],
    ["Potential freight savings", `${totals.rescued} rescued × ${rupees(low)} to ${rupees(high)}, the client's cost for one return. These are estimates until the parcels are delivered.`],
  ];
  return (
    <Card title="Costs and exposure">
      <dl className="divide-y divide-line">
        <Amount name="Cost per rescue" value={report.costPerRescue === null ? "–" : rupees(report.costPerRescue)} note={report.simulated ? "AI and messaging costs divided by rescued shipments." : "AI cost divided by rescued shipments. Web chat messages have no fee."} />
        <Amount name="Freight at risk" value={totals.freightAtRisk} note={`${totals.open} unresolved shipments × ${rupees(low)}–${rupees(high)}.`} />
      </dl>
      <details className="group border-t border-line">
        <summary className="flex min-h-13 list-none items-center justify-between gap-3 rounded-lg font-semibold text-wine [&::-webkit-details-marker]:hidden">
          How we count outcomes
          <ChevronDown size={20} className="transition-transform group-open:rotate-180" aria-hidden />
        </summary>
        <dl className="grid gap-3 pb-1">
          {answers.map(([name, text]) => (
            <div key={name}>
              <dt className="font-semibold">{name}</dt>
              <dd className="leading-normal text-soft">{text}</dd>
            </div>
          ))}
        </dl>
      </details>
    </Card>
  );
}

function Amount({ name, value, note }: { name: string; value: string; note: string }) {
  return (
    <div className="py-4 first:pt-0">
      <dt className="font-medium">{name}</dt>
      <dd>
        <b className="block text-[27px] leading-tight font-bold text-wine">{value}</b>
        <span className="text-[15px] text-soft">{note}</span>
      </dd>
    </div>
  );
}
