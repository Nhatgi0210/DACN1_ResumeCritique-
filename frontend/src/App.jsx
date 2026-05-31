import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import { useUpload } from "./hooks/useUpload";
import ProcessingPage from "./pages/ProcessingPage";
import ResultPage from "./pages/ResultPage";
import UploadPage from "./pages/UploadPage";

function AppRoutes() {
  const uploadState = useUpload();

  return (
    <Routes>
      <Route path="/" element={<UploadPage uploadState={uploadState} />} />
      <Route
        path="/processing/:analysisId"
        element={<ProcessingPage uploadState={uploadState} />}
      />
      <Route
        path="/result/:analysisId"
        element={<ResultPage uploadState={uploadState} />}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
