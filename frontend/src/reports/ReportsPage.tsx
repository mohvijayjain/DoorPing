import { useState } from "react";
import { sampleReport } from "../data/sampleReport";
import { useReport } from "../ops/OpsLayout";
import { SandboxNote } from "../shared/SandboxNote";
import { CostSummary } from "./CostSummary";
import { DailyPerformance } from "./DailyPerformance";
import { EvaluationCard } from "./EvaluationCard";
import { FailureReasons } from "./FailureReasons";
import { ImpactBanner } from "./ImpactBanner";
import { KpiCards } from "./KpiCards";
import { OutcomeDonut } from "./OutcomeDonut";
import { ReportHeader } from "./ReportHeader";

export default function ReportsPage() {
  const liveReport = useReport();
  const [showSample, setShowSample] = useState(false);
  const report = showSample ? sampleReport : liveReport;
  return (
    <main className="mx-auto grid max-w-[1360px] gap-5 px-4 pt-7 pb-12 text-base sm:px-8">
      <ReportHeader report={report} onSwitch={() => setShowSample(!showSample)} />
      {report.demo && <SandboxNote className="rounded-xl bg-[#fef6e0] px-4 py-3 text-[#4a3300]" />}
      <ImpactBanner report={report} />
      <KpiCards report={report} />
      {!showSample && <EvaluationCard />}
      <div className="grid gap-5 lg:grid-cols-[minmax(0,8fr)_minmax(0,5fr)]">
        <DailyPerformance key={String(showSample)} days={report.days} />
        <OutcomeDonut outcomes={report.outcomes} />
        <FailureReasons reasons={report.reasons} />
        <CostSummary report={report} />
      </div>
    </main>
  );
}
