import { CalendarCheck, MessageSquareOff } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { ApiError, post, useLive } from "../shared/api";
import { Bubble, type Message } from "../shared/Bubble";
import { Button } from "../shared/Button";
import { dayOf, rupees } from "../shared/format";
import { Logo } from "../shared/Logo";
import { MessageBox } from "../shared/MessageBox";
import { DayPicker } from "./DayPicker";
import { ParcelStrip } from "./ParcelStrip";
import { type Language, WORDS } from "./words";

export type CustomerChat = {
  brand: string | null;
  awb: string;
  cash_to_pay: number;
  language: Language;
  messages: Message[];
  booked: { day: string; slot: string } | null;
  stopped: boolean;
  buttons: string[];
  days: { name: string; date: string }[];
  slots: string[];
};

export function CustomerPage() {
  const { chatId } = useParams();
  const { data: chat, error, setData } = useLive<CustomerChat>(`/chats/${chatId}`, 5);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState<Message | null>(null);
  const [problem, setProblem] = useState("");
  const stopDialog = useRef<HTMLDialogElement>(null);
  const end = useRef<HTMLDivElement>(null);

  const messageCount = (chat?.messages.length ?? 0) + (sending ? 1 : 0);
  const choiceCount = (chat?.buttons.length ?? 0) + (chat?.days.length ?? 0);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messageCount, choiceCount]);

  if (!chat) {
    return <p className="p-8 text-center text-lg">{error ? (error.status === 404 ? "This link is not valid." : error.message) : "Loading your delivery…"}</p>;
  }

  const words = WORDS[chat.language];

  async function send(text: string) {
    if (sending) return;
    setProblem("");
    setSending({ id: 0, kind: "customer", text, created_at: new Date().toISOString() });
    try {
      setData(await post<CustomerChat>(`/chats/${chatId}/messages`, { text }));
      setDraft("");
    } catch (failure) {
      setDraft(text); // nothing is lost, they can send it again
      setProblem(failure instanceof ApiError ? failure.message : "No connection. Please send it again.");
    }
    setSending(null);
  }

  // A message we already stored must not show twice while we wait for the answer
  const alreadyShown = sending && chat.messages.some((m) => m.kind === "customer" && m.text === sending.text && m.created_at >= sending.created_at);

  return (
    <div className="flex h-dvh flex-col">
      <header className="bg-wine text-white">
        <div className="mx-auto flex max-w-[860px] items-center gap-3 px-4 py-2.5">
          <span className="grid size-[46px] flex-none place-items-center rounded-full bg-plum"><Logo size={28} /></span>
          <div className="min-w-0 flex-1">
            <h1 className="text-xl leading-tight font-semibold">DoorPing</h1>
            <p className="text-sm leading-tight text-[#ecd3dc]">{words.helper} {chat.brand}</p>
          </div>
          <button
            disabled={chat.stopped}
            aria-label={words.stop}
            onClick={() => stopDialog.current?.showModal()}
            className="flex min-h-11 flex-none items-center gap-2 rounded-lg border border-[#a8687e] px-3 font-medium transition-colors hover:bg-plum disabled:opacity-50"
          >
            <MessageSquareOff size={18} aria-hidden />
            <span className="sm:hidden">Stop</span>
            <span className="hidden sm:inline">{words.stop}</span>
          </button>
        </div>
      </header>
      <ParcelStrip chat={chat} />

      <main className="chat-pattern flex-1 overflow-y-auto">
        <div className="mx-auto flex max-w-[860px] flex-col gap-2.5 px-4 py-4" aria-live="polite">
          {chat.messages.map((message, index) => (
            <div key={message.id} className="contents">
              {(index === 0 || dayOf(message.created_at) !== dayOf(chat.messages[index - 1].created_at)) && (
                <span className="self-center rounded-md bg-white px-3 py-0.5 text-sm text-soft shadow-sm">{dayOf(message.created_at)}</span>
              )}
              <Bubble message={message} mine={message.kind === "customer"} tick={message.kind === "customer" ? "read" : undefined} showSender={message.kind === "ops"} />
            </div>
          ))}
          {sending && !alreadyShown && <Bubble message={sending} mine tick="sent" />}
          {sending && (
            <p role="status" aria-label="Assistant is typing" className="typing flex gap-1.5 self-start rounded-[4px_14px_14px_14px] bg-white p-3.5 shadow-sm"><i /><i /><i /></p>
          )}
          {!sending && chat.booked && (
            <section className="w-full max-w-[430px] rounded-[4px_14px_14px_14px] bg-[#e3f4ea] p-3.5 text-[#12442a] shadow-sm">
              <h2 className="flex items-center gap-2.5 text-lg font-semibold"><CalendarCheck size={24} className="text-[#1d7a48]" aria-hidden />{words.booked}</h2>
              <p>{chat.booked.day}, {chat.booked.slot}</p>
              {chat.cash_to_pay > 0 && <p>{words.cash} <b className="font-semibold">{rupees(chat.cash_to_pay)}</b></p>}
            </section>
          )}
          {!sending && chat.buttons.length > 0 && (
            <div className="flex w-full max-w-[430px] flex-wrap gap-2">
              {chat.buttons.map((text, index) => (
                <Button key={text} main={index === 0} onClick={() => send(text)} className="min-h-12 flex-1 whitespace-nowrap">{text}</Button>
              ))}
            </div>
          )}
          {!sending && chat.days.length > 0 && <DayPicker chat={chat} onChoose={send} />}
          <div ref={end} />
        </div>
      </main>

      <footer className="border-t border-line bg-white">
        <div className="mx-auto max-w-[860px] px-4 pt-2.5 pb-3.5">
          {(problem || error) && <p role="alert" className="mb-2 text-[#a3182c]">{problem || error?.message}</p>}
          <MessageBox value={draft} onChange={setDraft} onSend={() => { send(draft.trim()); setDraft(""); }} placeholder={chat.stopped ? words.stopped : words.write} disabled={chat.stopped || sending !== null} maxLength={500} />
        </div>
      </footer>

      <dialog ref={stopDialog} className="m-auto w-[min(380px,calc(100%-32px))] rounded-2xl p-6 text-ink backdrop:bg-ink/60">
        <h2 className="text-xl font-semibold">{words.sure}</h2>
        <p className="mt-1.5 mb-5 text-soft">{words.sureText}</p>
        <div className="flex flex-wrap justify-end gap-2">
          <Button onClick={() => stopDialog.current?.close()}>{words.cancel}</Button>
          <Button main onClick={() => { stopDialog.current?.close(); send("STOP"); }}>{words.stop}</Button>
        </div>
      </dialog>
    </div>
  );
}
