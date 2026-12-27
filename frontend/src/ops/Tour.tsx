import { useEffect, useRef, useState } from "react";
import { Button } from "../shared/Button";

// Each tip points at the element with the same data-tour name
const TIPS = [
  { target: "deliveries", title: "Deliveries", text: "Every failed delivery is here. The bot chats with the customers, and you watch." },
  { target: "summary", title: "This week's numbers", text: "How many customers replied, how many deliveries were rescued, and the freight saved." },
  { target: "search", title: "Search", text: "Find a delivery by customer name, parcel number or city, or pick one brand." },
  { target: "status", title: "Status filters", text: "Start with Needs attention. Those customers are waiting for a person." },
  { target: "delivery", title: "A delivery", text: "The most urgent is on top. Click one to read the chat, call the customer or take over from the bot." },
  { target: "reports", title: "Reports", text: "Rescue rate, reasons for failure, AI cost and the test on 300 sample chats." },
];

export function Tour({ onClose }: { onClose: () => void }) {
  const [step, setStep] = useState(0);
  const [box, setBox] = useState<DOMRect>();
  const dialog = useRef<HTMLDialogElement>(null);
  const tip = TIPS[step];

  // A real dialog keeps the keyboard inside the tour, and Escape closes it
  useEffect(() => {
    dialog.current?.showModal();
    dialog.current?.querySelector<HTMLElement>("button:last-of-type")?.focus(); // so Enter means Next, not Skip
  }, []);

  // Find the element, and keep following it because the live list can move it
  useEffect(() => {
    const find = () => document.querySelector(`[data-tour=${tip.target}]`);
    const measure = () => setBox(find()?.getBoundingClientRect());
    find()?.scrollIntoView({ block: "center" });
    measure();
    const timer = setInterval(measure, 200);
    return () => clearInterval(timer);
  }, [tip.target]);

  // The card goes below the element, or above it when there is no room
  const width = Math.min(340, window.innerWidth - 32);
  const left = Math.max(16, Math.min(box?.left ?? 16, window.innerWidth - width - 16));
  const fitsBelow = !box || box.bottom + 240 < window.innerHeight;
  const place = fitsBelow ? { top: (box?.bottom ?? 80) + 16 } : { bottom: window.innerHeight - box.top + 16 };

  return (
    <dialog ref={dialog} onClose={onClose} aria-labelledby="tour-title" className="fixed inset-0 m-0 size-full max-h-none max-w-none overflow-hidden bg-transparent backdrop:bg-transparent">
      <div
        aria-hidden
        className="fixed rounded-xl border-3 border-gold shadow-[0_0_0_9999px_#1a0a10b3]"
        style={box && { top: box.top - 6, left: box.left - 6, width: box.width + 12, height: box.height + 12 }}
      />
      <div className="fixed rounded-xl bg-white p-5 text-ink shadow-xl" style={{ width, left, ...place }}>
        <div aria-live="polite">
          <p className="text-sm text-soft">Tip {step + 1} of {TIPS.length}</p>
          <h2 id="tour-title" className="text-xl font-semibold">{tip.title}</h2>
          <p className="mt-1 leading-snug">{tip.text}</p>
        </div>
        <div className="mt-4 flex items-center gap-2">
          <button onClick={onClose} className="mr-auto min-h-11 font-medium text-soft hover:underline">Skip</button>
          {step > 0 && <Button onClick={() => setStep(step - 1)}>Back</Button>}
          <Button main onClick={() => (step < TIPS.length - 1 ? setStep(step + 1) : onClose())}>
            {step < TIPS.length - 1 ? "Next" : "Got it"}
          </Button>
        </div>
      </div>
    </dialog>
  );
}
