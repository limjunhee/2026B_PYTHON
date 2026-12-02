export default function HeaderBar({ result, loading }) {
  const status = result?.status?.toLowerCase()
  const safe = ['safe', 'normal', '안전', '정상'].includes(status)
  const danger = ['danger', 'unsafe', '위험', '이상'].includes(status)
  const verdict = result ? (safe ? '안전' : danger ? '위험' : '확인 필요') : '분석 전'
  return <header className="header"><div><span className="brand-icon">✳</span><div><strong>XRAY INSPECT</strong><small>AI IMAGE ANALYSIS</small></div></div><div className="header-status"><span className={`status ${danger ? 'danger' : safe ? 'safe' : ''}`}>● {loading ? '분석 중' : verdict}</span><span className="time">추론 시간 <b>{result?.inferenceTime != null ? `${result.inferenceTime.toFixed(1)} ms` : '—'}</b></span></div></header>
}
