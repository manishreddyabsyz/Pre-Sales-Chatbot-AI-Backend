import { useState } from 'react'
import { deleteFile } from '../api'

export default function FileTable({ files, loading, slug, onDeleted, onError }) {
  const [deletingId, setDeletingId] = useState(null)

  const handleDelete = async (file) => {
    if (!confirm(`Delete "${file.name}" from Google Drive?`)) return
    setDeletingId(file.id)
    try {
      await deleteFile(slug, file.id)
      onDeleted(file.id)
    } catch (e) {
      onError(e.message)
    } finally {
      setDeletingId(null)
    }
  }

  if (loading) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-8 text-center text-gray-400 text-sm">
        Loading files...
      </div>
    )
  }

  if (!files.length) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-8 text-center">
        <p className="text-gray-400 text-sm">No files in this folder yet.</p>
        <p className="text-gray-300 text-xs mt-1">Upload a document above to get started.</p>
      </div>
    )
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      <div className="px-4 py-3 border-b border-gray-100 flex justify-between items-center">
        <h3 className="text-sm font-medium text-gray-700">Files in Google Drive</h3>
        <span className="text-xs text-gray-400">{files.length} files</span>
      </div>
      <table className="w-full text-sm">
        <thead className="bg-gray-50 border-b border-gray-100">
          <tr>
            <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Name</th>
            <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Modified</th>
            <th className="text-left px-4 py-2.5 text-xs font-medium text-gray-500">Type</th>
            <th className="px-4 py-2.5"></th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-50">
          {files.map(file => (
            <tr key={file.id} className="hover:bg-gray-50 transition-colors">
              <td className="px-4 py-3">
                <a
                  href={file.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-blue-600 hover:underline font-medium truncate max-w-xs block"
                  title={file.name}
                >
                  {file.name}
                </a>
              </td>
              <td className="px-4 py-3 text-gray-500">
                {file.modified ? new Date(file.modified).toLocaleDateString() : '—'}
              </td>
              <td className="px-4 py-3">
                {file.supported ? (
                  <span className="bg-green-50 text-green-700 text-xs px-2 py-0.5 rounded-full">supported</span>
                ) : (
                  <span className="bg-gray-100 text-gray-400 text-xs px-2 py-0.5 rounded-full">skipped</span>
                )}
              </td>
              <td className="px-4 py-3 text-right">
                <button
                  onClick={() => handleDelete(file)}
                  disabled={deletingId === file.id}
                  className="text-red-400 hover:text-red-600 text-xs px-2 py-1 rounded hover:bg-red-50 transition disabled:opacity-40"
                >
                  {deletingId === file.id ? 'Deleting...' : 'Delete'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
