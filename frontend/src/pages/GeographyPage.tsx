import { ArrowUpRight, MapPinOff, Search, ShieldAlert } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageIntro, MetricCard } from '../components/PageIntro'
import { Section, SectionHeader } from '../components/Section'
import { StatePanel } from '../components/StatePanel'
import { useRemoteData } from '../hooks'
import { api } from '../services/api/client'
import type { District } from '../types'
import { formatCount, formatPercent } from '../utils'

function DistrictBars({ district }: { district: District }) {
  return <div className="district-bars">{Object.entries(district.weighted_class_prevalence).map(([key, value]) => <div className="district-bar" key={key}><div><span>Class {key}</span><strong className="mono">{formatPercent(value, 1)}</strong></div><span className="district-track"><i style={{ width: `${Math.min(100, Math.max(0, value * 100))}%` }} /></span></div>)}</div>
}

export function GeographyPage() {
  const districts = useRemoteData(api.districts)
  const [query, setQuery] = useState('')
  const [selectedCode, setSelectedCode] = useState<string | null>(null)
  const filtered = useMemo(() => (districts.data ?? []).filter((district) => district.district_code.toLowerCase().includes(query.toLowerCase())), [districts.data, query])
  const selected = filtered.find((district) => district.district_code === selectedCode) ?? filtered[0]
  return <div className="page-shell"><PageIntro eyebrow="RESEARCH / 02 — GEOGRAPHIC INSIGHTS" title="Geography, without making up the distance." description="The live district endpoint provides source-code-level descriptive aggregates. It does not provide geocoded facility locations, household-to-facility distance, travel time, road accessibility, or facility capacity." ><Link to="/research" className="text-link">Read the data limitations <ArrowUpRight size={14} /></Link></PageIntro>
    <div className="metric-grid three"><MetricCard label="District summaries" value={districts.state === 'ready' ? formatCount(districts.data?.length) : '—'} detail="Returned by `/api/districts`" accent={districts.state === 'ready'} /><MetricCard label="Household distance" value="—" detail="Unavailable in the backend contract" /><MetricCard label="Travel time" value="—" detail="Unavailable in the backend contract" /></div>
    {districts.state !== 'ready' ? <div className="page-state"><StatePanel state={districts.state} title="District summaries are not loaded" description="No decorative map or invented location metric is shown. Connect `/api/districts` to populate actual source-code comparisons." onRetry={districts.retry} /></div> : <><Section className="district-explorer"><SectionHeader index="01" eyebrow="SOURCE DISTRICT COMPARISON" title="Search the observed geography." copy="District codes are NSS source district codes, not geocoded regions. Select a code to inspect live sample counts and weighted class shares." /><div className="district-layout"><div className="district-list"><div className="search-field"><Search size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search district code" aria-label="Search district code" /></div><div className="district-list-scroll">{filtered.map((district) => <button className={`district-list-item ${selected?.district_code === district.district_code ? 'selected' : ''}`} key={district.district_code} type="button" onClick={() => setSelectedCode(district.district_code)}><span className="mono">{district.district_code}</span><span>{formatCount(district.sample_household_count)} households</span><ArrowUpRight size={14} /></button>)}{filtered.length === 0 && <p className="empty-copy">No returned district code matches this search.</p>}</div></div><div className="district-detail">{selected ? <><div className="district-detail-head"><div><span className="eyebrow">SOURCE DISTRICT CODE</span><h3>{selected.district_code}</h3></div><span className="mono">{formatCount(selected.sample_household_count)} HH</span></div><DistrictBars district={selected} /><div className="district-class-counts">{Object.entries(selected.class_counts).map(([key, value]) => <div key={key}><span className="mono">CLASS {key}</span><strong>{formatCount(value)}</strong></div>)}</div><div className="profile-boundary"><ShieldAlert size={15} /><span>{selected.limitations.join(' ')}</span></div></> : <p className="empty-copy">Select a returned district code.</p>}</div></div></Section><Section className="geography-boundary"><div className="geography-notice"><div className="notice-mark"><MapPinOff size={25} /></div><div><span className="eyebrow accent-text">NO DECORATIVE MAPS</span><h2>Geographic evidence should earn its coordinates.</h2><p>G45 shows the actual district summaries without implying facility locations or invented access distances.</p><Link to="/research" className="button button-quiet">View data inventory <ArrowUpRight size={15} /></Link></div></div></Section></>}
  </div>
}
