import type { Report } from "./report";

// Made-up numbers, so the page can be shown before there is a full week of real chats
export const sampleReport: Report = {
  simulated: true,
  demo: false,
  period: "This week · Sun – Sat",
  failures: 190,
  replied: 142,
  resolved: 121,
  medianMinutes: 41,
  targetHours: 2,
  costPerRescue: 0.08,
  returnCost: [150, 200],
  days: [
    { name: "Sunday", contacted: 24, rescued: 13 },
    { name: "Monday", contacted: 29, rescued: 16 },
    { name: "Tuesday", contacted: 31, rescued: 19 },
    { name: "Wednesday", contacted: 27, rescued: 15 },
    { name: "Thursday", contacted: 28, rescued: 17 },
    { name: "Friday", contacted: 26, rescued: 16 },
    { name: "Saturday", contacted: 19, rescued: 11 },
  ],
  outcomes: [
    { name: "New delivery date", count: 66 },
    { name: "Address corrected", count: 27 },
    { name: "Switched to prepaid", count: 14 },
  ],
  reasons: [
    { code: "CUSTOMER_NOT_REACHABLE", rescueRate: 71 },
    { code: "FUTURE_DELIVERY_REQUESTED", rescueRate: 68 },
    { code: "ADDRESS_ISSUE", rescueRate: 64 },
    { code: "COD_NOT_READY", rescueRate: 55 },
    { code: "CUSTOMER_REFUSED", rescueRate: 18 },
  ],
};
