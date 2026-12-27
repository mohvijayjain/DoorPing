import { problemName } from "../shared/labels";
import { getTotals, rateText, type Report } from "./report";

export function makeCsv(report: Report) {
  const totals = getTotals(report);
  const rows: (string | number)[][] = [
    ["Section", "Item", "Value"],
    ["Report", "Period", report.period],
    ["Report", "Data", report.simulated ? "Simulated, not real results" : "Live"],
    ["Summary", "Failed deliveries", report.failures],
    ["Summary", "Contacted", totals.contacted],
    ["Summary", "Contact rate %", totals.contactRate],
    ["Summary", "Replied", report.replied],
    ["Summary", "Resolved", report.resolved],
    ["Summary", "Still open", totals.open],
    ["Summary", "Rescued", totals.rescued],
    ["Summary", "Rescue rate % of contacted", totals.rescueRate],
    ["Summary", "Rescue rate % of customers who replied", totals.rescueRateOfReplies],
    ["Summary", "Median resolution time (minutes)", report.medianMinutes ?? "none yet"],
    ["Money", "Potential freight savings", totals.freightSaved],
    ["Money", "Freight at risk", totals.freightAtRisk],
    ["Money", "Cost per rescue (INR)", report.costPerRescue ?? "none yet"],
  ];
  for (const day of report.days) {
    rows.push([day.name, "Contacted", day.contacted]);
    rows.push([day.name, "Rescued", day.rescued]);
    rows.push([day.name, "Rescue rate", rateText(day.rescued, day.contacted)]);
  }
  for (const outcome of report.outcomes) rows.push(["Rescued by", outcome.name, outcome.count]);
  for (const reason of report.reasons) rows.push(["Rescue rate % by reason", problemName(reason.code), reason.rescueRate]);

  // Quotes keep a comma inside "₹16,050" from starting a new column
  return rows.map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(",")).join("\r\n");
}

export function downloadCsv(report: Report) {
  // "\uFEFF" tells Excel the file is UTF-8, so ₹ shows correctly
  const file = new Blob(["\uFEFF" + makeCsv(report)], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = report.simulated ? "doorping-rescue-report-simulated.csv" : "doorping-rescue-report.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
