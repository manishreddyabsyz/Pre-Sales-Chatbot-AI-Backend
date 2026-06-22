const ICONS = {
  case_studies: '📁',
  videos: '🎥',
  industry_tracks: '🏭',
}

export default function Sidebar({ collections, activeSlug, onSelect }) {
  return (
    <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
      <div className="px-6 py-5 border-b border-gray-200">
        <h1 className="text-lg font-semibold text-gray-900">Data Uploader</h1>
        <p className="text-xs text-gray-400 mt-0.5">Admin Dashboard</p>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        <p className="text-xs font-medium text-gray-400 px-3 mb-2 uppercase tracking-wider">
          Collections
        </p>
        {collections.map(col => (
          <button
            key={col.slug}
            onClick={() => onSelect(col.slug)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-colors ${
              activeSlug === col.slug
                ? 'bg-blue-50 text-blue-700 font-medium'
                : 'text-gray-600 hover:bg-gray-50'
            }`}
          >
            <span className="text-base">{ICONS[col.slug] || '📂'}</span>
            <span className="flex-1 text-left">{col.label}</span>
            {col.indexing?.status === 'running' ? (
              <span className="text-xs bg-yellow-100 text-yellow-700 px-1.5 py-0.5 rounded-full animate-pulse">
                indexing
              </span>
            ) : (
              <span className="text-xs text-gray-400">{col.vectors_count?.toLocaleString()}</span>
            )}
          </button>
        ))}
      </nav>

      <div className="px-6 py-4 border-t border-gray-200">
        <p className="text-xs text-gray-400">Qdrant Cloud · Google Drive</p>
      </div>
    </aside>
  )
}
