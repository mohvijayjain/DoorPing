import { clock, dayOf, rupees } from "../shared/format";
import { LANGUAGES, problemName } from "../shared/labels";
import { type DeliveryDetail, PROGRESS_NAMES } from "./types";

export function ShipmentTab({ delivery }: { delivery: DeliveryDetail }) {
  const address = delivery.address ?? {};
  const facts = [
    ["Parcel", delivery.awb],
    ["Brand", delivery.brand],
    ["Address", [address.line1, address.landmark, address.city, address.pincode].filter(Boolean).join(", ")],
    ["Phone", delivery.phone],
    ["Language", LANGUAGES[delivery.language]],
    ["Payment", delivery.payment_mode === "COD" ? `Cash, ${rupees(delivery.cod_amount ?? 0)}` : "Online"],
    ["Problem", problemName(delivery.problem)],
    ["Courier's note", delivery.courier_remark],
    ["Attempt", delivery.attempt_no],
    ["Delivery failed", delivery.attempted_at && `${dayOf(delivery.attempted_at)}, ${clock(delivery.attempted_at)}`],
    ["Progress", PROGRESS_NAMES[delivery.progress]],
  ];
  return (
    <dl className="grid min-h-0 flex-1 auto-rows-min grid-cols-[120px_1fr] gap-3 overflow-y-auto p-5">
      {facts.map(([name, value]) => (
        <div key={name} className="contents">
          <dt className="text-soft">{name}</dt>
          <dd className="font-medium wrap-anywhere">{value || "–"}</dd>
        </div>
      ))}
    </dl>
  );
}
