import { rupees } from "../shared/format";

// The shape of a weekly report, the same as in backend/report.py
export type Day = { name: string; contacted: number; rescued: number };
export type Outcome = { name: string; count: number };
export type Reason = { code: string; rescueRate: number };

export type Report = {
  simulated: boolean;
  period: string;
  failures: number;
  replied: number;
  resolved: number;
  medianMinutes: number | null; // empty when nothing is resolved yet
  targetHours: number;
  costPerRescue: number | null;
  returnCost: [low: number, high: number]; // freight for one returned parcel
  days: Day[];
  outcomes: Outcome[];
  reasons: Reason[];
};

export const percent = (part: number, whole: number) =>
  whole === 0 ? 0 : Math.round((part / whole) * 100);

export const rupeeRange = (parcels: number, [low, high]: [number, number]) =>
  `${rupees(parcels * low)} – ${rupees(parcels * high)}`;

// Totals are worked out from the days, so they can never disagree with the chart
export function getTotals(report: Report) {
  const contacted = report.days.reduce((sum, day) => sum + day.contacted, 0);
  const rescued = report.days.reduce((sum, day) => sum + day.rescued, 0);
  const open = contacted - report.resolved;
  return {
    contacted,
    rescued,
    open,
    contactRate: percent(contacted, report.failures),
    replyRate: percent(report.replied, contacted),
    resolutionRate: percent(report.resolved, contacted),
    rescueRate: percent(rescued, contacted),
    freightSaved: rupeeRange(rescued, report.returnCost),
    freightAtRisk: rupeeRange(open, report.returnCost),
  };
}
