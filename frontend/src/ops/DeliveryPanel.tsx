import { CheckCheck, ExternalLink, Hand, Pause, Phone, Play, ScrollText, X } from "lucide-react";
import { useEffect, useState } from "react";
import { ApiError, post, useLive } from "../shared/api";
import { Button } from "../shared/Button";
import { LANGUAGES, problemName } from "../shared/labels";
import { NextStep, Priority, StatusBadge } from "./Badges";
import { ChatTab } from "./ChatTab";
import { ShipmentTab } from "./ShipmentTab";
import { TimelineTab } from "./TimelineTab";
import type { DeliveryDetail } from "./types";

const TABS = ["Chat", "Timeline", "Shipment"] as const;

type Props = { id: string; onClose: () => void; onChange: () => void };

export function DeliveryPanel({ id, onClose, onChange }: Props) {
  const { data: delivery, error, setData } = useLive<DeliveryDetail>(`/ops/chats/${id}`, 2);
  const [tab, setTab] = useState<(typeof TABS)[number]>("Chat");
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const closeOnEscape = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  });

  // Every action returns the updated delivery
  async function act(name: "takeover" | "release" | "resolve" | "messages", body = {}) {
    setBusy(true);
    setProblem("");
    try {
      setData(await post<DeliveryDetail>(`/ops/chats/${id}/${name}`, body));
      onChange();
      return true;
    } catch (failure) {
      setProblem(failure instanceof ApiError ? failure.message : "No connection. Please try again.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  const box = "fixed inset-0 z-10 flex flex-col overflow-hidden bg-white sm:left-auto sm:w-[470px] sm:shadow-[-10px_0_40px_#241a1d40] xl:sticky xl:top-4 xl:h-[min(840px,calc(100dvh-32px))] xl:w-auto xl:rounded-xl xl:border xl:border-line xl:shadow-none";
  const closeButton = <button onClick={onClose} aria-label="Close" className="grid size-11 flex-none place-items-center rounded-lg hover:bg-paper"><X size={20} aria-hidden /></button>;
  if (!delivery) return <aside className={box}><div className="flex items-center justify-between p-4">{error?.message ?? "Loading…"}{closeButton}</div></aside>;

  const initials = delivery.name.split(" ").map((word) => word[0]).join("").slice(0, 2).toUpperCase();
  return (
    <aside className={box} aria-label={`Delivery for ${delivery.name}`}>
      <header className="border-b border-line px-4 pt-3.5 pb-3">
        <div className="flex items-center gap-2.5">
          <span aria-hidden className="grid size-11 flex-none place-items-center rounded-full bg-[#f3dfe6] font-semibold text-wine">{initials}</span>
          <div className="min-w-0 flex-1 leading-tight">
            <h2 className="truncate text-xl font-semibold">{delivery.name}</h2>
            <span className="text-sm text-soft">{LANGUAGES[delivery.language]}, {problemName(delivery.problem).toLowerCase()}</span>
          </div>
          <StatusBadge status={delivery.status} />
          {closeButton}
        </div>
        <p className="mt-2.5 flex gap-2 text-[15px] leading-snug">
          <ScrollText size={18} className="mt-0.5 flex-none text-wine" aria-hidden />
          <span><b className="font-semibold">Summary</b> {delivery.summary}</span>
        </p>
        {delivery.reasons.length > 0 && !delivery.taken_over && (
          <div className="mt-2.5 flex items-center gap-3 rounded-lg bg-[#fff4d8] px-3 py-2 text-[15px] leading-snug text-[#4a3300]">
            <Priority delivery={delivery} />
            <span className="flex-1">{delivery.reasons.join(". ")}</span>
            <b className="font-semibold whitespace-nowrap"><NextStep delivery={delivery} /></b>
          </div>
        )}
        {delivery.taken_over && (
          <div role="status" className="mt-2.5 flex items-center gap-2.5 rounded-lg bg-[#fdf0cb] py-1.5 pr-1.5 pl-3 text-[15px] leading-tight text-[#4a3300]">
            <Pause size={18} className="flex-none" aria-hidden />
            <span className="flex-1"><b className="block font-semibold">AI paused</b>You are replying to {delivery.name.split(" ")[0]}</span>
            <Button disabled={busy} onClick={() => act("release")}><Play size={17} aria-hidden />Resume AI</Button>
          </div>
        )}
        <div className="mt-2.5 flex gap-2 empty:hidden">
          {!delivery.taken_over && !delivery.opted_out && <Button main disabled={busy} onClick={() => act("takeover")} className="flex-1"><Hand size={18} aria-hidden />Take over</Button>}
          {delivery.phone && !delivery.opted_out && (
            <a href={`tel:${delivery.phone}`} className="inline-flex min-h-11 flex-1 items-center justify-center gap-2 rounded-lg border border-[#cfc6c9] px-3 font-semibold whitespace-nowrap hover:border-wine"><Phone size={17} aria-hidden />{delivery.phone}</a>
          )}
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-x-5 text-[15px] font-medium text-wine">
          <a href={`/chat/${id}`} target="_blank" rel="noreferrer" className="flex min-h-9 items-center gap-1.5 hover:underline"><ExternalLink size={16} aria-hidden />Customer page</a>
          {delivery.status !== "resolved" && <button disabled={busy} onClick={() => act("resolve")} className="flex min-h-9 items-center gap-1.5 hover:underline"><CheckCheck size={16} aria-hidden />Mark resolved</button>}
        </div>
        {(problem || error) && <p role="alert" className="text-[#a3182c]">{problem || error?.message}</p>}
      </header>

      <div role="group" aria-label="View" className="flex gap-6 border-b border-line px-5">
        {TABS.map((name) => (
          <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)} className="min-h-11 border-b-3 border-transparent font-medium text-soft aria-pressed:border-wine aria-pressed:font-semibold aria-pressed:text-wine">{name}</button>
        ))}
      </div>

      {tab === "Chat" && <ChatTab delivery={delivery} busy={busy} onReply={(text) => act("messages", { text })} />}
      {tab === "Timeline" && <TimelineTab events={delivery.events} />}
      {tab === "Shipment" && <ShipmentTab delivery={delivery} />}
    </aside>
  );
}
