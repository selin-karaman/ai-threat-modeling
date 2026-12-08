import { useEffect, useState } from 'react'
import Icon from './Icon.jsx'
import ResultView from './ResultView.jsx'
import { PIPELINE_STAGES } from '../labels.js'

function UserMessage({ text }) {
  return (
    <div className="msg msg-user">
      <div className="bubble">{text}</div>
    </div>
  )
}

function Avatar() {
  return (
    <span className="avatar" aria-hidden="true">
      <Icon name="shieldCheck" size={18} />
    </span>
  )
}

function Progress() {
  const [stage, setStage] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => setStage((s) => Math.min(s + 1, PIPELINE_STAGES.length - 1)), 6000)
    return () => clearInterval(timer)
  }, [])

  return (
    <div className="msg msg-assistant">
      <Avatar />
      <div className="progress-card" role="status" aria-live="polite">
        <p className="progress-title">Analiz hazırlanıyor</p>
        <ol className="progress-steps">
          {PIPELINE_STAGES.map((label, index) => {
            const state = index < stage ? 'done' : index === stage ? 'active' : 'waiting'
            return (
              <li key={label} className={`progress-step ${state}`}>
                <span className="progress-marker">
                  {state === 'done' ? <Icon name="check" size={14} /> : state === 'active' ? <span className="spinner small" /> : index + 1}
                </span>
                {label}
              </li>
            )
          })}
        </ol>
        <div className="skeleton-row" />
        <div className="skeleton-row short" />
      </div>
    </div>
  )
}

export default function Conversation({ analysis, pending, onAnswer }) {
  return (
    <div className="conversation">
      <UserMessage text={pending ?? analysis.description} />
      {pending ? (
        <Progress />
      ) : (
        <div className="msg msg-assistant">
          <Avatar />
          <div className="msg-body">
            <ResultView analysis={analysis} onAnswer={onAnswer} />
          </div>
        </div>
      )}
    </div>
  )
}
