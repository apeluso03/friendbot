import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import client from '../api/client.js'
import ExampleUploader from '../components/ExampleUploader.jsx'

const RESPONSE_MODES = [
  { value: 'always', label: 'Always', desc: 'Reply to every message' },
  { value: 'mention', label: 'Mention only', desc: 'Reply only when @mentioned' },
  { value: 'random', label: 'Random', desc: 'Reply with a random chance' },
  { value: 'hybrid', label: 'Hybrid', desc: 'Reply when @mentioned or random chance' },
]

export default function Configure() {
  const navigate = useNavigate()
  const [existing, setExisting] = useState(null)
  const [form, setForm] = useState({
    discord_token: '',
    persona_name: '',
    response_mode: 'mention',
    random_response_chance: 0.3,
    max_history_messages: 20,
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)
  const [showToken, setShowToken] = useState(false)
  const [showDiscordHelp, setShowDiscordHelp] = useState(false)

  useEffect(() => {
    async function load() {
      try {
        const { data } = await client.get('/bot')
        setExisting(data)
        setForm({
          discord_token: '',
          persona_name: data.persona_name,
          response_mode: data.response_mode,
          random_response_chance: data.random_response_chance,
          max_history_messages: data.max_history_messages,
        })
      } catch {
        // no bot yet — that's fine
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setSuccess(false)
    setSaving(true)
    try {
      const payload = { ...form }
      if (!payload.discord_token) delete payload.discord_token

      if (existing) {
        await client.patch('/bot', payload)
      } else {
        if (!form.discord_token) {
          setError('Discord token is required for initial setup.')
          setSaving(false)
          return
        }
        await client.post('/bot', payload)
      }
      setSuccess(true)
      // Clear the token input after save
      setForm((f) => ({ ...f, discord_token: '' }))
      const { data } = await client.get('/bot')
      setExisting(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not save settings.')
    } finally {
      setSaving(false)
    }
  }

  const showRandomSlider = ['random', 'hybrid'].includes(form.response_mode)

  if (loading) return <div className="text-gray-400 text-sm py-12 text-center">Loading...</div>

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-8">Configure Your Bot</h1>

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Persona */}
        <section className="bg-white rounded-2xl border p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Persona</h2>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Persona name
            <span className="text-gray-400 font-normal ml-1">— who is this bot impersonating?</span>
          </label>
          <input
            type="text"
            required={!existing}
            placeholder="e.g. Jake"
            className="w-full border rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            value={form.persona_name}
            onChange={(e) => setForm({ ...form, persona_name: e.target.value })}
          />
        </section>

        {/* Discord */}
        <section className="bg-white rounded-2xl border p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-1">Discord Bot Token</h2>
          <p className="text-sm text-gray-500 mb-4">
            {existing ? 'Leave blank to keep your current token.' : 'Required to connect to Discord.'}
          </p>

          <button
            type="button"
            onClick={() => setShowDiscordHelp(!showDiscordHelp)}
            className="text-indigo-600 text-sm mb-3 hover:underline"
          >
            {showDiscordHelp ? 'Hide' : 'How do I get a token?'}
          </button>

          {showDiscordHelp && (
            <ol className="text-sm text-gray-600 space-y-1 mb-4 list-decimal list-inside bg-gray-50 rounded-lg p-4">
              <li>Go to <span className="font-mono text-indigo-600">discord.com/developers/applications</span></li>
              <li>Click "New Application" and give it a name</li>
              <li>Go to the "Bot" tab and click "Add Bot"</li>
              <li>Enable "Message Content Intent" under Privileged Gateway Intents</li>
              <li>Click "Reset Token" and copy the token</li>
              <li>Under OAuth2 → URL Generator, select bot scope + "Send Messages" permission, then invite it to your server</li>
            </ol>
          )}

          <div className="relative">
            <input
              type={showToken ? 'text' : 'password'}
              placeholder={existing ? '••••••••••••••••••••' : 'Paste your bot token'}
              className="w-full border rounded-lg px-3 py-2 text-sm pr-16 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              value={form.discord_token}
              onChange={(e) => setForm({ ...form, discord_token: e.target.value })}
            />
            <button
              type="button"
              onClick={() => setShowToken(!showToken)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-400 hover:text-gray-600"
            >
              {showToken ? 'Hide' : 'Show'}
            </button>
          </div>
        </section>

        {/* Response mode */}
        <section className="bg-white rounded-2xl border p-6">
          <h2 className="text-base font-semibold text-gray-900 mb-4">Response Mode</h2>
          <div className="space-y-3">
            {RESPONSE_MODES.map(({ value, label, desc }) => (
              <label key={value} className="flex items-start gap-3 cursor-pointer">
                <input
                  type="radio"
                  name="response_mode"
                  value={value}
                  checked={form.response_mode === value}
                  onChange={() => setForm({ ...form, response_mode: value })}
                  className="mt-0.5"
                />
                <div>
                  <div className="text-sm font-medium text-gray-900">{label}</div>
                  <div className="text-xs text-gray-500">{desc}</div>
                </div>
              </label>
            ))}
          </div>

          {showRandomSlider && (
            <div className="mt-4 pt-4 border-t">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Random response chance: <span className="font-bold text-indigo-600">{Math.round(form.random_response_chance * 100)}%</span>
              </label>
              <input
                type="range"
                min="0.05"
                max="1"
                step="0.05"
                className="w-full accent-indigo-600"
                value={form.random_response_chance}
                onChange={(e) => setForm({ ...form, random_response_chance: parseFloat(e.target.value) })}
              />
            </div>
          )}
        </section>

        {/* Examples */}
        <ExampleUploader />

        {/* Save */}
        {error && <p className="text-red-500 text-sm">{error}</p>}
        {success && <p className="text-green-600 text-sm">Settings saved successfully.</p>}
        <button
          type="submit"
          disabled={saving}
          className="w-full bg-indigo-600 text-white py-3 rounded-xl font-semibold hover:bg-indigo-700 disabled:opacity-50"
        >
          {saving ? 'Saving...' : existing ? 'Save changes' : 'Create bot'}
        </button>
      </form>
    </div>
  )
}
