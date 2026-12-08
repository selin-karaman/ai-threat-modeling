import Icon from './Icon.jsx'
import { STATUS } from '../labels.js'

const DAY = 24 * 60 * 60 * 1000

function groupByDate(analyses) {
  const startOfToday = new Date()
  startOfToday.setHours(0, 0, 0, 0)
  const groups = [
    ['Bugün', (d) => d >= startOfToday],
    ['Son 7 gün', (d) => d >= new Date(startOfToday - 6 * DAY)],
    ['Daha önce', () => true],
  ]
  const result = groups.map(([label]) => ({ label, items: [] }))
  for (const analysis of analyses) {
    const date = new Date(analysis.created_at)
    const index = groups.findIndex(([, test]) => test(date))
    result[index].items.push(analysis)
  }
  return result.filter((g) => g.items.length)
}

export default function Sidebar({ analyses, currentId, health, open, onClose, onNew, onOpen, onDelete }) {
  return (
    <>
      <div className={`scrim ${open ? 'visible' : ''}`} onClick={onClose} aria-hidden="true" />
      <aside className={`sidebar no-print ${open ? 'open' : ''}`} aria-label="Analiz geçmişi">
        <div className="brand">
          <span className="brand-mark">
            <Icon name="shieldCheck" size={20} />
          </span>
          <span className="brand-text">
            <strong>Tehdit Modelleme</strong>
            <small>Yapay zekâ destekli analiz</small>
          </span>
          <button className="icon-btn mobile-only on-dark" onClick={onClose} aria-label="Menüyü kapat">
            <Icon name="close" />
          </button>
        </div>

        <button className="new-btn" onClick={onNew}>
          <Icon name="plus" size={18} />
          Yeni analiz
        </button>

        <nav className="history">
          {analyses.length === 0 && <p className="history-empty">Henüz analiz yok. İlk sistemini anlatarak başla.</p>}
          {groupByDate(analyses).map((group) => (
            <section key={group.label}>
              <h2 className="history-label">{group.label}</h2>
              <ul>
                {group.items.map((a) => (
                  <li key={a.id} className={a.id === currentId ? 'active' : ''}>
                    <button className="history-item" onClick={() => onOpen(a.id)} title={a.title}>
                      <span className={`status-dot dot-${a.status}`} aria-label={STATUS[a.status]} role="img" />
                      <span className="history-title">{a.title}</span>
                    </button>
                    <button className="history-delete" onClick={() => onDelete(a.id)} aria-label={`${a.title} analizini sil`}>
                      <Icon name="trash" size={16} />
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </nav>

        <footer className="sidebar-footer">
          {health ? (
            <>
              <div className="env-row">
                <span className={`env-dot ${health.demo_mode ? 'amber' : health.api_key_configured ? 'green' : 'red'}`} />
                {health.demo_mode ? 'Demo modu' : health.model}
              </div>
              <div className="env-row muted">
                <Icon name="database" size={14} />
                {health.knowledge_base.ready
                  ? `${health.knowledge_base.cwe} CWE · ${health.knowledge_base.asvs} ASVS 5.0`
                  : 'Bilgi tabanı yok'}
              </div>
            </>
          ) : (
            <div className="env-row muted">
              <span className="env-dot red" />
              Sunucuya ulaşılamıyor
            </div>
          )}
        </footer>
      </aside>
    </>
  )
}
