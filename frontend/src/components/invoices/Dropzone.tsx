// Drag an image here (or click to choose). Hands the File to `onFile`.

import { useRef, useState, type DragEvent } from 'react'
import { ImageUp } from 'lucide-react'
import { cx, Spinner } from '../ui'

const ACCEPT = ['image/jpeg', 'image/png', 'image/webp']
const MAX_MB = 5

export function Dropzone({ onFile, busy }: { onFile: (f: File) => void; busy?: boolean }) {
  const input = useRef<HTMLInputElement>(null)
  const [over, setOver] = useState(false)
  const [error, setError] = useState('')

  const pick = (file?: File) => {
    if (!file) return
    // Check in the browser first for instant feedback (the server checks again)
    if (!ACCEPT.includes(file.type)) return setError('Please choose a JPG, PNG or WEBP image.')
    if (file.size > MAX_MB * 1024 * 1024) return setError(`Image must be under ${MAX_MB} MB.`)
    setError('')
    onFile(file)
  }

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setOver(false)
    pick(e.dataTransfer.files[0])
  }

  return (
    <div>
      <button
        type="button"
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        disabled={busy}
        className={cx(
          'flex w-full flex-col items-center gap-3 rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-colors',
          over ? 'border-brand-500 bg-brand-50' : 'border-ink-300 bg-white hover:border-brand-500',
        )}
      >
        {busy ? <Spinner className="size-8" /> : <ImageUp className="size-9 text-brand-600" aria-hidden />}
        <span className="font-bold">{busy ? 'Reading your invoice…' : 'Drop an invoice or receipt photo'}</span>
        <span className="text-sm text-ink-500">or click to choose · JPG, PNG, WEBP up to {MAX_MB} MB</span>
      </button>
      <input ref={input} type="file" accept={ACCEPT.join(',')} className="hidden"
        onChange={(e) => { pick(e.target.files?.[0]); e.target.value = '' }} />
      {error && <p role="alert" className="mt-2 text-sm text-red-700">{error}</p>}
    </div>
  )
}
