import { BrowserRouter, Routes, Route } from "react-router-dom"
import Layout from "./components/Layout"
import Overview from "./pages/Overview"
import Targets from "./pages/Targets"
import TargetDetail from "./pages/TargetDetail"
import EvidencePage from "./pages/Evidence"
import OperationMap from "./pages/OperationMap"
import Timeline from "./pages/Timeline"
import Analytics from "./pages/Analytics"
import Harness from "./pages/Harness"

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Overview />} />
          <Route path="/targets" element={<Targets />} />
          <Route path="/targets/:id" element={<TargetDetail />} />
          <Route path="/evidence" element={<EvidencePage />} />
          <Route path="/operation-map" element={<OperationMap />} />
          <Route path="/timeline" element={<Timeline />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/harness" element={<Harness />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
