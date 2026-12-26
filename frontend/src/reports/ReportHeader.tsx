import { Download } from "lucide-react";
import { downloadCsv } from "../data/downloadCsv";
import type { Report } from "../data/report";

export function ReportHeader({ report, onSwitch }: { report: Report; onSwitch: () => void }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 className="text-[32px] leading-tight font-bold">Rescue report</h1>
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-soft">
          {report.period}
          {report.simulated && (
            <span className="rounded-md bg-[#fdf0cb] px-2.5 py-0.5 text-sm font-semibold text-[#4a3300]">Simulated</span>
          )}
        </p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
      <button onClick={onSwitch} className="min-h-11 rounded-xl px-3 font-medium text-wine hover:underline">
        {report.simulated ? "Show live data" : "See a sample week"}
      </button>
      <button
        onClick={() => downloadCsv(report)}
        className="flex min-h-11 items-center gap-2 rounded-xl border border-[#d6cccf] bg-white px-4 font-semibold transition-colors hover:border-wine hover:text-wine"
      >
        <Download size={19} aria-hidden /> Download CSV
      </button>
      </div>
    </header>
  );
}
