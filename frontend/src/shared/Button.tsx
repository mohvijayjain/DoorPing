import type { ButtonHTMLAttributes } from "react";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { main?: boolean };

export function Button({ main, className = "", ...rest }: Props) {
  const look = main ? "border-wine bg-wine text-white hover:bg-plum" : "border-[#cfc6c9] bg-white hover:border-wine hover:text-wine";
  return (
    <button
      {...rest}
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border px-4 leading-tight font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${look} ${className}`}
    />
  );
}
