import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuditPage } from "./pages/AuditPage";
import { ContractDetailPage } from "./pages/ContractDetailPage";
import { ContractsPage } from "./pages/ContractsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { PlaybookPage } from "./pages/PlaybookPage";
import { ReviewPage } from "./pages/review/ReviewPage";
import { UploadPage } from "./pages/UploadPage";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/contracts" replace />} />
        <Route path="contracts" element={<ContractsPage />} />
        <Route path="contracts/new" element={<UploadPage />} />
        <Route path="contracts/:id" element={<ContractDetailPage />} />
        <Route path="reviews/:id" element={<ReviewPage />} />
        <Route path="playbook" element={<PlaybookPage />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="audit" element={<AuditPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
