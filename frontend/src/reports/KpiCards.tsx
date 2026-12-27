import { CircleCheck, Clock3, MessageSquareText, Package } from "lucide-react";
import { getTotals, type Report } from "../data/report";
import { duration } from "../shared/format";
import { Card } from "./Card";

export function KpiCards({ report }: { report: Report }) {
  const totals = getTotals(report);
  const cards = [
    { label: "Contacted", value: totals.contacted, note: `${totals.contactRate}% of ${report.failures} failures`, Icon: MessageSquareText, color: "bg-[#fbe4ec] text-[#a02a57]" },
    { label: "Resolved", value: report.resolved, note: `${totals.open} still open`, Icon: CircleCheck, color: "bg-[#dcf1ef] text-teal" },
    { label: "Rescue rate", value: `${totals.rescueRate}%`, note: `${totals.rescued} of ${totals.contacted} contacted, or ${totals.rescueRateOfReplies}% of the ${report.replied} who replied`, Icon: Package, color: "bg-[#fdf0cb] text-[#8a5a00]" },
    { label: "Median resolution time", value: report.medianMinutes === null ? "–" : duration(report.medianMinutes), note: `Target under ${report.targetHours} hours`, Icon: Clock3, color: "bg-[#ece7f8] text-[#634a9e]" },
  ];
  return (
    <div className="grid grid-cols-2 gap-3 sm:gap-5 lg:grid-cols-4">
      {cards.map(({ label, value, note, Icon, color }) => (
        <Card key={label} className="p-4! sm:p-6!">
          <div className="flex items-start justify-between gap-2">
            <h2 className="leading-tight font-medium">{label}</h2>
            <span className={`grid size-10 flex-none place-items-center rounded-xl ${color}`}>
              <Icon size={21} aria-hidden />
            </span>
          </div>
          <p className="mt-2 text-[clamp(28px,3vw,38px)] leading-tight font-bold">{value}</p>
          <p className="text-[15px] leading-snug text-soft">{note}</p>
        </Card>
      ))}
    </div>
  );
}
