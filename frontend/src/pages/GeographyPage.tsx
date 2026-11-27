import { ArrowUpRight, MapPinOff, Search, ShieldAlert } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { PageIntro, MetricCard } from '../components/PageIntro'
import { Section, SectionHeader } from '../components/Section'
import { StatePanel } from '../components/StatePanel'
import { useRemoteData } from '../hooks'
import { api } from '../services/api/client'
import type { District } from '../types'
import { formatCount, formatPercent, titleCase } from '../utils'

const classCodes = ['1', '2', '3'] as const
const classColors = { '1': '#ff5a1f', '2': '#7d78d9', '3': '#54a998' }

function DistrictShareProfile({ district }: { district: District }) {
  const shares = classCodes.map((code) => ({
    code,
    count: district.class_counts[code] ?? 0,
    share: district.weighted_class_prevalence[code] ?? 0,
  }))

  return <div className="district-share-profile">
    <div className="district-share-topline">
      <div><span className="eyebrow">WEIGHTED CLASS SHARES</span><h4>Selected district distribution</h4></div>
      <span className="district-chart-note">Weighted estimates · eligible sample</span>
    </div>
    <div className="district-share-legend" aria-label="Class legend">
      {shares.map(({ code }) => <span key={code}><i style={{ backgroundColor: classColors[code] }} />Class {code}</span>)}
    </div>
    <div className="district-share-track" role="img" aria-label={`Weighted class shares for source district ${district.district_code}`}>
      {shares.map(({ code, count, share }) => <span key={code} className="district-share-segment" style={{ width: `${Math.min(100, Math.max(0, share * 100))}%`, backgroundColor: classColors[code] }} title={`Class ${code}: ${formatPercent(share, 1)} weighted share; ${formatCount(count)} eligible households`} />)}
    </div>
    <div className="district-class-counts">
      {shares.map(({ code, count, share }) => <div className="district-class-card" key={code} title={`Class ${code}: ${formatCount(count)} eligible households; ${formatPercent(share, 1)} weighted share`}>
        <span className="district-class-label"><i style={{ backgroundColor: classColors[code] }} />CLASS {code}</span>
        <strong>{formatCount(count)}</strong>
        <small>{formatPercent(share, 1)} weighted share</small>
      </div>)}
    </div>
  </div>
}

function DistrictComparisonChart({ districts, selectedCode }: { districts: District[]; selectedCode?: string }) {
  const chartData = useMemo(() => [...districts]
    .sort((a, b) => a.sample_household_count - b.sample_household_count)
    .map((district) => ({
      district_code: district.district_code,
      sample_household_count: district.sample_household_count,
      class1: district.class_counts['1'] ?? 0,
      class2: district.class_counts['2'] ?? 0,
      class3: district.class_counts['3'] ?? 0,
    })), [districts])
  const chartHeight = Math.max(360, chartData.length * 26 + 44)

  return <div className="district-comparison-card">
    <div className="district-chart-heading">
      <div><span className="eyebrow">ALL RETURNED SOURCE DISTRICTS</span><h3>Eligible household counts by class</h3></div>
      <span className="district-chart-note">Bar length = observed-response sample count</span>
    </div>
    <p className="district-chart-copy">Each segment is the actual API class count. Hover or focus a bar segment for its count; select a source code above to review that district’s weighted shares.</p>
    <div className="district-comparison-scroll" role="region" aria-label="Scrollable district household count comparison">
      <ResponsiveContainer width="100%" height={chartHeight}>
        <BarChart data={chartData} layout="vertical" margin={{ top: 4, right: 16, bottom: 8, left: 0 }} barCategoryGap={7}>
          <CartesianGrid stroke="#2a2a2e" horizontal={false} />
          <XAxis type="number" axisLine={false} tickLine={false} tick={{ fill: '#8f8f96', fontSize: 10 }} tickFormatter={(value) => formatCount(Number(value))} label={{ value: 'Eligible households', position: 'insideBottom', offset: -2, fill: '#8f8f96', fontSize: 10 }} />
          <YAxis type="category" dataKey="district_code" width={58} axisLine={false} tickLine={false} tick={{ fill: '#b5b5bb', fontSize: 10, fontFamily: 'var(--mono)' }} />
          <Tooltip cursor={{ fill: '#ffffff08' }} content={({ active, payload, label }) => {
            if (!active || !payload?.length) return null
            const row = payload[0].payload as { sample_household_count: number }
            return <div className="district-chart-tooltip"><strong>Source district {label}</strong><span>Total eligible households: {formatCount(row.sample_household_count)}</span>{payload.map((entry) => <div key={String(entry.dataKey)}><i style={{ backgroundColor: String(entry.color) }} />{String(entry.name)} <b>{formatCount(Number(entry.value))}</b></div>)}</div>
          }} />
          <Legend verticalAlign="top" align="right" height={30} wrapperStyle={{ color: '#b5b5bb', fontSize: 10 }} />
          <Bar dataKey="class1" name="Class 1" stackId="classes" fill={classColors['1']} radius={[3, 0, 0, 3]}>{chartData.map((row) => <Cell key={row.district_code} stroke={row.district_code === selectedCode ? '#ededea' : 'none'} strokeWidth={row.district_code === selectedCode ? 1 : 0} />)}</Bar>
          <Bar dataKey="class2" name="Class 2" stackId="classes" fill={classColors['2']}>{chartData.map((row) => <Cell key={row.district_code} stroke={row.district_code === selectedCode ? '#ededea' : 'none'} strokeWidth={row.district_code === selectedCode ? 1 : 0} />)}</Bar>
          <Bar dataKey="class3" name="Class 3" stackId="classes" fill={classColors['3']} radius={[0, 3, 3, 0]}>{chartData.map((row) => <Cell key={row.district_code} stroke={row.district_code === selectedCode ? '#ededea' : 'none'} strokeWidth={row.district_code === selectedCode ? 1 : 0} />)}</Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
    {selectedCode && <p className="district-selected-note">Selected source district: <strong className="mono">{selectedCode}</strong></p>}
  </div>
}

