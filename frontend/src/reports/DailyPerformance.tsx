import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { percent, rateText, type Day } from "../data/report";
import { Card } from "./Card";

type Mode = "Volume" | "Rate";
const AXIS_WIDTH = 44;

export function DailyPerformance({ days }: { days: Day[] }) {
  const busiest = days.reduce((most, day) => (day.contacted > most.contacted ? day : most)).name;
  const [mode, setMode] = useState<Mode>("Volume");
  const [selected, setSelected] = useState(busiest);

  const bars = days.map((day) => {
    const rate = percent(day.rescued, day.contacted);
    return mode === "Volume"
      ? { name: day.name, rescued: day.rescued, notRescued: day.contacted - day.rescued }
      : { name: day.name, rescued: rate, notRescued: day.contacted ? 100 - rate : 0 };
  });
  const chosen = days.find((day) => day.name === selected) ?? days[0];

  const toggle = (
    <div role="group" aria-label="Show chart as" className="flex rounded-xl bg-[#f1eced] p-1">
      {(["Volume", "Rate"] as Mode[]).map((option) => (
        <button
          key={option}
          aria-pressed={mode === option}
          onClick={() => setMode(option)}
          className="min-h-10 rounded-[9px] px-4 font-medium text-soft transition-colors hover:text-wine aria-pressed:bg-white aria-pressed:font-semibold aria-pressed:text-wine aria-pressed:shadow-sm"
        >
          {option}
        </button>
      ))}
    </div>
  );

  return (
    <Card title="Daily performance" action={toggle}>
      <div className="mb-3 flex gap-5 text-[15px] text-soft">
        <span className="flex items-center gap-2"><i className="size-3 rounded-[3px] bg-wine" />Rescued</span>
        <span className="flex items-center gap-2"><i className="size-3 rounded-[3px] bg-rose" />Not rescued</span>
      </div>

      <div className="h-[270px]">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={bars}
            margin={{ top: 8, right: 0, bottom: 8, left: 0 }}
            onClick={(point) => point.activeLabel !== undefined && setSelected(String(point.activeLabel))}
          >
            <CartesianGrid vertical={false} stroke="#e3dbdd" strokeDasharray="4 5" />
            <XAxis dataKey="name" hide />
            <YAxis
              width={AXIS_WIDTH}
              interval={0}
              axisLine={false}
              tickLine={false}
              tick={{ fill: "#6a5d61", fontSize: 14 }}
              allowDecimals={false}
              domain={mode === "Rate" ? [0, 100] : [0, "auto"]}
              ticks={mode === "Rate" ? [0, 25, 50, 75, 100] : undefined}
              unit={mode === "Rate" ? "%" : ""}
            />
            <ReferenceArea x1={selected} x2={selected} fill="#fdf0cb" fillOpacity={1} radius={10} zIndex={-150} />
            <Tooltip cursor={{ fill: "#241a1d", fillOpacity: 0.04 }} content={({ active, label }) => active ? <DayTooltip day={days.find((day) => day.name === label)} /> : null} />
            <Bar dataKey="rescued" stackId="day" fill="var(--color-wine)" maxBarSize={48} animationDuration={450} />
            <Bar dataKey="notRescued" stackId="day" fill="var(--color-rose)" maxBarSize={48} radius={[9, 9, 0, 0]} animationDuration={450} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* The day names are buttons, so the keyboard can choose a day too */}
      <div role="group" aria-label="Choose a day" className="grid grid-cols-7" style={{ marginLeft: AXIS_WIDTH }}>
        {days.map((day) => (
          <button
            key={day.name}
            aria-label={day.name}
            aria-pressed={day.name === selected}
            onClick={() => setSelected(day.name)}
            className="min-h-11 rounded-lg text-[15px] text-soft transition-colors hover:text-wine aria-pressed:font-semibold aria-pressed:text-wine"
          >
            {day.name.slice(0, 3)}
          </button>
        ))}
      </div>

      <p role="status" className="mt-2 rounded-xl bg-paper px-4 py-3">
        <b className="font-semibold text-wine">{chosen.name}</b> · {chosen.contacted === 0
          ? "No data, no customers were contacted"
          : `${chosen.rescued} of ${chosen.contacted} rescued · ${rateText(chosen.rescued, chosen.contacted)} rescue rate`}
      </p>
    </Card>
  );
}

function DayTooltip({ day }: { day?: Day }) {
  if (!day) return null;
  return (
    <div className="rounded-xl bg-ink px-3.5 py-2.5 text-[15px] leading-snug text-white shadow-lg">
      <b className="font-semibold">{day.name}</b>
      <p>{day.contacted} contacted</p>
      <p>{day.rescued} rescued ({rateText(day.rescued, day.contacted)})</p>
      <p>{day.contacted - day.rescued} not rescued</p>
    </div>
  );
}
