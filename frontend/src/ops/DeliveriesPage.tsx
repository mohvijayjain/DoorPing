import { Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useLive } from "../shared/api";
import { clockWithSeconds } from "../shared/format";
import { DeliveryPanel } from "./DeliveryPanel";
import { DeliveryRow } from "./DeliveryRow";
import { type DeliveryList, type Status, STATUS_NAMES } from "./types";

export default function DeliveriesPage() {
  // The open chat is kept in the address bar, so the link can be shared or refreshed
  const [params, setParams] = useSearchParams();
  const openId = params.get("chat");
  const [status, setStatus] = useState<Status | "">("");
  const [brand, setBrand] = useState("");
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");

  // Search only after they stop typing
  useEffect(() => {
    const timer = setTimeout(() => setSearch(typed.trim()), 300);
    return () => clearTimeout(timer);
  }, [typed]);

  const query = new URLSearchParams({ status, brand, search });
  const { data: list, error, reload, updatedAt } = useLive<DeliveryList>(`/ops/chats?${query}`, 4);
  if (!list) return <p className="p-8 text-center">{error?.message ?? "Loading deliveries…"}</p>;

  const total = Object.values(list.counts).reduce((sum, count) => sum + count, 0);
  const pills: [Status | "", string, number][] = [["", "All", total]];
  for (const [key, name] of Object.entries(STATUS_NAMES)) pills.push([key as Status, name, list.counts[key as Status]]);

  return (
    <main className={`mx-auto grid max-w-[1360px] items-start gap-8 bg-white px-4 pt-5 pb-10 sm:px-8 ${openId ? "xl:grid-cols-[minmax(0,1fr)_470px]" : ""}`}>
      <section className="min-w-0">
        <div data-tour="search" className="mb-3 flex gap-2.5">
          <label className="flex min-w-0 flex-1 items-center gap-2 rounded-lg border border-line px-3 text-soft focus-within:border-wine">
            <Search size={18} aria-hidden />
            <input aria-label="Search" placeholder="Name, parcel or city" value={typed} onChange={(event) => setTyped(event.target.value)} className="min-h-11 w-full text-ink outline-none" />
          </label>
          <select aria-label="Brand" value={brand} onChange={(event) => setBrand(event.target.value)} className="max-w-[42%] rounded-lg border border-line bg-white px-2.5">
            <option value="">All brands</option>
            {list.brands.map((name) => <option key={name}>{name}</option>)}
          </select>
        </div>
        <div role="group" aria-label="Status" data-tour="status" className="mb-2 flex flex-wrap gap-2 p-1">
          {pills.map(([key, name, count]) => (
            <button key={key} aria-pressed={status === key} onClick={() => setStatus(key)} className="min-h-11 rounded-lg border border-line px-3 font-medium transition-colors hover:border-wine aria-pressed:border-wine aria-pressed:bg-wine aria-pressed:text-white">
              {name} {count}
            </button>
          ))}
        </div>
        {error
          ? <p role="alert" className="mb-2 px-1 text-[#a3182c]">{error.message}</p>
          : <p className="mb-2 flex items-center gap-2 px-1 text-sm text-soft"><i className="size-2 rounded-full bg-[#2f8a3f]" aria-hidden />Live, updated {clockWithSeconds(updatedAt)}</p>}
        {list.chats.map((delivery, index) => (
          <div key={delivery.id} data-tour={index === 0 ? "delivery" : undefined}>
            <DeliveryRow delivery={delivery} open={delivery.id === openId} onOpen={() => setParams({ chat: delivery.id })} />
          </div>
        ))}
        {list.found === 0 && <p className="border-t border-line p-9 text-center text-soft">{total === 0 ? "No failed deliveries yet. New ones appear here by themselves." : "No deliveries match these filters."}</p>}
        {list.found > list.chats.length && <p className="border-t border-line pt-4 text-center text-soft">Showing the {list.chats.length} most urgent of {list.found}. Search or filter to find others.</p>}
      </section>
      {openId && <DeliveryPanel key={openId} id={openId} onClose={() => setParams({})} onChange={reload} />}
    </main>
  );
}
