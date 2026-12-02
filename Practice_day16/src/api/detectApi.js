const API_URL = import.meta.env.VITE_DETECT_API_URL || 'http://localhost:8000/predict'

// FastAPI: file: UploadFile = File(...) 형태의 multipart 요청
export async function detectImage(file, signal) {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch(API_URL, { method: 'POST', body: form, signal })
  if (!response.ok) throw new Error(`분석 요청에 실패했습니다. (HTTP ${response.status})`)
  return response.json()
}

// 응답 예: { detections: [{ id, label, confidence, bbox: [x1, y1, x2, y2] }], inference_time_ms, status }
export function normalizeResult(data) {
  const items = data.detections ?? data.predictions ?? []
  if (!Array.isArray(items)) throw new Error('탐지 결과 형식이 올바르지 않습니다.')
  const detections = items.map((item, index) => {
    const box = item.bbox ?? item.box
    const coords = Array.isArray(box) ? box : box && [box.x1, box.y1, box.x2, box.y2]
    if (!coords || coords.length !== 4 || !coords.every((value) => Number.isFinite(Number(value)))) {
      throw new Error('바운딩 박스 형식이 올바르지 않습니다. [x1, y1, x2, y2]가 필요합니다.')
    }
    return { id: String(item.id ?? index), label: item.label ?? item.class_name ?? '객체', confidence: Number(item.confidence ?? item.score ?? 0), bbox: coords.map(Number) }
  })
  const rawTime = data.inference_time_ms ?? data.inferenceTimeMs ?? data.inference_time
  const time = Number(rawTime)
  const status = data.status ?? data.result
  return { detections, inferenceTime: rawTime != null && Number.isFinite(time) ? time : null, status: typeof status === 'string' ? status : null }
}
