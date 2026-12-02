import { useEffect, useRef, useState } from 'react'
import { detectImage, normalizeResult } from './api/detectApi'
import HeaderBar from './components/HeaderBar'
import UploadDropzone from './components/UploadDropzone'
import XrayViewer from './components/XrayViewer'
import DetectionPanel from './components/DetectionPanel'
import './App.css'

export default function App() {
  const [imageUrl, setImageUrl] = useState('')
  const [size, setSize] = useState(null)
  const [result, setResult] = useState(null)
  const [selectedId, setSelectedId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const request = useRef(null)
  useEffect(() => () => { request.current?.abort() }, [])
  useEffect(() => () => { if (imageUrl) URL.revokeObjectURL(imageUrl) }, [imageUrl])

  async function handleFile(file) {
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) { setError('PNG, JPG 또는 WEBP 이미지를 선택해 주세요.'); return }
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setImageUrl(URL.createObjectURL(file)); setSize(null); setResult(null); setSelectedId(null); setError(''); setLoading(true)
    try {
      const normalized = normalizeResult(await detectImage(file, controller.signal))
      if (controller.signal.aborted) return
      setResult(normalized); setSelectedId(normalized.detections[0]?.id ?? null)
    } catch (err) {
      if (!controller.signal.aborted) setError(err.message || '서버에 연결할 수 없습니다.')
    } finally { if (!controller.signal.aborted) setLoading(false) }
  }

  function handleSample() {
    // 실제 X-ray가 아닌 API 연결 테스트용 합성 이미지
    const canvas = document.createElement('canvas'); canvas.width = 600; canvas.height = 720
    const ctx = canvas.getContext('2d'); ctx.fillStyle = '#101820'; ctx.fillRect(0, 0, 600, 720)
    ctx.fillStyle = '#34434d'; ctx.beginPath(); ctx.ellipse(300, 370, 220, 310, 0, 0, Math.PI * 2); ctx.fill()
    ctx.fillStyle = '#17242d'; for (const x of [210, 390]) { ctx.beginPath(); ctx.ellipse(x, 350, 78, 200, 0, 0, Math.PI * 2); ctx.fill() }
    ctx.strokeStyle = '#82909a'; ctx.lineWidth = 5; for (let y = 200; y < 520; y += 42) { ctx.beginPath(); ctx.ellipse(300, y, 180, 60, 0, 0, Math.PI); ctx.stroke() }
    ctx.fillStyle = '#c0cbd1'; ctx.font = '20px sans-serif'; ctx.fillText('SYNTHETIC TEST IMAGE', 175, 660)
    canvas.toBlob((blob) => { if (blob) handleFile(new File([blob], 'synthetic-xray.png', { type: 'image/png' })) }, 'image/png')
  }

  return <div className="app"><HeaderBar result={result} loading={loading} /><main className="main"><div className="intro"><div><span className="eyebrow">AI-POWERED DETECTION</span><h1>X-ray 이미지 분석</h1><p>이미지를 업로드하여 AI 탐지 결과를 확인하세요.</p></div><span className="intro-badge">✳ &nbsp; IMAGE ANALYSIS</span></div><UploadDropzone onFile={handleFile} onSample={handleSample} loading={loading} />{loading && <div className="notice">이미지를 분석하고 있습니다...</div>}{error && <div className="notice error" role="alert">{error}</div>}<div className="workspace"><XrayViewer imageUrl={imageUrl} size={size} detections={result?.detections ?? []} selectedId={selectedId} onSelect={setSelectedId} onImageLoad={(e) => setSize({ width: e.currentTarget.naturalWidth, height: e.currentTarget.naturalHeight })} /><DetectionPanel detections={result?.detections ?? []} selectedId={selectedId} onSelect={setSelectedId} imageUrl={imageUrl} size={size} result={result} /></div><footer>XRAY INSPECT <span>AI 기반 이미지 분석 시스템</span></footer></main></div>
}
