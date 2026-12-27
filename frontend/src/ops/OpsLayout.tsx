import { Lightbulb, LogOut } from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate, useOutletContext } from "react-router-dom";
import type { Report } from "../data/report";
import { post, useLive } from "../shared/api";
import { Logo } from "../shared/Logo";
import { Login } from "./Login";
import { Tour } from "./Tour";
import { WeekSummary } from "./WeekSummary";

// Both ops pages use the report, so it is loaded once here
export const useReport = () => useOutletContext<Report>();

export default function OpsLayout() {
  const { data: report, error, reload } = useLive<Report>("/ops/report", 10);
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  const onReports = pathname === "/reports";

  // The tour opens by itself on the first visit, and later from the Tips button
  const [touring, setTouring] = useState(pathname === "/" && !search && !localStorage.getItem("tourSeen"));
  function closeTour() {
    localStorage.setItem("tourSeen", "yes");
    setTouring(false);
  }

  if (error?.status === 401) return <Login onDone={reload} />;
  if (!report) return <p className="p-8 text-center text-lg">{error?.message ?? "Loading…"}</p>;

  const link = "rounded-lg px-3.5 py-2 font-medium text-[#f0dbe2] transition-colors hover:bg-plum aria-[current=page]:bg-white aria-[current=page]:font-semibold aria-[current=page]:text-wine";
  return (
    <>
      <header className="bg-wine text-white">
        <div className="mx-auto flex min-h-16 max-w-[1360px] items-center gap-3 px-4 sm:gap-7 sm:px-8">
          <span className="flex items-center gap-2.5 text-xl font-bold"><Logo /><span className="hidden sm:inline">DoorPing</span></span>
          <nav aria-label="Main" className="mr-auto flex gap-1">
            <NavLink to="/" end data-tour="deliveries" className={link}>Deliveries</NavLink>
            <NavLink to="/reports" data-tour="reports" className={link}>Reports</NavLink>
          </nav>
          <button onClick={() => { navigate("/"); setTouring(true); }} className="flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-lg px-2 text-[15px] hover:bg-plum">
            <Lightbulb size={18} aria-hidden /> <span className="max-sm:sr-only">Tips</span>
          </button>
          <button onClick={async () => { await post("/ops/logout"); reload(); }} className="flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-lg px-2 text-[15px] hover:bg-plum">
            <LogOut size={18} aria-hidden /> <span className="max-sm:sr-only">Sign out</span>
          </button>
        </div>
        {!onReports && <WeekSummary report={report} />}
      </header>
      <Outlet context={report} />
      {touring && <Tour onClose={closeTour} />}
    </>
  );
}
