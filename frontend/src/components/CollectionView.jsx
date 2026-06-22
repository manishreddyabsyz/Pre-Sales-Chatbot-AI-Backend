import { useState, useEffect } from 'react'
import UploadZone from './UploadZone'
import FileTable from './FileTable'
import { fetchFiles, reindexCollection } from '../api'

export default function CollectionView({ collection, onRefresh }) {
  const [files, setFiles] = useState([])
  const [loadingFiles, setLoadingFiles] = useState(true)
  const [reindexing, setReindexing] = useState(false)
  const [toast, setToast] = useState(null)

  const isRunning = collection.indexing?.status === 'running'
  const { progress, total } = collection.indexing || {}

  const loadFiles = async () => {
    setLoadingFiles(true)
    try {
      const data = await fetchFiles(collection.slug)
      setFiles(data)
    } catch (e) {
      showToast(e.message, 'error')
    } finally {
      setLoadingFiles(false)
    }
  }

  useEffect(() => { loadFiles() }, [collection.slug])

  const showToast = (msg, type = 'success') => {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 3500)
  }

  const handleReindex = async () => {
    setReindexing(true)
    try {
      const res = await reindexCollection(collection.slug)
      showToast(res.message)
      onRefresh()
    } catch (e) {
      showToast(e.message, 'error')
    } finally {
      setReindexing(false)
    }
  }

  const handleUploaded = () => {
    showToast('File uploaded and indexing started')
    loadFiles()
    onRefresh()
  }

  const handleDeleted = (fileId) => {
    setFiles(f => f.filter(x => x.id !== fileId))
    showToast('File deleted')
  }

  const supported = files.filter(f => f.supported)

  return (
    <div className="max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h2 className="text-2xl font-semibold text-gray-900">{collection.label}</h2>
          <p className="text-sm text-gray-500 mt-1">
            {collection.qdrant_collection} · {collection.vectors_count?.toLocaleString()} vectors
          </p>
        </div>
        <button
          onClick={handleReindex}
          disabled={reindexing || isRunning}
          className="flex items-center gap-2 px-4 py-2 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 transition"
        >
          <span>{isRunning ? '⟳' : '↺'}</span>
          {isRunning ? `Indexing ${progress}/${total}` : 'Reindex all'}
        </button>
      </div>

      {/* Stats bar */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        <StatCard label="Total files" value={files.length} />
        <StatCard label="Supported docs" value={supported.length} />
        <StatCard label="Vectors stored" value={collection.vectors_count?.toLocaleString() ?? '—'} />
      </div>

      {/* Indexing progress bar */}
      {isRunning && total > 0 && (
        <div className="mb-5 bg-white border border-yellow-200 rounded-lg p-4">
          <div className="flex justify-between text-sm text-yellow-700 mb-2">
            <span>Indexing in progress...</span>
            <span>{progress} / {total}</span>
          </div>
          <div className="w-full bg-yellow-100 rounded-full h-2">
            <div
              className="bg-yellow-400 h-2 rounded-full transition-all"
              style={{ width: `${(progress / total) * 100}%` }}
            />
          </div>
        </div>
      )}

      {/* Upload */}
      <div className="mb-6">
        <UploadZone slug={collection.slug} onUploaded={handleUploaded} onError={msg => showToast(msg, 'error')} />
      </div>

      {/* File list */}
      <FileTable
        files={files}
        loading={loadingFiles}
        slug={collection.slug}
        onDeleted={handleDeleted}
        onError={msg => showToast(msg, 'error')}
      />

      {/* Toast */}
      {toast && (
        <div className={`fixed bottom-6 right-6 px-4 py-3 rounded-lg shadow-lg text-sm font-medium text-white transition-all ${
          toast.type === 'error' ? 'bg-red-500' : 'bg-green-500'
        }`}>
          {toast.msg}
        </div>
      )}
    </div>
  )
}

function StatCard({ label, value }) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <p className="text-xs text-gray-500 mb-1">{label}</p>
      <p className="text-2xl font-semibold text-gray-900">{value}</p>
    </div>
  )
}
