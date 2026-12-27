const INDIA = "Asia/Kolkata";

export const clock = (iso: string) =>
  new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", timeZone: INDIA });

export const clockWithSeconds = (iso: string) => new Date(iso).toLocaleTimeString("en-GB", { timeZone: INDIA });

export const dayOf = (iso: string) =>
  new Date(iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", timeZone: INDIA });

// "in 1h 20m", or "now" when the time has passed
export function timeLeft(iso: string) {
  const minutes = Math.ceil((new Date(iso).getTime() - Date.now()) / 60_000);
  if (minutes <= 0) return "now";
  return minutes < 60 ? `in ${minutes}m` : `in ${Math.floor(minutes / 60)}h ${minutes % 60}m`;
}

// 364 becomes "6h 4m"
export const duration = (minutes: number) =>
  minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)}h ${minutes % 60}m`;

export const rupees = (amount: number) => "₹" + amount.toLocaleString("en-IN");
