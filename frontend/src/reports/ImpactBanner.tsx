import { getTotals, type Report } from "../data/report";
import { VanScene } from "./VanScene";

export function ImpactBanner({ report }: { report: Report }) {
  const totals = getTotals(report);
  return (
    <section
      aria-label="Weekly impact"
      className="grid overflow-hidden rounded-[20px] bg-linear-to-r from-[#4a0d26] via-wine to-plum text-white md:min-h-[250px] md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]"
    >
      <div className="self-center px-6 pt-7 md:py-8 md:pl-10">
        <p className="text-sm font-semibold tracking-wider text-[#f0d3dd] uppercase">Weekly impact</p>
        <h2 className="mt-1 flex flex-wrap items-baseline gap-x-4 text-[clamp(24px,2.6vw,34px)] leading-tight font-semibold">
          <span className="text-[clamp(68px,7.5vw,100px)] leading-[0.95] font-extrabold text-gold">{totals.rescued}</span>
          deliveries rescued
        </h2>
        <p className="mt-3 text-lg text-[#f0d3dd]">
          <b className="font-semibold text-white">{totals.freightSaved}</b> in potential freight savings
        </p>
      </div>
      <VanScene />
    </section>
  );
}