export function GeographyPage() {
  const districts = useRemoteData(api.districts)
  const [query, setQuery] = useState('')
  const [selectedCode, setSelectedCode] = useState<string | null>(null)
  const allDistricts = districts.data ?? []
  const filtered = useMemo(() => allDistricts.filter((district) => district.district_code.toLowerCase().includes(query.toLowerCase())), [allDistricts, query])
  const selected = allDistricts.find((district) => district.district_code === selectedCode) ?? filtered[0]
  const selectedClasses = selected ? classCodes.filter((code) => code in selected.class_counts).length : 0

  return <div className="page-shell">
    <PageIntro eyebrow="RESEARCH / 02 — GEOGRAPHIC INSIGHTS" title="Geography, without making up the distance." description="The live district endpoint provides source-code-level descriptive aggregates. It does not provide geocoded facility locations, household-to-facility distance, travel time, road accessibility, or facility capacity.">
      <Link to="/research" className="text-link">Read the data limitations <ArrowUpRight size={14} /></Link>
    </PageIntro>

    <div className="metric-grid three">
      <MetricCard label="District summaries" value={districts.state === 'ready' ? formatCount(allDistricts.length) : '—'} detail="Live records from `/api/districts`" accent={districts.state === 'ready'} />
      <MetricCard label="Selected eligible sample" value={selected ? formatCount(selected.sample_household_count) : '—'} detail="Observed-response households in this source code" />
      <MetricCard label="Returned classes" value={selected ? formatCount(selectedClasses) : '—'} detail="Class counts supplied by the selected district response" />
    </div>

    {districts.state !== 'ready' ? <div className="page-state"><StatePanel state={districts.state} title="District summaries are not loaded" description="The district comparison uses live source-code summaries from `/api/districts`; no decorative map or invented location metric is shown." onRetry={districts.retry} /></div> : <>
      <Section className="district-explorer">
        <SectionHeader index="01" eyebrow="SOURCE DISTRICT COMPARISON" title="Search the observed geography." copy="District codes are NSS source district codes, not geocoded regions. Choose a returned code to inspect its actual sample count, class counts, and weighted shares." />
        <div className="district-layout">
          <div className="district-list">
            <label className="search-field"><Search size={16} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search district code" aria-label="Search district code" /></label>
            <div className="district-list-scroll" role="group" aria-label="District source codes">
              {filtered.map((district) => <button className={`district-list-item ${selected?.district_code === district.district_code ? 'selected' : ''}`} key={district.district_code} type="button" aria-pressed={selected?.district_code === district.district_code} onClick={() => setSelectedCode(district.district_code)}>
                <span className="district-code mono">{district.district_code}</span><span className="district-list-count">{formatCount(district.sample_household_count)} <small>households</small></span><ArrowUpRight size={14} aria-hidden="true" />
              </button>)}
              {filtered.length === 0 && <p className="empty-copy">No returned district code matches this search.</p>}
            </div>
          </div>

          <div className="district-detail">
            {selected ? <>
              <div className="district-detail-head">
                <div><span className="eyebrow">SOURCE DISTRICT CODE</span><h3 className="mono">{selected.district_code}</h3></div>
                <div className="district-sample-summary"><strong>{formatCount(selected.sample_household_count)}</strong><span>eligible households</span></div>
              </div>
              <DistrictShareProfile district={selected} />
              <p className="district-estimate-note">Descriptive estimates based on the eligible observed-response sample for this source district. Blank or unobserved responses are not treated as evidence that a household had no access barrier.</p>
              <div className="profile-boundary"><ShieldAlert size={15} /><span>{selected.limitations.join(' ')}</span></div>
            </> : <p className="empty-copy">No district is available for the current search.</p>}
          </div>
        </div>

        <DistrictComparisonChart districts={allDistricts} selectedCode={selected?.district_code} />
      </Section>

      <Section className="geography-boundary">
        <div className="geography-notice">
          <div className="notice-mark"><MapPinOff size={25} /></div>
          <div><span className="eyebrow accent-text">NOT IN THE CURRENT DATASET OR API CONTRACT</span><h2>Geographic evidence should earn its coordinates.</h2>
            <p>The available data contains district source codes and aggregate class summaries only. These are unavailable data variables, not failed API requests:</p>
            <ul className="geography-unavailable-list">
              <li>Household-to-facility distance</li><li>Travel-time estimates</li><li>Road-accessibility metrics</li>
            </ul>
            <p>No facility coordinates, facility markers, or district names are inferred or displayed.</p>
            <Link to="/research" className="button button-quiet">View data inventory <ArrowUpRight size={15} /></Link>
          </div>
        </div>
        {selected?.unavailable_metrics.length ? <div className="district-unavailable-fields"><span className="eyebrow">UNAVAILABLE METRICS REPORTED BY THE DISTRICT API</span><p>These fields are absent from the current research dataset and response contract:</p><div>{selected.unavailable_metrics.map((metric) => <span className="district-unavailable-chip" key={metric}>{titleCase(metric)}</span>)}</div></div> : null}
      </Section>
    </>}
  </div>
}
