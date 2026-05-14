import { useEffect, useState } from 'react'
import client from '../api/client.js'

export default function Billing() {
  const [sub, setSub] = useState(null)
  const [loading, setLoading] = useState(true)
  const [actionLoading, setActionLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    async function load() {
      try {
        const { data } = await client.get('/billing/status')
        setSub(data)
      } catch {
        setSub(null)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  async function handleSubscribe() {
    setError('')
    setActionLoading(true)
    try {
      const { data } = await client.post('/billing/checkout')
      window.location.href = data.url
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not start checkout.')
      setActionLoading(false)
    }
  }

  async function handlePortal() {
    setError('')
    setActionLoading(true)
    try {
      const { data } = await client.post('/billing/portal')
      window.location.href = data.url
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not open billing portal.')
      setActionLoading(false)
    }
  }

  const isActive = sub?.status === 'active'

  if (loading) return <div className="text-gray-400 text-sm py-12 text-center">Loading...</div>

  return (
    <div className="max-w-lg">
      <h1 className="text-2xl font-bold text-gray-900 mb-8">Billing</h1>

      <div className="bg-white rounded-2xl border p-6">
        <h2 className="text-base font-semibold text-gray-900 mb-4">FriendBot Monthly</h2>

        <div className="flex items-center gap-3 mb-6">
          <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium ${
            isActive ? 'bg-green-100 text-green-700' :
            sub?.status === 'past_due' ? 'bg-yellow-100 text-yellow-700' :
            'bg-gray-100 text-gray-500'
          }`}>
            <span className={`w-2 h-2 rounded-full ${
              isActive ? 'bg-green-500' :
              sub?.status === 'past_due' ? 'bg-yellow-500' : 'bg-gray-400'
            }`} />
            {sub?.status === 'none' || !sub ? 'No subscription' : sub.status.charAt(0).toUpperCase() + sub.status.slice(1)}
          </span>
        </div>

        {isActive && sub?.current_period_end && (
          <p className="text-sm text-gray-500 mb-6">
            Next renewal: {new Date(sub.current_period_end).toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}
          </p>
        )}

        {error && <p className="text-red-500 text-sm mb-4">{error}</p>}

        {isActive ? (
          <button
            onClick={handlePortal}
            disabled={actionLoading}
            className="w-full border border-gray-300 text-gray-700 py-2 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
          >
            {actionLoading ? 'Opening...' : 'Manage subscription'}
          </button>
        ) : (
          <button
            onClick={handleSubscribe}
            disabled={actionLoading}
            className="w-full bg-indigo-600 text-white py-2 rounded-lg text-sm font-semibold hover:bg-indigo-700 disabled:opacity-50"
          >
            {actionLoading ? 'Redirecting...' : 'Subscribe — $9/month'}
          </button>
        )}
      </div>

      <p className="text-xs text-gray-400 text-center mt-4">
        Payments are securely processed by Stripe. Cancel any time from the billing portal.
      </p>
    </div>
  )
}
