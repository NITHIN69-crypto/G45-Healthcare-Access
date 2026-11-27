import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'

const HomePage = lazy(() => import('./pages/HomePage').then((module) => ({ default: module.HomePage })))
const ClustersPage = lazy(() => import('./pages/ClustersPage').then((module) => ({ default: module.ClustersPage })))
const GeographyPage = lazy(() => import('./pages/GeographyPage').then((module) => ({ default: module.GeographyPage })))
const InterventionsPage = lazy(() => import('./pages/InterventionsPage').then((module) => ({ default: module.InterventionsPage })))
const ModelInsightsPage = lazy(() => import('./pages/ModelInsightsPage').then((module) => ({ default: module.ModelInsightsPage })))
const ResearchPage = lazy(() => import('./pages/ResearchPage').then((module) => ({ default: module.ResearchPage })))
const OverviewPage = lazy(() => import('./pages/OverviewPage').then((module) => ({ default: module.OverviewPage })))

export function App() {
  return <BrowserRouter><Suspense fallback={<div className="page-shell"><div className="page-state">Loading page…</div></div>}><Routes><Route element={<AppShell />}><Route path="/" element={<HomePage />} /><Route path="/clusters" element={<ClustersPage />} /><Route path="/geography" element={<GeographyPage />} /><Route path="/interventions" element={<InterventionsPage />} /><Route path="/model-insights" element={<ModelInsightsPage />} /><Route path="/research" element={<ResearchPage />} /><Route path="/overview" element={<OverviewPage />} /><Route path="*" element={<Navigate to="/" replace />} /></Route></Routes></Suspense></BrowserRouter>
}
