import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { percent, type Outcome } from "../data/report";
import { Card } from "./Card";

const COLORS = ["var(--color-wine)", "var(--color-gold)", "var(--color-teal)"];

export function OutcomeDonut({ outcomes }: { outcomes: Outcome[] }) {
  const total = outcomes.reduce((sum, outcome) => sum + outcome.count, 0);
  return (
    <Card title="How deliveries were rescued">
      <div className="relative h-[230px]">
        <div className="absolute inset-0 grid place-content-center text-center">
          <b className="text-[40px] leading-none font-bold">{total}</b>
          <span className="text-soft">rescues</span>
        </div>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart accessibilityLayer={false}>
            <Tooltip
              content={({ active, payload }) =>
                active && payload?.length ? (
                  <p className="rounded-xl bg-ink px-3.5 py-2 text-[15px] text-white shadow-lg">
                    {payload[0].name}: {payload[0].value} rescues
                  </p>
                ) : null
              }
            />
            {total === 0 && <Pie data={[{ count: 1 }]} dataKey="count" innerRadius="67%" outerRadius="98%" fill="#eee8e9" stroke="none" rootTabIndex={-1} isAnimationActive={false} tooltipType="none" />}
            <Pie data={outcomes.filter((outcome) => outcome.count > 0)} dataKey="count" nameKey="name" innerRadius="67%" outerRadius="98%" startAngle={90} endAngle={-270} paddingAngle={2} cornerRadius={4} stroke="none" rootTabIndex={-1} animationDuration={600}>
              {outcomes.map((outcome, index) => <Cell key={outcome.name} fill={COLORS[index]} />)}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
      </div>
      <ul className="mt-5 divide-y divide-line">
        {outcomes.map((outcome, index) => (
          <li key={outcome.name} className="flex items-center gap-3 py-3">
            <i className="size-3.5 flex-none rounded-[4px]" style={{ background: COLORS[index] }} />
            <span className="flex-1">{outcome.name}</span>
            <b className="font-semibold">{percent(outcome.count, total)}%</b>
          </li>
        ))}
      </ul>
    </Card>
  );
}
