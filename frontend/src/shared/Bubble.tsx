import { Bot, Check, CheckCheck, Headset } from "lucide-react";
import { clock } from "./format";

export type Message = { id: number; kind: string; text: string; created_at: string };

type Props = { message: Message; mine: boolean; showSender?: boolean; tick?: "sent" | "read" };

export function Bubble({ message, mine, showSender, tick }: Props) {
  const fromCustomer = message.kind === "customer";
  const color = fromCustomer ? "bg-wine text-white" : message.kind === "ops" ? "bg-[#fdf3d9]" : "bg-white";
  const Sender = message.kind === "ops" ? Headset : Bot;
  return (
    <div className={`max-w-[82%] ${mine ? "self-end" : "self-start"}`}>
      {showSender && !fromCustomer && (
        <span className={`mb-0.5 flex items-center gap-1.5 text-[13px] text-soft ${mine ? "justify-end" : ""}`}>
          <Sender size={15} aria-hidden /> {message.kind === "ops" ? "Support team" : "Assistant"}
        </span>
      )}
      <p className={`flow-root px-3.5 pt-2 pb-1.5 leading-normal wrap-anywhere whitespace-pre-wrap shadow-[0_1px_2px_#241a1d26] ${mine ? "rounded-[14px_4px_14px_14px]" : "rounded-[4px_14px_14px_14px]"} ${color}`}>
        {message.text}
        <span className={`float-right mt-1.5 ml-3 flex items-center gap-1 text-[13px] ${fromCustomer ? "text-[#ecd3dc]" : "text-soft"}`}>
          {clock(message.created_at)}
          {tick === "sent" && <Check size={16} role="img" aria-label="Sent" />}
          {tick === "read" && <CheckCheck size={16} className="text-gold" role="img" aria-label="Read" />}
        </span>
      </p>
    </div>
  );
}
