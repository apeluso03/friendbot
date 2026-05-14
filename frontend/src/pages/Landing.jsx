import { Link } from 'react-router-dom'

export default function Landing() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="flex justify-between items-center px-8 py-4 border-b">
        <span className="text-xl font-bold text-indigo-600">FriendBot</span>
        <div className="flex gap-4">
          <Link to="/login" className="text-gray-600 hover:text-gray-900">Log in</Link>
          <Link to="/register" className="bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700">
            Get started
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="text-center px-4 py-24 max-w-3xl mx-auto">
        <h1 className="text-5xl font-extrabold text-gray-900 mb-6">
          Your friend,<br />always online.
        </h1>
        <p className="text-xl text-gray-500 mb-10">
          FriendBot learns your friend's texting style and keeps the conversation going in Discord —
          powered by Claude AI. No coding required.
        </p>
        <Link
          to="/register"
          className="bg-indigo-600 text-white px-8 py-4 rounded-xl text-lg font-semibold hover:bg-indigo-700 inline-block"
        >
          Create your bot for free
        </Link>
      </section>

      {/* Steps */}
      <section className="bg-gray-50 py-20 px-4">
        <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">How it works</h2>
        <div className="max-w-4xl mx-auto grid grid-cols-1 md:grid-cols-3 gap-8">
          {[
            {
              step: '1',
              title: 'Upload examples',
              desc: 'Paste or upload real messages from your friend. The more you add, the better the impersonation.',
            },
            {
              step: '2',
              title: 'Connect Discord',
              desc: 'Paste your Discord bot token from the Developer Portal. Takes two minutes.',
            },
            {
              step: '3',
              title: 'Subscribe & launch',
              desc: 'Subscribe to activate. Your bot goes live instantly — no servers, no code.',
            },
          ].map(({ step, title, desc }) => (
            <div key={step} className="bg-white rounded-2xl p-8 shadow-sm text-center">
              <div className="w-12 h-12 bg-indigo-100 rounded-full flex items-center justify-center text-indigo-600 font-bold text-xl mx-auto mb-4">
                {step}
              </div>
              <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
              <p className="text-gray-500 text-sm">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Pricing */}
      <section className="py-20 px-4">
        <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">Simple pricing</h2>
        <div className="max-w-sm mx-auto bg-white border-2 border-indigo-600 rounded-2xl p-8 text-center shadow-lg">
          <div className="text-indigo-600 font-semibold mb-2">FriendBot Monthly</div>
          <div className="text-5xl font-extrabold text-gray-900 mb-1">$9</div>
          <div className="text-gray-400 mb-6">per month</div>
          <ul className="text-left text-gray-700 space-y-3 mb-8">
            {[
              '1 Discord bot',
              'Unlimited messages',
              'Powered by Claude AI',
              'All response modes',
              'Conversation history',
              'Cancel any time',
            ].map((f) => (
              <li key={f} className="flex items-center gap-2">
                <span className="text-green-500 font-bold">✓</span> {f}
              </li>
            ))}
          </ul>
          <Link
            to="/register"
            className="block bg-indigo-600 text-white py-3 rounded-xl font-semibold hover:bg-indigo-700"
          >
            Get started
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="text-center text-gray-400 py-8 border-t text-sm">
        © {new Date().getFullYear()} FriendBot. Your data is encrypted and never read by us.
      </footer>
    </div>
  )
}
