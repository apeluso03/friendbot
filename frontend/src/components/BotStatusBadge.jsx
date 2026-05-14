export default function BotStatusBadge({ isActive, hasConfig }) {
  if (!hasConfig) {
    return (
      <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-yellow-50 text-yellow-700 text-sm font-medium">
        <span className="w-2 h-2 rounded-full bg-yellow-400" />
        Not configured
      </span>
    )
  }

  if (isActive) {
    return (
      <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-50 text-green-700 text-sm font-medium">
        <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
        Running
      </span>
    )
  }

  return (
    <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 text-gray-500 text-sm font-medium">
      <span className="w-2 h-2 rounded-full bg-gray-400" />
      Stopped
    </span>
  )
}
