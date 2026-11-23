import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { HomePage } from './pages/HomePage'
import { ClustersPage } from './pages/ClustersPage'
import { GeographyPage } from './pages/GeographyPage'
import { InterventionsPage } from './pages/InterventionsPage'
import { ModelInsightsPage } from './pages/ModelInsightsPage'
import { ResearchPage } from './pages/ResearchPage'
import { OverviewPage } from './pages/OverviewPage'

export function App() {
  return <BrowserRouter><Routes><Route element={<AppShell />}><Route path="/" element={<HomePage />} /><Route path="/clusters" element={<ClustersPage />} /><Route path="/geography" element={<GeographyPage />} /><Route path="/interventions" element={<InterventionsPage />} /><Route path="/model-insights" element={<ModelInsightsPage />} /><Route path="/research" element={<ResearchPage />} /><Route path="/overview" element={<OverviewPage />} /><Route path="*" element={<Navigate to="/" replace />} /></Route></Routes></BrowserRouter>
}
