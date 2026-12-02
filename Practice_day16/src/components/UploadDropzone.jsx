import { useRef, useState } from 'react'

export default function UploadDropzone({ onFile, onSample, loading }) {
  const input = useRef(null)
  const [dragging, setDragging] = useState(false)
  return <section className="upload-section"><div className={`dropzone ${dragging ? 'dragging' : ''}`} onDragOver={(e) => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(e) => { e.preventDefault(); setDragging(false); if (e.dataTransfer.files[0]) onFile(e.dataTransfer.files[0]) }}>
    <div className="upload-icon">↑</div><div className="upload-copy"><strong>이미지를 드래그하거나 파일을 선택하세요</strong><span>PNG, JPG, WEBP 이미지 지원</span></div><input ref={input} type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={(e) => { if (e.target.files[0]) onFile(e.target.files[0]); e.target.value = '' }} /><button type="button" className="button secondary" onClick={() => input.current?.click()}>파일 선택</button>
  </div><button type="button" className="sample" onClick={onSample} disabled={loading}>◈ &nbsp; 합성 샘플 이미지로 테스트 <span>↗</span></button></section>
}
