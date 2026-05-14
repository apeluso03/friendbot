import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import client from '../api/client.js'
import BotStatusBadge from '../components/BotStatusBadge.jsx'

export default function Dashboard() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [bot, setBot] = useState(null)
  const [sub, setSub] = useState(null)
  const [exampleCount, setExampleCount] = useState(0)
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [error, setError] = useState('')

  async function fetchData() {
    setLoading(true)
    try {
      const [botRes, subRes] = await Promise.allSettled([
        client.get('/bot'),
        client.get('/billing/status'),
      ])
      if (botRes.status === 'fulfilled') {
        setBot(botRes.value.data)
        const countRes = await client.get('/examples/count')
        setExampleCount(countRes.data.count)
      }
      if (subRes.status === 'fulfilled') {
        setSub(subRes.value.data)
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchData() }, [])

  async function handleStart() {
    setError('')
    setActionLoading(true)
    try {
      await client.post('/bot/start')
      await fetchData()
    } catch (err) {
      if (err.response?.status === 402) {
        setError('You need an active subscription to start your bot.')
      } else {
        setError(err.response?.data?.detail || 'Could not start bot.')
      }
    } finally {
      setActionLoading(false)
    }
  }

  async function handleStop() {
    setError('')
    setActionLoading(true)
    try {
      await client.post('/bot/stop')
      await fetchData()
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not stop bot.')
    } finally {
      setActionLoading(false)
    }
  }

  const isActive = sub?.status === 'active'

  if (loading) {
    return <div className="text-gray-400 text-sm py-12 text-center">Loading...</div>
  }

  return (
    <div>
      {searchParams.get('subscribed') === 'true' && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 mb-6 text-green-700 text-sm">
          Subscription activated! You can now start your bot.
        </div>
      )}

      <div className="flex items-center justify-between mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <button
          onClick={() => { localStorage.removeItem('token'); navigate('/login') }}
          className="text-sm text-gray-400 hover:text-gray-600"
        >
          Log out
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 mb-6 text-red-600 text-sm">
          {error}
        </div>
      )}

      {!bot ? (
        <div className="bg-white rounded-2xl border p-8 text-center">
          <p className="text-gray-500 mb-4">You haven't configured a bot yet.</p>
          <Link to="/configure" className="bg-indigo-600 text-white px-6 py-2 rounded-lg hover:bg-indigo-700 inline-block">
            Configure your bot
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Status card */}
          <div className="bg-white rounded-2xl border p-6">
            <h2 className="text-sm font-semibold text-gray-500 uppercase mb-4">Bot Status</h2>
            <div className="flex items-center gap-3 mb-6">
              <BotStatusBadge isActive={bot.is_active} hasConfig={true} />
            </div>
            <div className="space-y-2 text-sm text-gray-700 mb-6">
              <div className="flex justify-between">
                <span className="text-gray-400">Persona</span>
                <span className="font-medium">{bot.persona_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Mode</span>
                <span className="font-medium">{bot.response_mode}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-400">Examples</span>
                <span className="font-medium">{exampleCount}</span>
              </div>
            </div>
            <div className="flex gap-3">
              {bot.is_active ? (
                <button
                  onClick={handleStop}
                  disabled={actionLoading}
                  className="flex-1 bg-red-50 text-red-600 border border-red-200 py-2 rounded-lg text-sm font-medium hover:bg-red-100 disabled:opacity-50"
                >
                  {actionLoading ? 'Stopping...' : 'Stop Bot'}
                </button>
              ) : (
                <button
                  onClick={handleStart}
                  disabled={actionLoading || !isActive}
                  title={!isActive ? 'Subscribe to activate' : ''}
                  className="flex-1 bg-indigo-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {actionLoading ? 'Starting...' : isActive ? 'Start Bot' : 'Subscribe to activate'}
                </button>
              )}
            </div>
          </div>

          {/* Quick links */}
          <div className="bg-white rounded-2xl border p-6">
            <h2 className="text-sm font-semibold text-gray-500 uppercase mb-4">Quick Links</h2>
            <div className="space-y-3">
              <Link to="/configure" className="block w-full border rounded-lg px-4 py-3 text-sm text-gray-700 hover:bg-gray-50">
                Configure bot settings →
              </Link>
              <Link to="/billing" className="block w-full border rounded-lg px-4 py-3 text-sm text-gray-700 hover:bg-gray-50">
                {isActive ? 'Manage subscription →' : 'Subscribe to activate →'}
              </Link>
            </div>
            {sub && (
              <div className="mt-6 text-xs text-gray-400">
                Subscription: <span className={`font-medium ${isActive ? 'text-green-600' : 'text-yellow-600'}`}>{sub.status}</span>
                {sub.current_period_end && (
                  <span> · Renews {new Date(sub.current_period_end).toLocaleDateString()}</span>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
