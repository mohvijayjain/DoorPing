import { getTotals, type Report } from "../data/report";
import { rupees } from "../shared/format";

export function WeekSummary({ report }: { report: Report }) {
  const totals = getTotals(report);
  const tallest = Math.max(1, ...report.days.map((day) => day.contacted));
  const figures = [
    [`${totals.rescueRate}%`, "rescued"],
    [report.resolved, "resolved"],
    [report.medianMinutes === null ? "–" : `${report.medianMinutes} min`, "median time to resolve"],
    [report.costPerRescue === null ? "–" : rupees(report.costPerRescue), "AI cost per rescue"],
  ];
  return (
    <div className="mx-auto grid max-w-[1360px] items-end gap-10 px-4 pt-1 pb-4 sm:px-8 md:grid-cols-[5fr_6fr] md:pt-4 md:pb-8">
      <div>
        <h1 className="text-[clamp(20px,2.8vw,36px)] leading-tight font-semibold">
          {totals.rescued} of {totals.contacted} contacted customers rescued in 7 days
        </h1>
        <p className="mt-1.5 text-[#f5e6eb] md:text-lg"><b className="text-gold font-semibold md:text-2xl">{totals.freightSaved}</b> possible freight saved</p>
        <dl className="mt-4 hidden flex-wrap gap-x-8 gap-y-3 md:flex">
          {figures.map(([value, name]) => (
            <div key={name} className="flex flex-col-reverse">
              <dt className="text-sm text-[#ecd3dc]">{name}</dt>
              <dd className="text-[23px] leading-tight font-semibold">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
      <div className="hidden md:block">
        <div className="mb-2.5 flex gap-5 text-sm text-[#f5e6eb]">
          <span className="flex items-center gap-1.5"><i className="size-[11px] rounded-xs bg-gold" />Rescued</span>
          <span className="flex items-center gap-1.5"><i className="size-[11px] rounded-xs bg-[#b5657f]" />Not rescued</span>
        </div>
        <ol className="grid h-[132px] grid-cols-7 items-end gap-4">
          {report.days.map((day) => (
            <li key={day.name} title={`${day.name}: ${day.rescued} rescued of ${day.contacted}`} className="flex h-full flex-col justify-end text-center text-sm">
              <span>{day.contacted}</span>
              <i className="mx-auto w-full max-w-[46px] rounded-t-md bg-[#b5657f]" style={{ height: `${(70 * (day.contacted - day.rescued)) / tallest}%` }} />
              <i className="mx-auto w-full max-w-[46px] bg-gold" style={{ height: `${(70 * day.rescued) / tallest}%` }} />
              <span className="mt-1">{day.name.slice(0, 3)}</span>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
