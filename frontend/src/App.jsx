import { useState, useEffect, useRef } from 'react'
import { useAuth, SignIn, SignedIn, SignedOut, UserButton } from '@clerk/clerk-react'

// Module-level token getter — set by AuthInit once Clerk is ready
let _getToken = async () => null

function AuthInit() {
  const { getToken } = useAuth()
  useEffect(() => { _getToken = () => getToken() }, [getToken])
  return null
}

async function apiFetch(path, options = {}) {
  const token = await _getToken()
  const res = await fetch(path, {
    ...options,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : { 'X-API-Key': 'dev-key-change-me' }),
      ...options.headers,
    },
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  if (res.status === 204) return null
  return res.json()
}

function fmt(n) {
  if (n == null) return '—'
  return '$' + Number(n).toLocaleString(undefined, { minimumFractionDigits: 0, maximumFractionDigits: 0 })
}

// ── Sidebar ───────────────────────────────────────────────────────────────────

function SidebarStats({ onOpen }) {
  const [stats, setStats] = useState(null)
  const [needsAttention, setNeedsAttention] = useState([])

  useEffect(() => {
    apiFetch('/applications')
      .then(apps => {
        setStats({
          total:    apps.length,
          complete: apps.filter(a => a.status === 'complete').length,
          open:     apps.filter(a => a.status === 'open' || a.status === 'analyzing').length,
        })
        setNeedsAttention(apps.filter(a => a.status === 'open' && a.document_ids?.length > 0))
      })
      .catch(() => {})
  }, [])

  if (!stats) return null

  const tiles = [
    { label: 'Total',    value: stats.total,    color: 'text-white' },
    { label: 'Complete', value: stats.complete,  color: 'text-emerald-400' },
    { label: 'Open',     value: stats.open,      color: 'text-slate-400' },
  ]

  return (
    <div className="px-3 pb-4 border-b border-slate-800">
      <div className="grid grid-cols-3 gap-2">
        {tiles.map(({ label, value, color }) => (
          <div key={label} className="bg-slate-800 rounded-lg px-2 py-2.5 text-center">
            <p className={`text-lg font-bold leading-none ${color}`}>{value}</p>
            <p className="text-xs text-slate-500 mt-1">{label}</p>
          </div>
        ))}
      </div>
      {needsAttention.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-semibold text-amber-500/80 uppercase tracking-wide px-1 mb-1.5 flex items-center gap-1.5">
            <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
            </svg>
            Needs Analysis
          </p>
          {needsAttention.slice(0, 3).map(app => (
            <button key={app.application_id} onClick={() => onOpen(app)}
              className="w-full text-left px-2 py-1.5 rounded-lg hover:bg-slate-800 transition flex items-center gap-2 group">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 shrink-0" />
              <span className="text-xs text-slate-400 group-hover:text-slate-200 truncate transition">{app.borrower_name}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

function GuidelinesPanel() {
  const [open, setOpen] = useState(true)

  const dtiTiers = [
    { range: '≤ 36%',   label: 'Excellent',   color: 'bg-emerald-500' },
    { range: '37–43%',  label: 'Acceptable',  color: 'bg-amber-400' },
    { range: '> 43%',   label: 'High Risk',   color: 'bg-red-500' },
  ]
  const ltvTiers = [
    { range: '≤ 80%',   label: 'No PMI',      color: 'bg-emerald-500' },
    { range: '81–97%',  label: 'PMI Required', color: 'bg-amber-400' },
    { range: '> 97%',   label: 'Ineligible',  color: 'bg-red-500' },
  ]
  const ficoTiers = [
    { range: '740+',     label: 'Very Good / Exceptional', color: 'bg-emerald-500' },
    { range: '670–739',  label: 'Good',                    color: 'bg-amber-400' },
    { range: '< 670',    label: 'Fair / Poor',             color: 'bg-red-500' },
  ]

  const incomeDocs = [
    'Form 1003 (URLA)',
    'Credit Report (FICO)',
    'W-2 — last 2 years',
    'Pay Stubs — 30 days',
    'Tax Returns — 2 years',
    'Bank Stmts — 2–3 months',
  ]

  return (
    <div className="border-t border-slate-800">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center justify-between px-4 py-3 text-xs font-semibold text-slate-400 uppercase tracking-wide hover:text-slate-200 transition"
      >
        Guidelines
        <svg className={`w-3.5 h-3.5 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open && (
        <div className="px-4 pb-4 space-y-4">

          {/* FICO */}
          <div>
            <p className="text-xs font-medium text-slate-500 mb-2">FICO Score</p>
            <div className="space-y-1.5">
              {ficoTiers.map(({ range, label, color }) => (
                <div key={range} className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full shrink-0 ${color}`} />
                  <span className="text-xs text-slate-400 w-14 shrink-0">{range}</span>
                  <span className="text-xs text-slate-500">{label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* DTI */}
          <div>
            <p className="text-xs font-medium text-slate-500 mb-2">DTI Ratio</p>
            <div className="space-y-1.5">
              {dtiTiers.map(({ range, label, color }) => (
                <div key={range} className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full shrink-0 ${color}`} />
                  <span className="text-xs text-slate-400 w-14 shrink-0">{range}</span>
                  <span className="text-xs text-slate-500">{label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* LTV */}
          <div>
            <p className="text-xs font-medium text-slate-500 mb-2">LTV Ratio</p>
            <div className="space-y-1.5">
              {ltvTiers.map(({ range, label, color }) => (
                <div key={range} className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full shrink-0 ${color}`} />
                  <span className="text-xs text-slate-400 w-14 shrink-0">{range}</span>
                  <span className="text-xs text-slate-500">{label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Income docs */}
          <div>
            <p className="text-xs font-medium text-slate-500 mb-2">Required Docs</p>
            <ul className="space-y-1.5">
              {incomeDocs.map(doc => (
                <li key={doc} className="flex items-start gap-2 text-xs text-slate-500">
                  <span className="text-slate-600 mt-px shrink-0">·</span>
                  {doc}
                </li>
              ))}
            </ul>
          </div>

        </div>
      )}
    </div>
  )
}

function RecentApps({ apps, onOpen }) {
  if (!apps.length) return null

  const recDot = {
    approve_for_review:      'bg-emerald-500',
    request_additional_docs: 'bg-amber-400',
    decline:                 'bg-red-500',
  }

  return (
    <div className="border-t border-slate-800 px-3 py-3">
      <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide px-1 mb-1.5">Recent</p>
      <div className="space-y-0.5">
        {apps.slice(0, 5).map(app => (
          <button key={app.application_id} onClick={() => onOpen(app)}
            className="w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-left hover:bg-slate-800 transition group">
            <span className={`w-2 h-2 rounded-full shrink-0 ${recDot[app.recommended_action] || 'bg-slate-600'}`} />
            <span className="text-xs text-slate-300 group-hover:text-white truncate transition">{app.borrower_name}</span>
          </button>
        ))}
      </div>
    </div>
  )
}

function Sidebar({ view, onDashboard, onCreate, onSettings, onOpen, profile, recentApps }) {
  const initials = profile?.name
    ? profile.name.split(' ').map(w => w[0]).join('').slice(0, 2).toUpperCase()
    : 'ML'

  return (
    <aside className="w-56 shrink-0 bg-slate-900 min-h-screen flex flex-col">
      {/* Logo */}
      <div className="px-5 pt-7 pb-5 border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 bg-indigo-500 rounded-lg flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <span className="text-white font-semibold text-sm tracking-tight">Lendable</span>
        </div>
      </div>

      {/* New Application — primary action, top of nav */}
      <div className="px-3 pt-4 pb-2">
        <button
          onClick={onCreate}
          className="w-full bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium py-2 rounded-lg transition flex items-center justify-center gap-1.5"
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M12 4v16m8-8H4" />
          </svg>
          New Application
        </button>
      </div>

      {/* Nav */}
      <nav className="px-3 pb-4 space-y-1">
        <button
          onClick={onDashboard}
          className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition ${view === 'dashboard' || view === 'detail' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M3 7h18M3 12h18M3 17h18" />
          </svg>
          Applications
        </button>
        <button
          onClick={onSettings}
          className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition ${view === 'settings' ? 'bg-slate-800 text-white' : 'text-slate-400 hover:text-white hover:bg-slate-800'}`}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          Settings
        </button>
      </nav>

      {/* Pipeline stats + needs attention */}
      <SidebarStats onOpen={onOpen} />

      {/* Recent applications */}
      <RecentApps apps={recentApps} onOpen={onOpen} />

      <div className="flex-1" />
      <GuidelinesPanel />

      {/* Profile chip */}
      <div className="mx-3 mb-4 flex items-center gap-2.5 px-3 py-2.5 rounded-xl bg-slate-800">
        <UserButton appearance={{ elements: { avatarBox: 'w-8 h-8' } }} />
        <button onClick={onSettings} className="min-w-0 text-left">
          <p className="text-xs font-semibold text-white truncate">{profile?.name || 'Your Name'}</p>
          <p className="text-xs text-slate-400 truncate">{profile?.nmls_id ? `NMLS# ${profile.nmls_id}` : 'Set up profile →'}</p>
        </button>
      </div>
    </aside>
  )
}

// ── Status chips ──────────────────────────────────────────────────────────────

function StatusChip({ status }) {
  const map = {
    open:      'bg-slate-100 text-slate-500',
    analyzing: 'bg-purple-100 text-purple-600 animate-pulse',
    complete:  'bg-emerald-100 text-emerald-700',
    failed:    'bg-red-100 text-red-600',
    uploaded:  'bg-blue-100 text-blue-600',
    uploading: 'bg-slate-100 text-slate-400',
  }
  return (
    <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${map[status] || 'bg-gray-100 text-gray-500'}`}>
      {status}
    </span>
  )
}

function RecommendationChip({ action }) {
  const map = {
    approve_for_review:     { bg: 'bg-emerald-100 text-emerald-800', label: 'Approve for Review' },
    request_additional_docs:{ bg: 'bg-amber-100 text-amber-800',    label: 'Request Docs' },
    decline:                { bg: 'bg-red-100 text-red-700',         label: 'Decline' },
  }
  const c = map[action] || { bg: 'bg-gray-100 text-gray-700', label: action }
  return <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${c.bg}`}>{c.label}</span>
}

// ── Document card ─────────────────────────────────────────────────────────────

function DocCard({ doc, onDelete, applicationId }) {
  const [open, setOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [previewing, setPreviewing] = useState(false)
  const a = doc.analysis

  async function handleDelete(e) {
    e.stopPropagation()
    if (!confirm(`Remove "${doc.filename}"?`)) return
    setDeleting(true)
    try { await onDelete(doc.document_id) } finally { setDeleting(false) }
  }

  async function handlePreview(e) {
    e.stopPropagation()
    if (!applicationId || !doc.document_id) return
    setPreviewing(true)
    try {
      const { url } = await apiFetch(`/applications/${applicationId}/documents/${doc.document_id}/preview`)
      window.open(url, '_blank', 'noopener,noreferrer')
    } catch { /* silently ignore */ } finally { setPreviewing(false) }
  }

  const docTypeLabel = {
    w2: 'W-2', pay_stub: 'Pay Stub', bank_statement: 'Bank Statement',
    tax_return: 'Tax Return', form_1003: 'Form 1003 (URLA)',
    credit_report: 'Credit Report', other: 'Document',
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
      <button
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-50 transition text-left"
        onClick={() => a && setOpen(o => !o)}
      >
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-indigo-50 rounded-lg flex items-center justify-center shrink-0">
            <svg className="w-4 h-4 text-indigo-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-gray-900 truncate max-w-xs">{doc.filename}</p>
            {a?.document_type && (
              <p className="text-xs text-gray-400 mt-0.5">{docTypeLabel[a.document_type] || a.document_type}</p>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2 shrink-0 ml-3">
          {a?.gross_monthly_income != null && (
            <span className="text-sm font-semibold text-gray-700">{fmt(a.gross_monthly_income)}<span className="text-xs font-normal text-gray-400">/mo</span></span>
          )}
          <StatusChip status={doc.status} />
          {applicationId && doc.document_id && (
            <button
              onClick={handlePreview}
              disabled={previewing}
              className="p-1 text-gray-300 hover:text-indigo-500 hover:bg-indigo-50 rounded-md transition disabled:opacity-40"
              title="Preview document"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
              </svg>
            </button>
          )}
          {onDelete && doc.document_id && (
            <button
              onClick={handleDelete}
              disabled={deleting}
              className="p-1 text-gray-300 hover:text-red-500 hover:bg-red-50 rounded-md transition disabled:opacity-40"
              title="Remove document"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          )}
          {a && (
            <svg className={`w-4 h-4 text-gray-400 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
            </svg>
          )}
        </div>
      </button>

      {open && a && (
        <div className="border-t border-gray-100 px-4 py-4 bg-gray-50 space-y-4">
          {a.document_type === 'credit_report' ? (
            <>
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'FICO Score', value: a.fico_score ?? '—' },
                  { label: 'Tier', value: a.fico_tier ? a.fico_tier.replace(/_/g, ' ') : '—' },
                  { label: 'Utilization', value: a.credit_utilization_pct != null ? `${a.credit_utilization_pct}%` : '—' },
                ].map(({ label, value }) => (
                  <div key={label} className="bg-white rounded-lg border border-gray-200 px-3 py-2.5">
                    <p className="text-xs text-gray-400 mb-0.5">{label}</p>
                    <p className="text-sm font-semibold text-gray-900 capitalize">{value}</p>
                  </div>
                ))}
              </div>
              {a.payment_history_clean != null && (
                <div className={`flex items-center gap-2 text-xs font-medium px-3 py-2 rounded-lg ${a.payment_history_clean ? 'bg-emerald-50 text-emerald-700 border border-emerald-100' : 'bg-red-50 text-red-700 border border-red-100'}`}>
                  <span>{a.payment_history_clean ? '✓' : '✕'}</span>
                  <span>{a.payment_history_clean ? 'Clean payment history — no lates, collections, or derogatory marks' : 'Derogatory marks present — review payment history'}</span>
                </div>
              )}
            </>
          ) : a.document_type === 'form_1003' ? (
            <>
              <div className="grid grid-cols-2 gap-3">
                {[
                  { label: 'Loan Amount', value: fmt(a.loan_amount) },
                  { label: 'Property Value', value: fmt(a.property_value) },
                  { label: 'Monthly Debts', value: fmt(a.monthly_debts) },
                  { label: 'Total Assets', value: fmt(a.total_assets) },
                ].map(({ label, value }) => (
                  <div key={label} className="bg-white rounded-lg border border-gray-200 px-3 py-2.5">
                    <p className="text-xs text-gray-400 mb-0.5">{label}</p>
                    <p className="text-sm font-semibold text-gray-900">{value}</p>
                  </div>
                ))}
              </div>
              {a.loan_purpose && (
                <div>
                  <p className="text-xs text-gray-400 mb-1">Loan Purpose</p>
                  <p className="text-sm font-medium text-gray-800 capitalize">{a.loan_purpose.replace(/_/g, ' ')}</p>
                </div>
              )}
            </>
          ) : (
            <>
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: 'Annual Income', value: fmt(a.extracted_income) },
                  { label: 'Monthly Income', value: fmt(a.gross_monthly_income) },
                  { label: 'Tax Year', value: a.tax_year || '—' },
                ].map(({ label, value }) => (
                  <div key={label} className="bg-white rounded-lg border border-gray-200 px-3 py-2.5">
                    <p className="text-xs text-gray-400 mb-0.5">{label}</p>
                    <p className="text-sm font-semibold text-gray-900">{value}</p>
                  </div>
                ))}
              </div>
              {a.employer_name && (
                <div>
                  <p className="text-xs text-gray-400 mb-1">Employer</p>
                  <p className="text-sm font-medium text-gray-800">{a.employer_name}</p>
                </div>
              )}
            </>
          )}
          {a.flags?.length > 0 && (
            <div>
              <p className="text-xs text-gray-400 mb-2">Flags</p>
              <div className="space-y-1.5">
                {a.flags.map((f, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs text-amber-800 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2">
                    <span className="mt-0.5 shrink-0">⚠</span><span>{f}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
          {a.summary && <p className="text-xs text-gray-500 italic leading-relaxed">{a.summary}</p>}
        </div>
      )}
    </div>
  )
}

// ── Loan product eligibility ──────────────────────────────────────────────────

const LOAN_PRODUCTS = [
  {
    name: 'Conventional',
    accent: 'border-t-indigo-500',
    reqs: (f, d, l) => [
      { label: 'FICO ≥ 620', pass: f != null ? f >= 620 : null },
      { label: 'DTI ≤ 45%',  pass: d != null ? d <= 45  : null },
      { label: 'LTV ≤ 97%',  pass: l != null ? l <= 97  : null },
    ],
    notes: ['PMI if LTV > 80%', 'Conforming limit $766,550'],
  },
  {
    name: 'FHA',
    accent: 'border-t-blue-500',
    reqs: (f, d, l) => [
      { label: 'FICO ≥ 580',   pass: f != null ? f >= 580  : null },
      { label: 'DTI ≤ 57%',    pass: d != null ? d <= 57   : null },
      { label: 'LTV ≤ 96.5%',  pass: l != null ? l <= 96.5 : null },
    ],
    notes: ['3.5% min down payment', 'MIP for life of loan'],
  },
  {
    name: 'VA',
    accent: 'border-t-emerald-500',
    reqs: (f, d) => [
      { label: 'FICO ≥ 580',    pass: f != null ? f >= 580 : null },
      { label: 'DTI ≤ 41%',     pass: d != null ? d <= 41  : null },
      { label: 'No LTV limit',   pass: true },
    ],
    notes: ['Veterans & active duty', 'No down payment required'],
  },
  {
    name: 'Jumbo',
    accent: 'border-t-violet-500',
    reqs: (f, d, l) => [
      { label: 'FICO ≥ 700', pass: f != null ? f >= 700 : null },
      { label: 'DTI ≤ 43%',  pass: d != null ? d <= 43  : null },
      { label: 'LTV ≤ 80%',  pass: l != null ? l <= 80  : null },
    ],
    notes: ['Loan > $766,550', '6–12 mo reserves required'],
  },
  {
    name: 'Non-QM',
    accent: 'border-t-slate-400',
    reqs: (f, d, l) => [
      { label: 'FICO ≥ 500', pass: f != null ? f >= 500 : null },
      { label: 'DTI ≤ 55%',  pass: d != null ? d <= 55  : null },
      { label: 'LTV ≤ 90%',  pass: l != null ? l <= 90  : null },
    ],
    notes: ['Portfolio / non-agency', 'Higher rates apply'],
  },
]

function eligibility(reqs) {
  if (reqs.some(r => r.pass === false)) return 'no'
  if (reqs.every(r => r.pass === true))  return 'yes'
  return 'unknown'
}

function LoanEligibilityPanel({ data }) {
  const fico = data.fico_score
  const dti  = data.dti_ratio
  const ltv  = data.ltv_ratio

  const eligStyle = {
    yes:     'bg-emerald-100 text-emerald-700',
    no:      'bg-red-100 text-red-600',
    unknown: 'bg-gray-100 text-gray-400',
  }
  const eligLabel = { yes: 'Eligible', no: 'Ineligible', unknown: 'No data' }

  return (
    <div className="rounded-2xl overflow-hidden border border-gray-200 shadow-sm bg-white">
      <div className="px-5 py-3.5 border-b border-gray-100">
        <p className="text-sm font-semibold text-gray-900">Loan Product Eligibility</p>
        <p className="text-xs text-gray-400 mt-0.5">
          FICO {fico ?? '—'} · DTI {dti != null ? `${dti.toFixed(1)}%` : '—'} · LTV {ltv != null ? `${ltv.toFixed(1)}%` : '—'}
        </p>
      </div>
      <div className="p-4 grid grid-cols-5 gap-2.5">
        {LOAN_PRODUCTS.map(p => {
          const reqs = p.reqs(fico, dti, ltv)
          const e    = eligibility(reqs)
          return (
            <div key={p.name} className={`rounded-xl border-t-4 ${p.accent} border border-gray-100 bg-gray-50 p-3 flex flex-col gap-2.5`}>
              {/* Name + badge */}
              <div>
                <p className="text-sm font-bold text-gray-900 mb-1.5">{p.name}</p>
                <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${eligStyle[e]}`}>
                  {eligLabel[e]}
                </span>
              </div>

              {/* Requirements */}
              <div className="space-y-1">
                {reqs.map(r => (
                  <div key={r.label} className="flex items-center gap-1.5">
                    <span className={`shrink-0 text-xs font-bold ${r.pass === true ? 'text-emerald-500' : r.pass === false ? 'text-red-400' : 'text-gray-300'}`}>
                      {r.pass === true ? '✓' : r.pass === false ? '✕' : '·'}
                    </span>
                    <span className={`text-xs leading-tight ${r.pass === false ? 'text-red-500' : r.pass === true ? 'text-gray-700' : 'text-gray-400'}`}>
                      {r.label}
                    </span>
                  </div>
                ))}
              </div>

              {/* Notes */}
              <div className="pt-2 border-t border-gray-200 space-y-0.5">
                {p.notes.map(n => (
                  <p key={n} className="text-xs text-gray-400 leading-tight">{n}</p>
                ))}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ── Remediation plan ──────────────────────────────────────────────────────────

function RemediationPlan({ plan, action }) {
  if (!plan) return null

  const isApprove = action === 'approve_for_review'

  const priorityStyle = {
    critical: { border: 'border-l-red-500',   badge: 'bg-red-100 text-red-700',   dot: 'bg-red-500' },
    high:     { border: 'border-l-amber-400', badge: 'bg-amber-100 text-amber-700', dot: 'bg-amber-400' },
    medium:   { border: 'border-l-blue-400',  badge: 'bg-blue-100 text-blue-700',  dot: 'bg-blue-400' },
  }

  if (isApprove && plan.conditions_to_close?.length > 0) {
    return (
      <div className="rounded-xl border border-emerald-200 bg-emerald-50 overflow-hidden">
        <div className="px-4 py-3 border-b border-emerald-100 flex items-center gap-2">
          <svg className="w-4 h-4 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <p className="text-xs font-bold text-emerald-700 uppercase tracking-wide">Conditions to Close</p>
        </div>
        <ul className="px-4 py-3 space-y-2">
          {plan.conditions_to_close.map((c, i) => (
            <li key={i} className="flex items-start gap-2.5 text-xs text-emerald-800">
              <span className="w-4 h-4 rounded-full border-2 border-emerald-400 shrink-0 mt-0.5 flex items-center justify-center text-emerald-600 font-bold text-xs">{i + 1}</span>
              <span className="leading-relaxed">{c}</span>
            </li>
          ))}
        </ul>
      </div>
    )
  }

  if (!plan.blockers?.length) return null

  const headerStyle = action === 'decline'
    ? { bg: 'bg-red-50', border: 'border-red-200', text: 'text-red-800', sub: 'text-red-500', icon: 'text-red-400' }
    : { bg: 'bg-amber-50', border: 'border-amber-200', text: 'text-amber-800', sub: 'text-amber-500', icon: 'text-amber-400' }

  return (
    <div className={`rounded-xl border overflow-hidden ${headerStyle.border}`}>
      {/* Header */}
      <div className={`px-4 py-3 ${headerStyle.bg} border-b ${headerStyle.border} flex items-center justify-between`}>
        <div className="flex items-center gap-2">
          <svg className={`w-4 h-4 ${headerStyle.icon}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
          </svg>
          <p className={`text-xs font-bold uppercase tracking-wide ${headerStyle.text}`}>Path to Qualification</p>
        </div>
        {plan.earliest_reapply && (
          <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${headerStyle.bg} ${headerStyle.text} border ${headerStyle.border}`}>
            Return: {plan.earliest_reapply}
          </span>
        )}
      </div>

      {/* Blockers */}
      <div className="divide-y divide-gray-100 bg-white">
        {plan.blockers.map((b, i) => {
          const s = priorityStyle[b.priority] || priorityStyle.medium
          return (
            <div key={i} className={`flex gap-0 border-l-4 ${s.border}`}>
              <div className="flex-1 px-4 py-3">
                <div className="flex items-center gap-2 mb-1">
                  <span className={`text-xs font-bold px-2 py-0.5 rounded uppercase tracking-wide ${s.badge}`}>
                    {b.priority}
                  </span>
                  <p className="text-xs font-semibold text-gray-800">{b.issue}</p>
                </div>
                <p className="text-xs text-gray-500 leading-relaxed">{b.action}</p>
              </div>
              <div className="shrink-0 flex items-center px-3">
                <span className="text-xs font-medium text-gray-400 bg-gray-100 px-2.5 py-1 rounded-full whitespace-nowrap">{b.timeline}</span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Alternative products */}
      {plan.alternative_products?.length > 0 && (
        <div className={`px-4 py-3 ${headerStyle.bg} border-t ${headerStyle.border}`}>
          <p className={`text-xs font-semibold mb-2 ${headerStyle.sub} uppercase tracking-wide`}>May Qualify For</p>
          <div className="flex flex-wrap gap-2">
            {plan.alternative_products.map((p, i) => (
              <span key={i} className={`text-xs px-2.5 py-1 rounded-lg border font-medium ${headerStyle.text} ${headerStyle.border} bg-white`}>{p}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// ── Combined analysis panel ───────────────────────────────────────────────────

function AnalysisPanel({ data }) {
  const recMap = {
    approve_for_review:      { bar: 'bg-emerald-500', label: 'Approve for Review',    labelColor: 'text-emerald-700 bg-emerald-100' },
    request_additional_docs: { bar: 'bg-amber-400',   label: 'Request Additional Docs', labelColor: 'text-amber-700 bg-amber-100' },
    decline:                 { bar: 'bg-red-500',     label: 'Decline',               labelColor: 'text-red-700 bg-red-100' },
  }
  const rec = recMap[data.recommended_action] || { bar: 'bg-gray-400', label: data.recommended_action, labelColor: 'text-gray-700 bg-gray-100' }

  const consistencyColor = {
    consistent: 'text-emerald-600',
    inconsistent: 'text-red-500',
    insufficient_data: 'text-amber-500',
  }[data.income_consistency] || 'text-gray-700'

  return (
    <div className="rounded-2xl overflow-hidden border border-gray-200 shadow-sm bg-white">
      {/* Coloured top bar */}
      <div className={`h-1.5 w-full ${rec.bar}`} />

      <div className="p-5 space-y-5">

        {/* Key metrics */}
        <div className={`grid gap-3 ${data.fico_score != null ? 'grid-cols-4' : 'grid-cols-3'}`}>
          <div className="bg-slate-50 rounded-xl p-4">
            <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Monthly Income</p>
            <p className="text-2xl font-bold text-gray-900 leading-none">{fmt(data.verified_monthly_income)}</p>
            <p className="text-xs text-gray-400 mt-1">verified gross</p>
          </div>
          <div className="bg-slate-50 rounded-xl p-4">
            <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Consistency</p>
            <p className={`text-sm font-bold mt-1 capitalize leading-snug ${consistencyColor}`}>
              {(data.income_consistency || '—').replace(/_/g, ' ')}
            </p>
          </div>
          <div className="bg-slate-50 rounded-xl p-4">
            <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Employment</p>
            <p className="text-sm font-bold text-gray-900 mt-1">
              {data.total_months_employment != null ? `${data.total_months_employment} mo` : '—'}
            </p>
          </div>
          {data.fico_score != null && (() => {
            const score = data.fico_score
            const color = score >= 740 ? 'text-emerald-600' : score >= 670 ? 'text-amber-500' : 'text-red-500'
            const tier = data.fico_tier ? data.fico_tier.replace(/_/g, ' ') : ''
            return (
              <div className="bg-slate-50 rounded-xl p-4">
                <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">FICO Score</p>
                <p className={`text-2xl font-bold leading-none ${color}`}>{score}</p>
                <p className={`text-xs mt-1 font-medium capitalize ${color}`}>{tier}</p>
              </div>
            )
          })()}
        </div>

        {/* DTI / LTV — only shown when 1003 is present */}
        {(data.dti_ratio != null || data.ltv_ratio != null) && (
          <div className="grid grid-cols-2 gap-3">
            {data.dti_ratio != null && (() => {
              const dti = data.dti_ratio
              const color = dti <= 36 ? 'text-emerald-600' : dti <= 43 ? 'text-amber-500' : 'text-red-500'
              const bg = dti <= 36 ? 'bg-emerald-50 border-emerald-100' : dti <= 43 ? 'bg-amber-50 border-amber-100' : 'bg-red-50 border-red-100'
              const label = dti <= 36 ? 'Excellent' : dti <= 43 ? 'Acceptable' : 'High Risk'
              return (
                <div className={`rounded-xl border p-4 ${bg}`}>
                  <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">DTI Ratio</p>
                  <p className={`text-2xl font-bold leading-none ${color}`}>{dti.toFixed(1)}%</p>
                  <p className={`text-xs mt-1 font-medium ${color}`}>{label}</p>
                </div>
              )
            })()}
            {data.ltv_ratio != null && (() => {
              const ltv = data.ltv_ratio
              const color = ltv <= 80 ? 'text-emerald-600' : ltv <= 97 ? 'text-amber-500' : 'text-red-500'
              const bg = ltv <= 80 ? 'bg-emerald-50 border-emerald-100' : ltv <= 97 ? 'bg-amber-50 border-amber-100' : 'bg-red-50 border-red-100'
              const label = ltv <= 80 ? 'No PMI' : ltv <= 97 ? 'PMI Required' : 'Ineligible'
              return (
                <div className={`rounded-xl border p-4 ${bg}`}>
                  <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">LTV Ratio</p>
                  <p className={`text-2xl font-bold leading-none ${color}`}>{ltv.toFixed(1)}%</p>
                  <p className={`text-xs mt-1 font-medium ${color}`}>{label}</p>
                </div>
              )
            })()}
          </div>
        )}

        {/* Income sources */}
        {data.income_sources?.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">Income Sources</p>
            <div className="flex flex-wrap gap-2">
              {data.income_sources.map((s, i) => (
                <span key={i} className="bg-indigo-50 border border-indigo-100 text-indigo-700 text-xs font-medium px-3 py-1.5 rounded-lg">{s}</span>
              ))}
            </div>
          </div>
        )}

        {/* Flags */}
        {data.flags?.length > 0 && (
          <div>
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">
              Flags <span className="ml-1 bg-amber-100 text-amber-600 px-1.5 py-0.5 rounded-full text-xs">{data.flags.length}</span>
            </p>
            <div className="space-y-1.5 max-h-52 overflow-y-auto pr-1">
              {data.flags.map((f, i) => (
                <div key={i} className="flex items-start gap-2.5 text-xs text-gray-700 bg-amber-50 border border-amber-100 rounded-lg px-3 py-2.5 leading-relaxed">
                  <span className="text-amber-400 shrink-0 mt-0.5 text-sm">▲</span>
                  <span>{f}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Conclusion */}
        {data.qualification_notes && (
          <div className="bg-slate-50 rounded-xl p-4">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wide mb-2">Conclusion</p>
            <p className="text-sm text-gray-600 leading-relaxed">{data.qualification_notes}</p>
          </div>
        )}

        {/* Recommendation banner */}
        <div className={`rounded-xl px-4 py-3 flex items-center justify-between ${rec.labelColor}`}>
          <span className="text-xs font-semibold uppercase tracking-wide">Recommendation</span>
          <span className="text-sm font-bold">{rec.label}</span>
        </div>

        {/* Remediation / path forward */}
        <RemediationPlan plan={data.remediation_plan} action={data.recommended_action} />

      </div>
    </div>
  )
}

// ── Borrower profile ──────────────────────────────────────────────────────────

const LOAN_PURPOSES = [
  { value: '',                  label: 'Select purpose…' },
  { value: 'purchase',          label: 'Purchase' },
  { value: 'refinance',         label: 'Refinance' },
  { value: 'cash_out_refinance',label: 'Cash-Out Refinance' },
]

function BorrowerProfile({ applicationId, initialEmail, initialPurpose, hasAnalysis }) {
  const [email,   setEmail]   = useState(initialEmail   || '')
  const [purpose, setPurpose] = useState(initialPurpose || '')
  const [saved,   setSaved]   = useState(false)
  const saveTimer = useState(null)

  const [emailStatus, setEmailStatus] = useState(null) // null | 'sending' | 'sent' | 'error'
  const [contactErr,  setContactErr]  = useState(null)

  function saveProfile(patch) {
    setSaved(false)
    clearTimeout(saveTimer[0])
    saveTimer[0] = setTimeout(async () => {
      await apiFetch(`/applications/${applicationId}/profile`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patch),
      }).catch(() => {})
      setSaved(true)
    }, 700)
  }

  async function sendEmail() {
    setEmailStatus('sending'); setContactErr(null)
    try {
      await apiFetch(`/applications/${applicationId}/notify/email`, { method: 'POST' })
      setEmailStatus('sent')
      setTimeout(() => setEmailStatus(null), 3000)
    } catch (e) {
      setEmailStatus('error'); setContactErr(e.message)
    }
  }

  const inputCls = 'w-full border border-gray-200 rounded-lg px-3 py-1.5 text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-indigo-400 bg-white'
  const canEmail = email.trim() && hasAnalysis

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Borrower Profile</p>
        {saved && <span className="text-xs text-emerald-500">Saved</span>}
      </div>

      <div className="px-4 py-3 space-y-2.5">
        {/* Email */}
        <div>
          <label className="text-xs text-gray-400 mb-1 block">Email</label>
          <input
            className={inputCls}
            type="email"
            placeholder="borrower@email.com"
            value={email}
            onChange={e => { setEmail(e.target.value); saveProfile({ email: e.target.value }) }}
          />
        </div>

        {/* Loan purpose */}
        <div>
          <label className="text-xs text-gray-400 mb-1 block">Loan Purpose</label>
          <select
            className={inputCls}
            value={purpose}
            onChange={e => { setPurpose(e.target.value); saveProfile({ loan_purpose: e.target.value }) }}
          >
            {LOAN_PURPOSES.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
          </select>
        </div>
      </div>

      {/* Contact buttons */}
      <div className="px-4 pb-4 pt-1 flex gap-2">
        <button
          onClick={sendEmail}
          disabled={!canEmail || emailStatus === 'sending'}
          className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-semibold transition
            ${!canEmail ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
              : emailStatus === 'sent' ? 'bg-emerald-100 text-emerald-700'
              : 'bg-indigo-600 text-white hover:bg-indigo-700'}`}
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
          {emailStatus === 'sending' ? 'Sending…' : emailStatus === 'sent' ? 'Sent!' : 'Email Report'}
        </button>

      </div>

      {contactErr && (
        <div className="mx-4 mb-3 text-xs text-red-600 bg-red-50 border border-red-100 rounded-lg px-3 py-2">
          {contactErr}
        </div>
      )}
    </div>
  )
}

// ── Doc package checklist ─────────────────────────────────────────────────────

const REQUIRED_DOCS = [
  { type: 'form_1003',      label: 'Form 1003 (URLA)',  desc: 'Loan amount, debts & assets' },
  { type: 'credit_report',  label: 'Credit Report',     desc: 'FICO score & tradelines' },
  { type: 'w2',             label: 'W-2',               desc: 'Last 2 years' },
  { type: 'pay_stub',       label: 'Pay Stubs',         desc: 'Last 30 days' },
  { type: 'tax_return',     label: 'Tax Returns',       desc: 'Last 2 years' },
  { type: 'bank_statement', label: 'Bank Statements',   desc: 'Last 2–3 months' },
]

function DocPackageChecklist({ documents }) {
  const covered = new Set(documents.map(d => d.analysis?.document_type).filter(Boolean))
  const count = REQUIRED_DOCS.filter(r => covered.has(r.type)).length

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
        <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Required Documents</p>
        <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${count === REQUIRED_DOCS.length ? 'bg-emerald-100 text-emerald-700' : 'bg-gray-100 text-gray-500'}`}>
          {count}/{REQUIRED_DOCS.length}
        </span>
      </div>
      <ul className="divide-y divide-gray-50">
        {REQUIRED_DOCS.map(({ type, label, desc }) => {
          const done = covered.has(type)
          return (
            <li key={type} className="flex items-center gap-3 px-4 py-2.5">
              {done ? (
                <div className="w-5 h-5 rounded-full bg-emerald-100 flex items-center justify-center shrink-0">
                  <svg className="w-3 h-3 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                </div>
              ) : (
                <div className="w-5 h-5 rounded-full border-2 border-gray-200 shrink-0" />
              )}
              <div>
                <p className={`text-xs font-medium ${done ? 'text-gray-800' : 'text-gray-400'}`}>{label}</p>
                <p className="text-xs text-gray-300">{desc}</p>
              </div>
            </li>
          )
        })}
      </ul>
    </div>
  )
}

// ── Analytics banner ─────────────────────────────────────────────────────────

function AnalyticsBanner() {
  const [stats, setStats] = useState(null)

  useEffect(() => {
    apiFetch('/applications/analytics').then(setStats).catch(() => {})
  }, [])

  if (!stats || stats.total === 0) return null

  const pullColor = stats.pull_through_rate == null ? 'text-gray-400'
    : stats.pull_through_rate >= 60 ? 'text-emerald-600'
    : stats.pull_through_rate >= 30 ? 'text-amber-500'
    : 'text-red-500'

  const topStats = [
    {
      label: 'Active Pipeline',
      value: stats.active,
      sub: `${stats.total} total applications`,
      valueClass: 'text-gray-900',
      accent: 'border-t-slate-400',
    },
    {
      label: 'Ready to Close',
      value: stats.ready_to_close,
      sub: stats.ready_to_close === 1 ? '1 application approved' : `${stats.ready_to_close} applications approved`,
      valueClass: 'text-emerald-600',
      accent: 'border-t-emerald-500',
    },
    {
      label: 'Needs Attention',
      value: stats.needs_attention,
      sub: 'docs uploaded, not yet analyzed',
      valueClass: stats.needs_attention > 0 ? 'text-amber-500' : 'text-gray-400',
      accent: stats.needs_attention > 0 ? 'border-t-amber-400' : 'border-t-gray-200',
    },
    {
      label: 'Pull-Through Rate',
      value: stats.pull_through_rate != null ? `${stats.pull_through_rate}%` : '—',
      sub: 'approved of all analyzed',
      valueClass: pullColor,
      accent: 'border-t-indigo-500',
    },
  ]

  const outcomes = [
    { label: 'Approved',     count: stats.approved,     dot: 'bg-emerald-500' },
    { label: 'Request Docs', count: stats.request_docs, dot: 'bg-amber-400' },
    { label: 'Declined',     count: stats.declined,     dot: 'bg-red-500' },
  ]

  const hasOutcomes = stats.approved + stats.request_docs + stats.declined > 0

  return (
    <div className="mb-6 bg-white border border-gray-200 rounded-2xl overflow-hidden shadow-sm">
      <div className="grid grid-cols-4 divide-x divide-gray-100">
        {topStats.map(({ label, value, sub, valueClass, accent }) => (
          <div key={label} className={`border-t-4 ${accent} px-5 py-4`}>
            <p className="text-xs font-medium text-gray-400 uppercase tracking-wide mb-2">{label}</p>
            <p className={`text-3xl font-bold leading-none ${valueClass}`}>{value}</p>
            <p className="text-xs text-gray-400 mt-2">{sub}</p>
          </div>
        ))}
      </div>

      {hasOutcomes && (
        <div className="px-5 py-2.5 border-t border-gray-100 bg-gray-50 flex items-center gap-6">
          <span className="text-xs font-semibold text-gray-400 uppercase tracking-wide">Outcomes</span>
          {outcomes.map(({ label, count, dot }) => (
            <div key={label} className="flex items-center gap-1.5">
              <span className={`w-2 h-2 rounded-full ${dot}`} />
              <span className="text-xs text-gray-600 font-medium">{count} {label}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Dashboard ─────────────────────────────────────────────────────────────────

const STATUS_FILTERS = ['all', 'open', 'analyzing', 'complete', 'failed']

function Dashboard({ onOpen }) {
  const [apps, setApps] = useState([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    apiFetch('/applications')
      .then(setApps)
      .catch(() => setApps([]))
      .finally(() => setLoading(false))
  }, [])

  async function deleteApp(e, app) {
    e.stopPropagation()
    if (!confirm(`Delete application for ${app.borrower_name}?`)) return
    await apiFetch(`/applications/${app.application_id}`, { method: 'DELETE' })
    setApps(prev => prev.filter(a => a.application_id !== app.application_id))
  }

  async function exportCsv() {
    setExporting(true)
    try {
      const token = await _getToken()
      const res = await fetch('/applications/export/csv', {
        headers: token ? { Authorization: `Bearer ${token}` } : { 'X-API-Key': 'dev-key-change-me' },
      })
      if (!res.ok) throw new Error('Export failed')
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'lendable_pipeline.csv'
      a.click()
      URL.revokeObjectURL(url)
    } catch { /* ignore */ } finally { setExporting(false) }
  }

  const filtered = apps.filter(a => {
    const matchSearch = a.borrower_name.toLowerCase().includes(search.toLowerCase())
    const matchStatus = statusFilter === 'all' || a.status === statusFilter
    return matchSearch && matchStatus
  })

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Applications</h1>
        <p className="text-sm text-gray-400 mt-1">Review and manage borrower loan files</p>
      </div>

      <AnalyticsBanner />

      {/* Search + filter + export */}
      <div className="flex items-center gap-3 mb-5">
        <div className="relative flex-1 max-w-xs">
          <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-4.35-4.35M17 11A6 6 0 115 11a6 6 0 0112 0z" />
          </svg>
          <input
            className="w-full border border-gray-200 rounded-xl pl-9 pr-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 bg-white"
            placeholder="Search borrower…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
        <div className="flex gap-1">
          {STATUS_FILTERS.map(s => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize transition ${statusFilter === s ? 'bg-indigo-600 text-white' : 'bg-white border border-gray-200 text-gray-500 hover:border-indigo-300 hover:text-indigo-600'}`}
            >
              {s}
            </button>
          ))}
        </div>
        {apps.length > 0 && (
          <button
            onClick={exportCsv}
            disabled={exporting}
            className="ml-auto flex items-center gap-1.5 text-xs text-gray-500 hover:text-indigo-600 border border-gray-200 hover:border-indigo-300 bg-white px-3 py-1.5 rounded-lg transition disabled:opacity-50"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            {exporting ? 'Exporting…' : 'Export CSV'}
          </button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center gap-2 text-gray-400 text-sm"><span className="animate-spin">⟳</span> Loading…</div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-24 border-2 border-dashed border-gray-200 rounded-2xl">
          <p className="text-gray-400 font-medium">{apps.length === 0 ? 'No applications yet' : 'No results'}</p>
          <p className="text-gray-300 text-sm mt-1">{apps.length === 0 ? 'Create your first application to get started' : 'Try a different search or filter'}</p>
        </div>
      ) : (
        <div className="space-y-2">
          <div className="grid grid-cols-12 text-xs font-medium text-gray-400 uppercase tracking-wide px-4 pb-2 border-b border-gray-100">
            <span className="col-span-3">Borrower</span>
            <span className="col-span-3">Application ID</span>
            <span className="col-span-1 text-center">Docs</span>
            <span className="col-span-2 text-center">Status</span>
            <span className="col-span-2 text-center">Outcome</span>
            <span className="col-span-1"></span>
          </div>
          {filtered.map(app => (
            <button
              key={app.application_id}
              onClick={() => onOpen(app)}
              className="w-full grid grid-cols-12 items-center bg-white border border-gray-200 rounded-xl px-4 py-3.5 text-left hover:border-indigo-300 hover:shadow-sm transition group"
            >
              <div className="col-span-3">
                <p className="font-semibold text-gray-900 text-sm">{app.borrower_name}</p>
              </div>
              <div className="col-span-3">
                <p className="text-xs font-mono text-gray-400">{app.application_id.slice(0, 18)}…</p>
              </div>
              <div className="col-span-1 text-center">
                <span className="text-sm text-gray-500">{app.document_ids?.length || 0}</span>
              </div>
              <div className="col-span-2 flex justify-center">
                <StatusChip status={app.status} />
              </div>
              <div className="col-span-2 flex justify-center">
                {app.recommended_action
                  ? <RecommendationChip action={app.recommended_action} />
                  : <span className="text-xs text-gray-300">—</span>
                }
              </div>
              <div className="col-span-1 flex justify-end">
                <button
                  onClick={e => deleteApp(e, app)}
                  className="p-1.5 text-gray-300 hover:text-red-500 hover:bg-red-50 rounded-lg transition opacity-0 group-hover:opacity-100"
                >
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                </button>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

// ── New Application ───────────────────────────────────────────────────────────

function NewApplication({ onCreated, onBack }) {
  const [borrowerName, setBorrowerName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function create() {
    if (!borrowerName.trim()) return
    setLoading(true)
    setError(null)
    try {
      const app = await apiFetch('/applications', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ borrower_name: borrowerName }),
      })
      onCreated(app)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-lg">
      <button onClick={onBack} className="flex items-center gap-1 text-sm text-gray-400 hover:text-gray-600 mb-6 transition">
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" /></svg>
        Back
      </button>
      <h1 className="text-2xl font-bold text-gray-900 mb-1">New Application</h1>
      <p className="text-sm text-gray-400 mb-8">Start a new borrower loan file</p>
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <label className="block text-sm font-medium text-gray-700 mb-2">Borrower full name</label>
        <input
          className="w-full border border-gray-300 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 mb-4"
          placeholder="e.g. John Martinez"
          value={borrowerName}
          onChange={e => setBorrowerName(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && create()}
          autoFocus
        />
        <button
          onClick={create}
          disabled={loading || !borrowerName.trim()}
          className="w-full bg-indigo-600 text-white py-2.5 rounded-xl text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition"
        >
          {loading ? 'Creating…' : 'Create Application'}
        </button>
        {error && <p className="text-red-500 text-sm mt-3">{error}</p>}
      </div>
    </div>
  )
}

// ── Analysis history ──────────────────────────────────────────────────────────

function AnalysisHistory({ applicationId, refreshKey }) {
  const [runs, setRuns] = useState([])
  const [expanded, setExpanded] = useState(null)

  useEffect(() => {
    apiFetch(`/applications/${applicationId}/history`)
      .then(setRuns)
      .catch(() => {})
  }, [applicationId, refreshKey])

  if (!runs.length) return null

  const recStyle = {
    approve_for_review:      { dot: 'bg-emerald-500', chip: 'bg-emerald-100 text-emerald-700', label: 'Approved' },
    request_additional_docs: { dot: 'bg-amber-400',   chip: 'bg-amber-100 text-amber-700',    label: 'Request Docs' },
    decline:                 { dot: 'bg-red-500',     chip: 'bg-red-100 text-red-600',         label: 'Declined' },
  }

  return (
    <div className="rounded-2xl overflow-hidden border border-gray-200 shadow-sm bg-white">
      <div className="px-5 py-3.5 border-b border-gray-100">
        <p className="text-sm font-semibold text-gray-900">Analysis History</p>
        <p className="text-xs text-gray-400 mt-0.5">{runs.length} run{runs.length !== 1 ? 's' : ''} total</p>
      </div>

      <div className="divide-y divide-gray-100">
        {runs.map((run, i) => {
          const runNumber = runs.length - i
          const isCurrent = i === 0
          const r = recStyle[run.recommended_action] || { dot: 'bg-gray-300', chip: 'bg-gray-100 text-gray-500', label: '—' }
          const dt = new Date(run.created_at)
          const dateStr = dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
          const timeStr = dt.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
          const isOpen = expanded === run.created_at

          return (
            <div key={run.created_at}>
              <button
                onClick={() => setExpanded(prev => prev === run.created_at ? null : run.created_at)}
                className="w-full flex items-center gap-3 px-5 py-3.5 hover:bg-gray-50 transition text-left"
              >
                <span className={`w-2 h-2 rounded-full shrink-0 ${r.dot}`} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-gray-900">Run {runNumber}</span>
                    {isCurrent && (
                      <span className="text-xs bg-indigo-100 text-indigo-700 px-2 py-0.5 rounded-full font-medium">Current</span>
                    )}
                  </div>
                  <p className="text-xs text-gray-400 mt-0.5">{dateStr} at {timeStr}</p>
                </div>
                <div className="flex items-center gap-2.5 shrink-0">
                  {run.combined_analysis?.fico_score != null && (
                    <span className="text-xs font-medium text-gray-500">FICO {run.combined_analysis.fico_score}</span>
                  )}
                  {run.combined_analysis?.verified_monthly_income != null && (
                    <span className="text-xs text-gray-400">
                      ${Number(run.combined_analysis.verified_monthly_income).toLocaleString()}/mo
                    </span>
                  )}
                  {run.combined_analysis?.dti_ratio != null && (
                    <span className="text-xs text-gray-400">DTI {Number(run.combined_analysis.dti_ratio).toFixed(1)}%</span>
                  )}
                  <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${r.chip}`}>{r.label}</span>
                  <svg className={`w-4 h-4 text-gray-300 transition-transform ${isOpen ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </div>
              </button>

              {isOpen && run.combined_analysis && (
                <div className="border-t border-gray-100 bg-gray-50/60 px-5 py-5">
                  <AnalysisPanel data={run.combined_analysis} />
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ── Application Detail ────────────────────────────────────────────────────────

function ApplicationDetail({ applicationId, onBack }) {
  const [app, setApp] = useState(null)
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState(null)
  const [notes, setNotes] = useState('')
  const [notesSaved, setNotesSaved] = useState(false)
  const [historyRefresh, setHistoryRefresh] = useState(0)
  const notesSaveTimer = useState(null)
  const pollTimer = useRef(null)

  useEffect(() => {
    return () => { if (pollTimer.current) clearTimeout(pollTimer.current) }
  }, [])

  useEffect(() => { loadApp() }, [applicationId])

  function startPolling() {
    if (pollTimer.current) return
    const tick = async () => {
      try {
        const record = await apiFetch(`/applications/${applicationId}`)
        if (record.status === 'complete') {
          pollTimer.current = null
          setAnalyzing(false)
          setHistoryRefresh(x => x + 1)
          setApp(prev => ({ ...prev, status: 'complete', combined_analysis: record.combined_analysis }))
          if (record.document_analyses?.length) setDocuments(record.document_analyses)
          else setDocuments(prev => prev.map(d => ({ ...d, status: 'complete' })))
        } else if (record.status === 'failed') {
          pollTimer.current = null
          setAnalyzing(false)
          setError('Analysis failed. Please try again.')
          setDocuments(prev => prev.map(d => ({ ...d, status: 'failed' })))
        } else {
          pollTimer.current = setTimeout(tick, 3000)
        }
      } catch (e) {
        pollTimer.current = null
        setAnalyzing(false)
        setError(e.message)
      }
    }
    pollTimer.current = setTimeout(tick, 3000)
  }

  async function loadApp() {
    setLoading(true)
    try {
      const record = await apiFetch(`/applications/${applicationId}`)
      setApp(record)
      setNotes(record.notes || '')
      if (record.document_analyses?.length) {
        setDocuments(record.document_analyses)
      } else {
        setDocuments(record.document_ids?.map(id => ({
          document_id: id, filename: 'Document ' + id.slice(0, 8), status: 'uploaded', analysis: null,
        })) || [])
      }
      if (record.status === 'analyzing') {
        setAnalyzing(true)
        startPolling()
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  function handleNotesChange(val) {
    setNotes(val)
    setNotesSaved(false)
    clearTimeout(notesSaveTimer[0])
    notesSaveTimer[0] = setTimeout(async () => {
      await apiFetch(`/applications/${applicationId}/notes`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ notes: val }),
      }).catch(() => {})
      setNotesSaved(true)
    }, 800)
  }

  async function deleteDoc(documentId) {
    await apiFetch(`/applications/${applicationId}/documents/${documentId}`, { method: 'DELETE' })
    setDocuments(prev => prev.filter(d => d.document_id !== documentId))
    setApp(prev => ({ ...prev, document_ids: (prev.document_ids || []).filter(id => id !== documentId) }))
  }

  async function uploadFiles(files) {
    for (const file of files) {
      const placeholder = { filename: file.name, status: 'uploading', document_id: null, analysis: null }
      setDocuments(prev => [...prev, placeholder])
      const form = new FormData()
      form.append('file', file)
      try {
        const res = await apiFetch(`/applications/${applicationId}/upload`, { method: 'POST', body: form })
        setDocuments(prev => {
          const next = [...prev]
          const idx = next.findLastIndex(d => d.filename === file.name && d.status === 'uploading')
          if (idx !== -1) next[idx] = { ...next[idx], status: 'uploaded', document_id: res.document_id }
          return next
        })
        setApp(prev => ({ ...prev, document_ids: [...(prev.document_ids || []), res.document_id] }))
      } catch (e) {
        setDocuments(prev => {
          const next = [...prev]
          const idx = next.findLastIndex(d => d.filename === file.name && d.status === 'uploading')
          if (idx !== -1) next[idx] = { ...next[idx], status: 'failed' }
          return next
        })
        setError(e.message)
      }
    }
  }

  async function deleteApp() {
    if (!confirm(`Delete application for ${app.borrower_name}? This cannot be undone.`)) return
    try {
      await apiFetch(`/applications/${applicationId}`, { method: 'DELETE' })
      onBack()
    } catch (e) {
      setError(e.message)
    }
  }

  async function exportPdf() {
    try {
      const token = await _getToken()
      const res = await fetch(`/applications/${applicationId}/export`, {
        headers: token ? { Authorization: `Bearer ${token}` } : { 'X-API-Key': 'dev-key-change-me' },
      })
      if (!res.ok) throw new Error('Export failed')
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `Lendable_${app.borrower_name.replace(/\s+/g, '_')}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message)
    }
  }

  async function analyze() {
    setAnalyzing(true)
    setError(null)
    setDocuments(prev => prev.map(d => ({ ...d, status: 'analyzing' })))
    try {
      await apiFetch(`/applications/${applicationId}/analyze`, { method: 'POST' })
      startPolling()
    } catch (e) {
      setError(e.message)
      setDocuments(prev => prev.map(d => ({ ...d, status: 'failed' })))
      setAnalyzing(false)
    }
  }

  if (loading) return <div className="flex items-center gap-2 text-gray-400 text-sm pt-8"><span className="animate-spin">⟳</span> Loading…</div>
  if (!app) return <p className="text-red-500 text-sm pt-8">{error}</p>

  const canAnalyze = documents.length > 0 && !analyzing &&
    documents.every(d => d.status === 'uploaded' || d.status === 'complete')

  return (
    <div>
      <button onClick={onBack} className="flex items-center gap-1 text-sm text-gray-400 hover:text-gray-600 mb-6 transition">
        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" /></svg>
        Applications
      </button>

      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{app.borrower_name}</h1>
          <p className="text-xs font-mono text-gray-400 mt-1">{app.application_id}</p>
        </div>
        <div className="flex items-center gap-2">
          <StatusChip status={app.status} />
          {app.combined_analysis && (
            <button
              onClick={exportPdf}
              className="flex items-center gap-1.5 text-xs text-indigo-600 hover:text-indigo-800 border border-indigo-200 hover:border-indigo-400 hover:bg-indigo-50 px-3 py-1.5 rounded-lg transition"
            >
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Export PDF
            </button>
          )}
          <button
            onClick={deleteApp}
            className="flex items-center gap-1.5 text-xs text-gray-400 hover:text-red-500 border border-gray-200 hover:border-red-200 px-3 py-1.5 rounded-lg transition"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
            Delete
          </button>
        </div>
      </div>

      {/* Two-column layout */}
      <div className="flex gap-7 items-start">

        {/* Left — documents (narrower) */}
        <div className="w-80 shrink-0 space-y-2">
          <label className="flex items-center gap-3 border-2 border-dashed border-gray-200 rounded-xl px-4 py-3.5 cursor-pointer hover:border-indigo-400 hover:bg-indigo-50/30 transition group">
            <div className="w-8 h-8 bg-indigo-100 group-hover:bg-indigo-200 rounded-lg flex items-center justify-center shrink-0 transition">
              <svg className="w-4 h-4 text-indigo-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.8} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700">Upload documents</p>
              <p className="text-xs text-gray-400">PDF · JPG · PNG</p>
            </div>
            <input type="file" className="hidden" accept=".pdf,.jpg,.jpeg,.png,.tiff" multiple
              onChange={e => uploadFiles(Array.from(e.target.files))} />
          </label>

          <BorrowerProfile
            applicationId={applicationId}
            initialEmail={app.email}
            initialPurpose={app.loan_purpose}
            hasAnalysis={!!app.combined_analysis}
          />

          <DocPackageChecklist documents={documents} />

          {documents.length === 0
            ? <p className="text-xs text-gray-300 text-center py-8">No documents uploaded</p>
            : documents.map((doc, i) => <DocCard key={i} doc={doc} onDelete={deleteDoc} applicationId={applicationId} />)
          }

          {/* Notes */}
          <div className="bg-white border border-gray-200 rounded-xl overflow-hidden shadow-sm">
            <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Notes</p>
              {notesSaved && <span className="text-xs text-emerald-500">Saved</span>}
            </div>
            <textarea
              className="w-full px-4 py-3 text-sm text-gray-700 placeholder-gray-300 resize-none focus:outline-none focus:ring-0 bg-transparent"
              rows={4}
              placeholder="Add underwriting notes, conditions, or follow-ups…"
              value={notes}
              onChange={e => handleNotesChange(e.target.value)}
            />
          </div>
        </div>

        {/* Right — analysis (takes remaining space) */}
        <div className="flex-1 min-w-0 sticky top-6 space-y-3">
          {canAnalyze && (
            <button onClick={analyze}
              className={`w-full py-3 rounded-xl font-semibold transition text-sm flex items-center justify-center gap-2 ${app.status === 'complete' ? 'bg-slate-700 text-white hover:bg-slate-600' : 'bg-indigo-600 text-white hover:bg-indigo-700'}`}>
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
              {app.status === 'complete' ? 'Re-analyze' : `Run AI Analysis (${documents.length} document${documents.length !== 1 ? 's' : ''})`}
            </button>
          )}

          {analyzing && (
            <div className="flex items-center justify-center gap-3 py-10 text-indigo-500 bg-indigo-50 rounded-2xl border border-indigo-100">
              <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
              </svg>
              <span className="text-sm font-medium">Analyzing with AI — typically 20–40 seconds…</span>
            </div>
          )}

          {app.combined_analysis && <LoanEligibilityPanel data={app.combined_analysis} />}

          {app.combined_analysis
            ? <AnalysisPanel data={app.combined_analysis} />
            : !analyzing && (
              <div className="h-64 flex flex-col items-center justify-center border-2 border-dashed border-gray-200 rounded-2xl text-gray-300">
                <svg className="w-10 h-10 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.2} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="text-sm font-medium">Analysis will appear here</p>
                <p className="text-xs mt-1">Upload documents and run AI analysis</p>
              </div>
            )
          }

          <AnalysisHistory applicationId={applicationId} refreshKey={historyRefresh} />

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl px-4 py-3 text-sm flex items-start gap-2">
              <span className="shrink-0">✕</span><span>{error}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

// ── Settings ──────────────────────────────────────────────────────────────────

function SettingsPage({ onSaved }) {
  const [form, setForm]       = useState({ name: '', nmls_id: '', company: '', from_email: '' })
  const [saved, setSaved]     = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  useEffect(() => {
    apiFetch('/settings').then(s => { setForm(s); setLoading(false) }).catch(() => setLoading(false))
  }, [])

  async function save(latest) {
    setError(null)
    try {
      await apiFetch('/settings', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(latest),
      })
      setSaved(true)
      onSaved(latest)
      setTimeout(() => setSaved(false), 2000)
    } catch (e) {
      setError(e.message)
    }
  }

  function handleBlur() { save(form) }

  const inputCls = 'w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm text-gray-800 focus:outline-none focus:ring-2 focus:ring-indigo-400 bg-white'

  const fields = [
    { key: 'name',       label: 'Full Name',           placeholder: 'Jane Smith',           type: 'text'  },
    { key: 'nmls_id',    label: 'NMLS ID',              placeholder: '1234567',              type: 'text'  },
    { key: 'company',    label: 'Company / Brokerage',  placeholder: 'Acme Mortgage LLC',    type: 'text'  },
    { key: 'from_email', label: 'From Email (SES)',      placeholder: 'jane@yourcompany.com', type: 'email' },
  ]

  return (
    <div className="max-w-lg">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-sm text-gray-400 mt-1">Your profile is stamped on all exported reports</p>
      </div>

      {loading ? (
        <div className="text-gray-400 text-sm">Loading…</div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm space-y-5">
          {fields.map(({ key, label, placeholder, type }) => (
            <div key={key}>
              <label className="block text-sm font-medium text-gray-700 mb-1.5">{label}</label>
              <input
                type={type}
                className={inputCls}
                placeholder={placeholder}
                value={form[key] || ''}
                onChange={e => setForm(f => ({ ...f, [key]: e.target.value }))}
                onBlur={handleBlur}
              />
            </div>
          ))}

          <div className="flex items-center justify-between pt-2 border-t border-gray-100">
            <p className="text-xs text-gray-400 leading-relaxed">
              Name and NMLS# appear on every exported PDF.
            </p>
            <button
              onClick={() => save(form)}
              className="bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium px-4 py-2 rounded-xl transition"
            >
              {saved ? 'Saved ✓' : 'Save'}
            </button>
          </div>

          {error && <p className="text-xs text-red-500">{error}</p>}
        </div>
      )}
    </div>
  )
}

// ── Root ──────────────────────────────────────────────────────────────────────

function MainApp() {
  const [view, setView] = useState('dashboard')
  const [selectedId, setSelectedId] = useState(null)
  const [profile, setProfile] = useState(null)
  const [recentApps, setRecentApps] = useState(() => {
    try { return JSON.parse(localStorage.getItem('lendable_recent') || '[]') } catch { return [] }
  })

  useEffect(() => {
    apiFetch('/settings').then(setProfile).catch(() => {})
  }, [])

  useEffect(() => {
    localStorage.setItem('lendable_recent', JSON.stringify(recentApps))
  }, [recentApps])

  function openApp(app) {
    setSelectedId(app.application_id)
    setView('detail')
    setRecentApps(prev => {
      const rest = prev.filter(a => a.application_id !== app.application_id)
      return [{ application_id: app.application_id, borrower_name: app.borrower_name, recommended_action: app.recommended_action || null }, ...rest].slice(0, 5)
    })
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar
        view={view}
        onDashboard={() => setView('dashboard')}
        onCreate={() => setView('new')}
        onSettings={() => setView('settings')}
        onOpen={openApp}
        profile={profile}
        recentApps={recentApps}
      />
      <main className="flex-1 px-10 py-10 overflow-y-auto">
        {view === 'dashboard' && (
          <Dashboard onOpen={openApp} />
        )}
        {view === 'new' && (
          <NewApplication
            onCreated={app => { setSelectedId(app.application_id); setView('detail') }}
            onBack={() => setView('dashboard')}
          />
        )}
        {view === 'detail' && (
          <ApplicationDetail applicationId={selectedId} onBack={() => setView('dashboard')} />
        )}
        {view === 'settings' && (
          <SettingsPage onSaved={p => setProfile(p)} />
        )}
      </main>
    </div>
  )
}

export default function App() {
  return (
    <>
      <AuthInit />
      <SignedOut>
        <div className="min-h-screen bg-gray-50 flex items-center justify-center">
          <div className="text-center mb-8 absolute top-12 left-1/2 -translate-x-1/2">
            <div className="flex items-center justify-center gap-2.5 mb-2">
              <div className="w-8 h-8 bg-indigo-500 rounded-lg flex items-center justify-center">
                <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <span className="text-xl font-bold text-gray-900">Lendable</span>
            </div>
            <p className="text-sm text-gray-400">AI-powered mortgage document analyzer</p>
          </div>
          <SignIn routing="hash" />
        </div>
      </SignedOut>
      <SignedIn>
        <MainApp />
      </SignedIn>
    </>
  )
}
