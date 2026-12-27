import type { Message } from "../shared/Bubble";

export type Status = "attention" | "talking" | "waiting" | "silent" | "resolved";

export type Delivery = {
  id: string;
  name: string;
  awb: string;
  brand: string | null;
  city: string;
  language: string;
  problem: string;
  status: Status;
  progress: number;
  taken_over: boolean;
  points: number;
  priority: "High" | "Medium" | "Low";
  reasons: string[];
  next: { name: string; at: string } | null;
};

export type DeliveryList = {
  chats: Delivery[];
  found: number;
  counts: Record<Status, number>;
  brands: string[];
};

export type DeliveryDetail = Delivery & {
  summary: string;
  phone: string | null;
  address: { line1?: string; landmark?: string; city?: string; pincode?: string } | null;
  payment_mode: string | null;
  cod_amount: number | null;
  courier_remark: string | null;
  attempt_no: number | null;
  attempted_at: string | null;
  opted_out: boolean;
  events: Message[];
};

export const STATUS_NAMES: Record<Status, string> = {
  attention: "Needs attention",
  talking: "In conversation",
  waiting: "Awaiting reply",
  silent: "No reply",
  resolved: "Resolved",
};
export const PROGRESS_NAMES = ["Not contacted yet", "Message sent", "Customer replied", "Confirmed", "Saved in TMS"];
