import { Link, useNavigate } from 'react-router-dom'

export default function NavBar() {
  const navigate = useNavigate()

  function logout() {
    localStorage.removeItem('token')
    navigate('/login')
  }

  return (
    <nav className="bg-white border-b px-6 py-3 flex justify-between items-center">
      <Link to="/dashboard" className="text-indigo-600 font-bold text-lg">FriendBot</Link>
      <div className="flex items-center gap-6">
        <Link to="/dashboard" className="text-sm text-gray-600 hover:text-gray-900">Dashboard</Link>
        <Link to="/configure" className="text-sm text-gray-600 hover:text-gray-900">Configure</Link>
        <Link to="/billing" className="text-sm text-gray-600 hover:text-gray-900">Billing</Link>
        <button onClick={logout} className="text-sm text-gray-400 hover:text-gray-600">Log out</button>
      </div>
    </nav>
  )
}
