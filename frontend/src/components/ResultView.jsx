import { useState } from 'react'
import { exportUrl } from '../api.js'
import Icon from './Icon.jsx'
import SystemModelPanel from './SystemModelPanel.jsx'
import ThreatsPanel from './ThreatsPanel.jsx'
import RequirementsPanel from './RequirementsPanel.jsx'
import TestsPanel from './TestsPanel.jsx'
import TraceabilityPanel from './TraceabilityPanel.jsx'
import ValidationPanel from './ValidationPanel.jsx'
import { RISK, RISK_ORDER } from '../labels.js'

const TABS = [
  { id: 'threats', label: 'Tehditler', icon: 'alert', Panel: ThreatsPanel },
  { id: 'system', label: 'Sistem modeli', icon: 'layers', Panel: SystemModelPanel },
  { id: 'requirements', label: 'Gereksinimler', icon: 'list', Panel: RequirementsPanel },
  { id: 'tests', label: 'Test senaryoları', icon: 'beaker', Panel: TestsPanel },
  { id: 'trace', label: 'İzlenebilirlik', icon: 'link', Panel: TraceabilityPanel },
  { id: 'validation', label: 'Doğrulama', icon: 'checkCircle', Panel: ValidationPanel },
]

function Stats({ stats }) {
  const items = [
    ['Model', stats.model],
    ['Süre', `${stats.duration_seconds} sn`],
    ['Çağrı', stats.calls],
    ['Yeniden deneme', stats.retries],
    ['Token', `${stats.input_tokens.toLocaleString('tr-TR')} / ${stats.output_tokens.toLocaleString('tr-TR')}`],
  ]
  return (
    <dl className="stats">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function StateCard({ tone, icon, title, children }) {
  return (
    <section className={`state-card state-${tone}`}>
      <span className="state-icon">
        <Icon name={icon} size={20} />
      </span>
      <div className="state-body">
        <h2>{title}</h2>
        {children}
      </div>
    </section>
  )
}

function RiskBar({ threats }) {
  const total = threats.length || 1
  const counts = RISK_ORDER.map((risk) => [risk, threats.filter((t) => t.risk === risk).length])
  return (
    <div className="risk-overview">
      <div className="risk-bar" role="img" aria-label={counts.map(([r, c]) => `${RISK[r]}: ${c}`).join(', ')}>
        {counts.map(([risk, count]) =>
          count ? <span key={risk} className={`seg seg-${risk}`} style={{ flexGrow: count / total }} /> : null,
        )}
      </div>
      <ul className="risk-legend">
        {counts.map(([risk, count]) => (
          <li key={risk}>
            <span className={`legend-dot seg-${risk}`} />
            {RISK[risk]} <strong>{count}</strong>
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function ResultView({ analysis, onAnswer }) {
  const [tab, setTab] = useState('threats')

  if (analysis.status === 'needs_info') {
    return (
      <StateCard tone="info" icon="question" title="Biraz daha bilgi gerekiyor">
        <p>Tehditlerin doğru çıkması için şu soruları cevaplaman yardımcı olur:</p>
        <ol className="questions">
          {analysis.questions.map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ol>
        <button className="btn btn-primary" onClick={onAnswer}>
          Cevapları ekle
          <Icon name="arrowRight" size={16} />
        </button>
      </StateCard>
    )
  }

  if (analysis.status === 'off_topic') {
    return (
      <StateCard tone="warning" icon="ban" title="Konu dışı istek">
        <p>{analysis.message}</p>
        <p className="muted">
          Analiz için bir yazılım sisteminin bileşenlerini, kullanıcılarını ve verilerini anlatan bir tanım yaz.
        </p>
      </StateCard>
    )
  }

  if (analysis.status === 'failed') {
    return (
      <StateCard tone="error" icon="alert" title="Analiz tamamlanamadı">
        <p>
          <strong>{analysis.failed_stage}</strong> aşamasında model çıktısı yeniden denemelere rağmen şemaya uymadı.
        </p>
        <pre className="error-detail">{analysis.error}</pre>
        <Stats stats={analysis.stats} />
      </StateCard>
    )
  }

  const validation = analysis.validation
  const issues = validation.trace_issues.length + validation.coverage_gaps.length
  const counts = [
    ['layers', 'Bileşen', analysis.system.components.length],
    ['alert', 'Tehdit', analysis.threats.length],
    ['list', 'Gereksinim', analysis.requirements.length],
    ['beaker', 'Test', analysis.tests.length],
  ]

  return (
    <article className="result">
      <header className="result-head">
        <div>
          <p className="eyebrow">Tehdit modeli</p>
          <h1 className="result-title">{analysis.title}</h1>
        </div>
        <div className="export no-print">
          <a className="btn btn-ghost" href={exportUrl(analysis.id, 'json')}>
            <Icon name="download" size={16} />
            JSON
          </a>
          <a className="btn btn-ghost" href={exportUrl(analysis.id, 'markdown')}>
            <Icon name="download" size={16} />
            Markdown
          </a>
          <a className="btn btn-ghost" href={exportUrl(analysis.id, 'pdf')}>
            <Icon name="download" size={16} />
            PDF
          </a>
        </div>
      </header>

      <div className="metrics">
        {counts.map(([icon, label, value]) => (
          <div key={label} className="metric">
            <span className="metric-icon">
              <Icon name={icon} size={18} />
            </span>
            <span className="metric-value">{value}</span>
            <span className="metric-label">{label}</span>
          </div>
        ))}
        <div className={`metric ${issues ? 'metric-warn' : 'metric-ok'}`}>
          <span className="metric-icon">
            <Icon name={issues ? 'alert' : 'checkCircle'} size={18} />
          </span>
          <span className="metric-value">{issues}</span>
          <span className="metric-label">Doğrulama sorunu</span>
        </div>
      </div>

      <RiskBar threats={analysis.threats} />

      <p className="summary">{analysis.summary}</p>
      <Stats stats={analysis.stats} />

      <div className="tabs no-print" role="tablist" aria-label="Analiz bölümleri">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            className={`tab ${tab === t.id ? 'active' : ''}`}
            onClick={() => setTab(t.id)}
          >
            <Icon name={t.icon} size={16} />
            {t.label}
          </button>
        ))}
      </div>

      {TABS.map(({ id, label, Panel }) => (
        <section
          key={id}
          id={`panel-${id}`}
          role="tabpanel"
          aria-labelledby={`tab-${id}`}
          className={`panel ${tab === id ? '' : 'hidden'}`}
        >
          <h2 className="print-only">{label}</h2>
          <Panel analysis={analysis} />
        </section>
      ))}

      <p className="disclaimer">
        <Icon name="info" size={16} />
        Bu sonuçlar yapay zekâ desteğiyle üretilmiştir. Kullanmadan önce bir güvenlik uzmanının incelemesi gerekir.
      </p>
    </article>
  )
}
