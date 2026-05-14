import { useCallback, useEffect, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import client from '../api/client.js'
import PhraseEditor from './PhraseEditor.jsx'

export default function ExampleUploader() {
  const [tab, setTab] = useState('file')
  const [count, setCount] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadResult, setUploadResult] = useState(null)
  const [uploadError, setUploadError] = useState('')
  const [clearing, setClearing] = useState(false)
  const [confirmClear, setConfirmClear] = useState(false)
  const [showFormat, setShowFormat] = useState(false)

  async function fetchCount() {
    try {
      const { data } = await client.get('/examples/count')
      setCount(data.count)
    } catch {
      setCount(0)
    }
  }

  useEffect(() => { fetchCount() }, [])

  const onDrop = useCallback(async (accepted) => {
    if (!accepted.length) return
    const file = accepted[0]
    setUploadResult(null)
    setUploadError('')
    setUploading(true)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const { data } = await client.post('/examples/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setUploadResult({ filename: file.name, count: data.count })
      setCount(data.count)
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'text/plain': ['.txt'], 'application/json': ['.json'] },
    multiple: false,
  })

  async function handleClear() {
    if (!confirmClear) {
      setConfirmClear(true)
      return
    }
    setClearing(true)
    try {
      await client.delete('/examples')
      setCount(0)
      setUploadResult(null)
    } catch {
      // ignore
    } finally {
      setClearing(false)
      setConfirmClear(false)
    }
  }

  return (
    <section className="bg-white rounded-2xl border p-6">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-base font-semibold text-gray-900">Example Messages</h2>
        {count !== null && (
          <span className="text-sm text-gray-500">
            <span className="font-medium text-gray-900">{count}</span> examples stored
          </span>
        )}
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-4 border-b">
        {['file', 'manual'].map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
              tab === t
                ? 'border-indigo-600 text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            {t === 'file' ? 'File Drop' : 'Manual Entry'}
          </button>
        ))}
      </div>

      {tab === 'file' && (
        <div>
          <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
              isDragActive ? 'border-indigo-500 bg-indigo-50' : 'border-gray-200 hover:border-gray-300'
            }`}
          >
            <input {...getInputProps()} />
            {uploading ? (
              <p className="text-gray-500 text-sm">Uploading...</p>
            ) : isDragActive ? (
              <p className="text-indigo-600 text-sm font-medium">Drop it here</p>
            ) : (
              <div>
                <p className="text-gray-500 text-sm">Drag & drop a .txt or .json file, or click to browse</p>
                <p className="text-gray-400 text-xs mt-1">Accepts .txt and .json only</p>
              </div>
            )}
          </div>

          {uploadResult && (
            <p className="text-green-600 text-sm mt-3">
              {uploadResult.count} messages imported from {uploadResult.filename}
            </p>
          )}
          {uploadError && <p className="text-red-500 text-sm mt-3">{uploadError}</p>}

          <button
            type="button"
            onClick={() => setShowFormat(!showFormat)}
            className="text-indigo-600 text-xs mt-3 hover:underline"
          >
            {showFormat ? 'Hide' : 'What format?'}
          </button>
          {showFormat && (
            <div className="mt-2 text-xs text-gray-600 bg-gray-50 rounded-lg p-4 space-y-2">
              <p><strong>.txt</strong> — One message per line. Lines starting with # are ignored.</p>
              <p><strong>.json (flat list)</strong> — <code>["hey what's up", "lmaooo no way"]</code></p>
              <p><strong>.json (conversation)</strong> — Array of objects with <code>role</code> and <code>content</code>.
                Only messages where <code>role == "friend"</code> are imported.</p>
            </div>
          )}
        </div>
      )}

      {tab === 'manual' && (
        <PhraseEditor onCountChange={(c) => setCount(c)} />
      )}

      {/* Clear */}
      {count > 0 && (
        <div className="mt-4 pt-4 border-t flex justify-end">
          <button
            type="button"
            onClick={handleClear}
            disabled={clearing}
            className="text-red-400 hover:text-red-600 text-xs disabled:opacity-50"
          >
            {clearing ? 'Clearing...' : confirmClear ? 'Click again to confirm' : 'Clear all examples'}
          </button>
        </div>
      )}
    </section>
  )
}
