import { forwardRef, useEffect, useRef } from 'react'
import Icon from './Icon.jsx'

const MIN_LENGTH = 5
const MAX_LENGTH = 8000

const Composer = forwardRef(function Composer({ value, onChange, onSubmit, busy, placeholder }, ref) {
  const innerRef = useRef(null)
  const textarea = ref || innerRef
  const canSend = value.trim().length >= MIN_LENGTH && !busy

  useEffect(() => {
    const el = textarea.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 240)}px`
  }, [value, textarea])

  const send = () => {
    if (canSend) onSubmit(value.trim())
  }

  const onKeyDown = (event) => {
    if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) {
      event.preventDefault()
      send()
    }
  }

  return (
    <form
      className={`composer ${busy ? 'busy' : ''}`}
      onSubmit={(e) => {
        e.preventDefault()
        send()
      }}
    >
      <label htmlFor="description" className="sr-only">
        Sistem tanımı
      </label>
      <textarea
        id="description"
        ref={textarea}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={onKeyDown}
        placeholder={placeholder}
        rows={1}
        maxLength={MAX_LENGTH}
        disabled={busy}
      />
      <div className="composer-bar">
        <span className="composer-count">
          {value.length > 0 && `${value.length} / ${MAX_LENGTH}`}
        </span>
        <button type="submit" className="send-btn" disabled={!canSend} aria-label="Analizi başlat">
          {busy ? <span className="spinner" /> : <Icon name="send" size={18} />}
          <span>{busy ? 'Analiz ediliyor' : 'Analiz et'}</span>
        </button>
      </div>
    </form>
  )
})

export default Composer
