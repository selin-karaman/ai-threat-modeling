import Icon from './Icon.jsx'
import { EXAMPLES } from '../labels.js'

const STEPS = [
  ['layers', 'Sistem modeli', 'Bileşenler, veri akışları, güven sınırları'],
  ['alert', 'Tehditler', 'STRIDE kural tabanı ve CWE doğrulaması'],
  ['list', 'Gereksinimler', 'OWASP ASVS 5.0 maddelerine eşleme'],
  ['beaker', 'Test senaryoları', 'Gherkin: Diyelim ki / Eğer ki / O zaman'],
]

export default function Welcome({ onPick }) {
  return (
    <section className="welcome">
      <div className="welcome-badge">
        <Icon name="shieldCheck" size={28} />
      </div>
      <h1>Hangi sistemi analiz edelim?</h1>
      <p className="welcome-lead">
        Sistemini doğal dille anlat. Bileşenden teste uzanan izlenebilir bir tehdit modeli çıkaralım.
      </p>

      <ol className="pipeline-steps">
        {STEPS.map(([icon, title, text], index) => (
          <li key={title}>
            <span className="step-icon">
              <Icon name={icon} size={18} />
            </span>
            <span className="step-text">
              <strong>
                {index + 1}. {title}
              </strong>
              <small>{text}</small>
            </span>
          </li>
        ))}
      </ol>

      <h2 className="section-label">Bir örnekle başla</h2>
      <div className="examples">
        {EXAMPLES.map((example) => (
          <button key={example.title} className="example-card" onClick={() => onPick(example.text)}>
            <span className="example-icon">
              <Icon name={example.icon} size={18} />
            </span>
            <strong>{example.title}</strong>
            <span className="example-text">{example.text}</span>
            <span className="example-cta">
              Kullan <Icon name="arrowRight" size={14} />
            </span>
          </button>
        ))}
      </div>
    </section>
  )
}
