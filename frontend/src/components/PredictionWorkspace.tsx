import { Check, ChevronRight, CircleAlert, LockKeyhole, ScanSearch } from 'lucide-react'
import { useState } from 'react'

const steps = ['Eligibility', 'Observed responses', 'Review']

export function PredictionWorkspace() {
  const [step, setStep] = useState(0)
  const [acknowledged, setAcknowledged] = useState(false)

  return (
    <section className="prediction-workspace" id="analyze">
      <div className="workspace-heading">
        <div>
          <span className="eyebrow accent-text">HOUSEHOLD ANALYSIS</span>
          <h2>A clearer read on what stands between households and care.</h2>
        </div>
        <span className="mono workspace-id">WORKSPACE / 00{step + 1}</span>
      </div>

      <div className="stepper" aria-label="Household analysis steps">
        {steps.map((label, index) => (
          <button key={label} className={`step ${index === step ? 'active' : ''} ${index < step ? 'complete' : ''}`} onClick={() => setStep(index)} type="button">
            <span>{index < step ? <Check size={13} /> : `0${index + 1}`}</span>{label}
          </button>
        ))}
      </div>

      <div className="workspace-grid">
        <div className="workspace-main">
          {step === 0 && <div className="workspace-section">
            <div className="section-label"><span className="section-number">01</span><div><strong>Check the analysis conditions</strong><p>The reference model is designed for an eligible household with an observed opportunity to report an access barrier.</p></div></div>
            <div className="eligibility-list">
              <div className="eligibility-row"><span className="status-dot neutral-dot" /><div><strong>Eligible rural household context</strong><small>Confirm this household belongs to the intended analytical population.</small></div><span className="mono pending-label">REQUIRED</span></div>
              <div className="eligibility-row"><span className="status-dot neutral-dot" /><div><strong>Observed barrier-response opportunity</strong><small>Blank or unavailable responses are not treated as barrier-free.</small></div><span className="mono pending-label">REQUIRED</span></div>
              <div className="eligibility-row"><span className="status-dot signal-dot" /><div><strong>Inference service</strong><small>The backend exposes no household classification endpoint or supported input schema.</small></div><span className="mono signal-label">PENDING API</span></div>
            </div>
            <label className="ack-row"><input type="checkbox" checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} /> <span>I understand that an incomplete or unsupported household record should not be classified.</span></label>
            <button className="button button-primary button-wide" type="button" disabled={!acknowledged} onClick={() => setStep(1)}>Continue to observed responses <ChevronRight size={16} /></button>
          </div>}

          {step === 1 && <div className="workspace-section">
            <div className="section-label"><span className="section-number">02</span><div><strong>Observed barrier responses</strong><p>These inputs will be generated directly from the saved model contract once the FastAPI schema is connected.</p></div></div>
            <div className="locked-input-grid">
              {['Response field 01', 'Response field 02', 'Response field 03', 'Response field 04'].map((field) => <div className="locked-input" key={field}><LockKeyhole size={15} /><div><strong>{field}</strong><small>Awaiting exact OpenAPI feature name</small></div></div>)}
            </div>
            <div className="notice notice-warning"><CircleAlert size={17} /><div><strong>Inference is not enabled yet.</strong><p>The connected FastAPI contract is aggregate-only and does not expose a household prediction endpoint. The submit action remains disabled to prevent invented predictions.</p></div></div>
            <div className="button-row"><button className="button button-quiet" type="button" onClick={() => setStep(0)}>Back</button><button className="button button-primary" type="button" disabled>Review inputs <ChevronRight size={16} /></button></div>
          </div>}

          {step === 2 && <div className="workspace-section">
            <div className="section-label"><span className="section-number">03</span><div><strong>Review before submit</strong><p>Review is intentionally visible as a first-class step, even while the real inference route is unavailable.</p></div></div>
            <div className="review-card"><div><span className="mono">ELIGIBILITY</span><strong>Pending supported input fields</strong></div><div><span className="mono">MODEL</span><strong>Aggregate reference model only</strong></div><div><span className="mono">SUBMISSION</span><strong>Disabled until an inference endpoint is documented</strong></div></div>
            <div className="button-row"><button className="button button-quiet" type="button" onClick={() => setStep(1)}>Back</button><button className="button button-primary" type="button" disabled>Analyze household <ScanSearch size={16} /></button></div>
          </div>}
        </div>
        <aside className="workspace-side">
          <span className="side-index mono">THE RESPONSIBLE PATH</span>
          <h3>Good analysis starts with knowing what the data can actually say.</h3>
          <p>G45 does not classify incomplete records as barrier-free. It does not turn a posterior membership probability into a prediction of future healthcare problems.</p>
          <div className="side-rule" />
          <span className="mono side-note">MODEL STATUS</span>
          <strong className="side-status"><span className="status-dot signal-dot" /> Inference contract outstanding</strong>
        </aside>
      </div>
    </section>
  )
}
