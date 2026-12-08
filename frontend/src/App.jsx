import { useCallback, useEffect, useRef, useState } from 'react'
import { createAnalysis, deleteAnalysis, getAnalysis, getHealth, listAnalyses } from './api.js'
import Icon from './components/Icon.jsx'
import Sidebar from './components/Sidebar.jsx'
import Welcome from './components/Welcome.jsx'
import Composer from './components/Composer.jsx'
import Conversation from './components/Conversation.jsx'

export default function App() {
  const [analyses, setAnalyses] = useState([])
  const [current, setCurrent] = useState(null)
  const [pending, setPending] = useState(null)
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [health, setHealth] = useState(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const composerRef = useRef(null)
  const scrollRef = useRef(null)

  const refresh = useCallback(async () => {
    try {
      setAnalyses(await listAnalyses())
    } catch (e) {
      setError(e.message)
    }
  }, [])

  useEffect(() => {
    refresh()
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [refresh])

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: 0 })
  }, [current?.id, pending])

  const focusComposer = () => setTimeout(() => composerRef.current?.focus(), 0)

  const startNew = () => {
    setCurrent(null)
    setDraft('')
    setError('')
    setDrawerOpen(false)
    focusComposer()
  }

  const open = async (id) => {
    setError('')
    setDrawerOpen(false)
    try {
      setCurrent(await getAnalysis(id))
    } catch (e) {
      setError(e.message)
    }
  }

  const remove = async (id) => {
    if (!window.confirm('Bu analiz kalıcı olarak silinsin mi?')) return
    try {
      await deleteAnalysis(id)
      if (current?.id === id) startNew()
      refresh()
    } catch (e) {
      setError(e.message)
    }
  }

  const submit = async (description) => {
    setPending(description)
    setCurrent(null)
    setDraft('')
    setError('')
    try {
      setCurrent(await createAnalysis(description))
      refresh()
    } catch (e) {
      setError(e.message)
      setDraft(description)
    } finally {
      setPending(null)
    }
  }

  const answerQuestions = () => {
    setDraft(`${current.description}\n\nEk bilgiler:\n`)
    setCurrent(null)
    focusComposer()
  }

  const notices = []
  if (health?.demo_mode) {
    notices.push({
      tone: 'info',
      icon: 'sparkle',
      text: 'Demo modu açık. Model çağrılmıyor; geçerli her sistem tanımı için aynı örnek analiz gösteriliyor.',
    })
  }
  if (health && !health.knowledge_base.ready) {
    notices.push({
      tone: 'warning',
      icon: 'alert',
      text: 'Bilgi tabanı yüklenmemiş. backend/scripts/fetch_knowledge_base.py betiğini çalıştırın.',
    })
  }
  if (health && !health.api_key_configured && !health.demo_mode) {
    notices.push({
      tone: 'warning',
      icon: 'alert',
      text: 'ANTHROPIC_API_KEY tanımlı değil. Anahtarı .env dosyasına ekleyin veya DEMO_MODE=true yapın.',
    })
  }

  const showWelcome = !current && !pending

  return (
    <div className="app">
      <Sidebar
        analyses={analyses}
        currentId={current?.id}
        health={health}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        onNew={startNew}
        onOpen={open}
        onDelete={remove}
      />

      <div className="workspace">
        <header className="topbar no-print">
          <button className="icon-btn mobile-only" onClick={() => setDrawerOpen(true)} aria-label="Menüyü aç">
            <Icon name="menu" />
          </button>
          <span className="topbar-title">{current ? current.title : pending ? 'Analiz ediliyor' : 'Yeni analiz'}</span>
          {health?.demo_mode && <span className="pill pill-amber">Demo modu</span>}
        </header>

        <main className="scroll" ref={scrollRef}>
          <div className={`container ${showWelcome ? 'container-center' : ''}`}>
            {notices.map((n) => (
              <div key={n.text} className={`notice notice-${n.tone} no-print`} role="status">
                <Icon name={n.icon} size={18} />
                <span>{n.text}</span>
              </div>
            ))}
            {error && (
              <div className="notice notice-error no-print" role="alert">
                <Icon name="alert" size={18} />
                <span>{error}</span>
                <button className="link-btn" onClick={() => setError('')}>
                  Kapat
                </button>
              </div>
            )}

            {showWelcome ? (
              <Welcome
                onPick={(text) => {
                  setDraft(text)
                  focusComposer()
                }}
              />
            ) : (
              <Conversation analysis={current} pending={pending} onAnswer={answerQuestions} />
            )}
          </div>
        </main>

        <div className="composer-dock no-print">
          <div className="container">
            <Composer
              ref={composerRef}
              value={draft}
              onChange={setDraft}
              onSubmit={submit}
              busy={Boolean(pending)}
              placeholder={
                current
                  ? 'Başka bir sistemi anlat…'
                  : 'Sistemini anlat: bileşenler, kullanıcılar, giriş yöntemi, verilerin saklandığı yerler…'
              }
            />
            <p className="composer-hint">
              Sonuçlar yapay zekâ desteğiyle üretilir ve uzman incelemesi gerektirir · Göndermek için Ctrl/⌘ + Enter
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
