import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { CustomerPage } from "./customer/CustomerPage";

// Loaded only when needed, so the customer's phone never downloads the console and charts
const OpsLayout = lazy(() => import("./ops/OpsLayout"));
const DeliveriesPage = lazy(() => import("./ops/DeliveriesPage"));
const ReportsPage = lazy(() => import("./reports/ReportsPage"));

export function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={null}>
        <Routes>
          <Route path="/chat/:chatId" element={<CustomerPage />} />
          <Route element={<OpsLayout />}>
            <Route path="/" element={<DeliveriesPage />} />
            <Route path="/reports" element={<ReportsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
