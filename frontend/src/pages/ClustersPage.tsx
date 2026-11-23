import { ArrowUpRight, Info } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { PageIntro, MetricCard } from '../components/PageIntro'
import { PrevalenceChart } from '../components/PrevalenceChart'
import { Section, SectionHeader } from '../components/Section'
import { StatePanel } from '../components/StatePanel'
import { useRemoteData } from '../hooks'
import { api } from '../services/api/client'
import type { ClusterProfile } from '../types'
import { formatCount, formatPercent, titleCase } from '../utils'

function ProbabilityBars({ cluster }: { cluster: ClusterProfile }) {
  const probabilities = Object.entries(cluster.barrier_response_probabilities).sort(([, a], [, b]) => b - a)
  return <div className="probability-bars">{probabilities.map(([key, value]) => <div className="probability-row" key={key}><div className="probability-label"><span>{titleCase(key)}</span><strong className="mono">{formatPercent(value, 1)}</strong></div><div className="probability-track"><span style={{ width: `${Math.min(100, Math.max(0, value * 100))}%` }} /></div></div>)}</div>
}

export function ClustersPage() {
  const live = useRemoteData(api.clusters)
  const [expanded, setExpanded] = useState<string | null>(null)
  const clusters = [...(live.data ?? [])].sort((a, b) => Number(a.cluster_code) - Number(b.cluster_code))
  const eligible = clusters.reduce((sum, item) => sum + item.sample_household_count, 0)
  return <div className="page-shell"><PageIntro eyebrow="RESEARCH / 01 — CLUSTER ANALYSIS" title="Three ways access can become a barrier." description="The live service groups eligible rural households by the pattern of access barriers they reported. These are provisional profiles, not diagnoses, and their prevalence applies only to the eligible analytical population." ><Link to="/model-insights" className="text-link">How the model was evaluated <ArrowUpRight size={14} /></Link></PageIntro>
    <div className="metric-grid three"><MetricCard label="Eligible population" value={live.state === 'ready' ? formatCount(eligible) : '—'} detail="Sum of live cluster profiles" accent /><MetricCard label="Observed classes" value={live.state === 'ready' ? formatCount(clusters.length) : '—'} detail="Returned by `/api/clusters`" /><MetricCard label="Model status" value={clusters[0]?.model_status ?? '—'} detail="Returned by the reference profiles" /></div>
    {live.state !== 'ready' ? <div className="page-state"><StatePanel state={live.state} title="Cluster profiles are not loaded" description="The live class labels, sizes, probabilities, and limitations will appear here when `/api/clusters` responds." onRetry={live.retry} /></div> : <><Section className="cluster-overview"><SectionHeader index="01" eyebrow="LIVE MODEL / PREVALENCE" title="A weighted view changes the emphasis, not the story." copy="Both prevalence series below are read from the saved model aggregate response. The eligible denominator is the live sum of returned class sizes." /><div className="chart-card"><div className="chart-card-top"><div><span className="eyebrow">CLASS PREVALENCE</span><h3>Live model distribution</h3></div><span className="data-badge"><span className="status-dot signal-dot" /> API connected</span></div><PrevalenceChart clusters={clusters} /></div></Section><Section className="profiles-section"><SectionHeader index="02" eyebrow="THE LIVE PROFILES" title="Read the signal, then read its boundary." copy="Barrier probabilities and interpretations below come directly from the cluster profile responses." /><div className="profile-stack">{clusters.map((profile, index) => <article className={`profile-card profile-${profile.cluster_code}`} key={profile.id}><div className="profile-top"><span className="profile-index mono">0{index + 1}</span><div><span className="eyebrow">{profile.model_status}</span><h3>{profile.label}</h3></div><span className="profile-count mono">{formatCount(profile.sample_household_count)} HH</span></div><div className="profile-body"><div><p>{profile.interpretation}</p><span className="signal-callout"><span className="signal-dot status-dot" />{formatPercent(profile.sample_prevalence, 1)} unweighted · {formatPercent(profile.weighted_prevalence, 1)} weighted</span></div><div className="profile-metrics"><span className="mono">BARRIER PROBABILITIES <strong>{Object.keys(profile.barrier_response_probabilities).length}</strong></span><button className="text-link probability-toggle" type="button" onClick={() => setExpanded(expanded === profile.cluster_code ? null : profile.cluster_code)}>{expanded === profile.cluster_code ? 'Hide comparison' : 'Show comparison'} <ArrowUpRight size={14} /></button></div><div className="profile-boundary"><Info size={15} /><span>{profile.limitations.join(' ')}</span></div></div>{expanded === profile.cluster_code && <div className="profile-probabilities"><ProbabilityBars cluster={profile} /></div>}</article>)}</div></Section></>}
  </div>
}
