import { useEffect, useRef, useState } from "react";
import { Bubble } from "../shared/Bubble";
import { clock } from "../shared/format";
import { MessageBox } from "../shared/MessageBox";
import type { DeliveryDetail } from "./types";

const SUGGESTIONS: Record<string, string[]> = {
  en: ["Hi, I'm from the support team. How can I help?", "May I call you now?", "Which day suits you best?"],
  hinglish: ["Namaste, main support team se hoon. Kaise madad karun?", "Kya hum abhi aapko call karein?", "Aapko kaunsa din theek rahega?"],
  hi: ["नमस्ते, मैं सपोर्ट टीम से हूँ। मैं आपकी क्या मदद करूँ?", "क्या हम अभी आपको कॉल करें?"],
  ta: ["வணக்கம், நான் ஆதரவு குழுவிலிருந்து பேசுகிறேன். எப்படி உதவலாம்?", "இப்போது உங்களை அழைக்கலாமா?"],
};

type Props = { delivery: DeliveryDetail; busy: boolean; onReply: (text: string) => Promise<boolean> };

export function ChatTab({ delivery, busy, onReply }: Props) {
  const [draft, setDraft] = useState("");
  const list = useRef<HTMLDivElement>(null);
  const events = delivery.events.filter((event) => event.kind !== "agent"); // shown in the timeline

  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight;
  }, [events.length]);

  return (
    <>
      <div ref={list} className="chat-pattern flex min-h-0 flex-1 flex-col gap-2.5 overflow-y-auto px-4 py-4" aria-live="polite">
        {events.map((event) =>
          event.kind === "tms" ? (
            <p key={event.id} className="self-center rounded-lg border border-line bg-white px-3 py-1 text-center text-sm leading-snug text-[#4d4347]">
              {event.text} <time className="text-soft">{clock(event.created_at)}</time>
            </p>
          ) : (
            <Bubble key={event.id} message={event} mine={event.kind !== "customer"} showSender />
          ),
        )}
      </div>
      {delivery.taken_over && (
        <div aria-label="Suggested replies" className="flex flex-none gap-2 overflow-x-auto px-4 pt-2.5 [scrollbar-width:none]">
          {SUGGESTIONS[delivery.language].map((text) => (
            <button key={text} onClick={() => setDraft(text)} className="min-h-10 flex-none rounded-full border border-[#d59a12] bg-[#fffaf0] px-3.5 text-[15px] hover:bg-[#fdf0cb]">{text}</button>
          ))}
        </div>
      )}
      <div className="border-line p-4 pt-3">
        <MessageBox
          value={draft}
          onChange={setDraft}
          onSend={async () => { if (await onReply(draft.trim())) setDraft(""); }}
          placeholder={delivery.taken_over ? "Write a reply" : "Take over to reply"}
          disabled={!delivery.taken_over || busy}
          maxLength={1000}
        />
      </div>
    </>
  );
}
