import { evaluation } from "../data/evaluation";
import { Card } from "./Card";

export function EvaluationCard() {
  return (
    <Card title="Test on the client's 300 sample chats">
      <div className="grid items-center gap-x-10 gap-y-4 md:grid-cols-[auto_1fr]">
        <p>
          <b className="block text-[44px] leading-none font-bold text-wine">{evaluation.right} of {evaluation.total}</b>
          <span className="text-soft">ended with the right change</span>
        </p>
        <ul className="grid gap-x-8 sm:grid-cols-2 lg:grid-cols-3">
          {evaluation.groups.map((group) => (
            <li key={group.name} className="flex justify-between gap-3 border-b border-line py-2">
              {group.name}<b className="font-semibold">{group.right} of {group.total}</b>
            </li>
          ))}
        </ul>
      </div>
      <p className="mt-4 text-[15px] leading-normal text-soft">
        Replayed on 27 December with a fake courier system and our word rules, without the LLM. We also used these chats while building, so real customers will be harder.
      </p>
    </Card>
  );
}
