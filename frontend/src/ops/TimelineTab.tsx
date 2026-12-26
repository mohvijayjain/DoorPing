import type { Message } from "../shared/Bubble";
import { clockWithSeconds, dayOf } from "../shared/format";

const KINDS: Record<string, { name: string; dot: string }> = {
  customer: { name: "Customer", dot: "bg-teal" },
  bot: { name: "Bot", dot: "bg-wine" },
  agent: { name: "AI", dot: "bg-rose" },
  ops: { name: "Ops team", dot: "bg-gold" },
  tms: { name: "System", dot: "bg-soft" },
};

function look(event: Message) {
  if (event.text.startsWith("Saved and checked")) return { name: "Verified in the TMS", dot: "bg-[#256b32]" };
  if (event.text.startsWith("No clear answer")) return { name: "Will retry with the same key", dot: "bg-amber" };
  if (event.text.startsWith("Delivery failed")) return { name: "From the courier", dot: "bg-[#a3182c]" };
  return KINDS[event.kind];
}

export function TimelineTab({ events }: { events: Message[] }) {
  return (
    <ol className="min-h-0 flex-1 overflow-y-auto p-5">
      {events.map((event, index) => {
        const { name, dot } = look(event);
        const newDay = index === 0 || dayOf(event.created_at) !== dayOf(events[index - 1].created_at);
        return (
          <li key={event.id}>
            {newDay && <p className="mb-3 text-sm font-semibold">{dayOf(event.created_at)}</p>}
            <div className="grid grid-cols-[62px_12px_1fr] gap-3 leading-snug">
              <time className="pt-px text-sm text-soft">{clockWithSeconds(event.created_at)}</time>
              <span className="relative">
                <i className={`absolute top-1 left-0 z-1 size-3 rounded-full ${dot}`} />
                {index < events.length - 1 && <i className="absolute top-2 bottom-[-4px] left-[5px] w-0.5 bg-line" />}
              </span>
              <p className="pb-4 wrap-anywhere">{event.text}<span className="block text-sm text-soft">{name}</span></p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
