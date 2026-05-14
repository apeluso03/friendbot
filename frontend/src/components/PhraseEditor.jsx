import { useState } from 'react'
import client from '../api/client.js'

export default function PhraseEditor({ onCountChange }) {
  const [phrases, setPhrases] = useState([''])
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  function addPhrase() {
    setPhrases([...phrases, ''])
  }

  function updatePhrase(i, value) {
    const updated = [...phrases]
    updated[i] = value
    setPhrases(updated)
  }

  function removePhrase(i) {
    setPhrases(phrases.filter((_, idx) => idx !== i))
  }

  async function handleSave() {
    const valid = phrases.filter((p) => p.trim())
    if (!valid.length) return

    setError('')
    setSuccess(false)
    setSaving(true)
    try {
      const { data } = await client.post('/examples/phrases', valid)
      setSuccess(true)
      setPhrases([''])
      onCountChange?.(data.count)
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not save phrases.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-3">
      <p className="text-xs text-gray-500">
        The more examples you add, the more accurate the bot will be. Aim for 50+.
      </p>

      <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
        {phrases.map((phrase, i) => (
          <div key={i} className="flex gap-2">
            <input
              type="text"
              placeholder="Type an example message..."
              className="flex-1 border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              value={phrase}
              onChange={(e) => updatePhrase(i, e.target.value)}
            />
            {phrases.length > 1 && (
              <button
                type="button"
                onClick={() => removePhrase(i)}
                className="text-gray-300 hover:text-red-400 text-lg leading-none px-1"
              >
                ×
              </button>
            )}
          </div>
        ))}
      </div>

      <button
        type="button"
        onClick={addPhrase}
        className="text-indigo-600 text-sm hover:underline"
      >
        + Add phrase
      </button>

      {error && <p className="text-red-500 text-xs">{error}</p>}
      {success && <p className="text-green-600 text-xs">Phrases saved.</p>}

      <button
        type="button"
        onClick={handleSave}
        disabled={saving}
        className="w-full bg-gray-900 text-white py-2 rounded-lg text-sm font-medium hover:bg-gray-700 disabled:opacity-50"
      >
        {saving ? 'Saving...' : 'Save phrases'}
      </button>
    </div>
  )
}
