import type { ReactNode } from "react";

type Props = { title?: string; action?: ReactNode; className?: string; children: ReactNode };

export function Card({ title, action, className = "", children }: Props) {
  return (
    <section className={`min-w-0 rounded-[18px] border border-line bg-white p-5 shadow-[0_1px_3px_rgb(36_26_29/0.06)] sm:p-6 ${className}`}>
      {title && (
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl leading-tight font-semibold">{title}</h2>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
