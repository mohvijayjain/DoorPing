import { SendHorizontal } from "lucide-react";

type Props = {
  value: string;
  onChange: (text: string) => void;
  onSend: () => void;
  placeholder: string;
  disabled?: boolean;
  maxLength: number;
};

export function MessageBox({ value, onChange, onSend, placeholder, disabled, maxLength }: Props) {
  return (
    <form
      className="flex gap-2.5"
      onSubmit={(event) => {
        event.preventDefault();
        if (value.trim()) onSend();
      }}
    >
      <input
        aria-label={placeholder}
        placeholder={placeholder}
        value={value}
        maxLength={maxLength}
        disabled={disabled}
        onChange={(event) => onChange(event.target.value)}
        className="min-h-12 min-w-0 flex-1 rounded-full border border-[#cfc6c9] bg-white px-[18px] disabled:bg-paper"
      />
      <button disabled={disabled} aria-label="Send" className="grid size-12 flex-none place-items-center rounded-full bg-wine text-white transition-colors hover:bg-plum disabled:opacity-50">
        <SendHorizontal size={20} aria-hidden />
      </button>
    </form>
  );
}
