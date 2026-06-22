import { useState, useRef } from 'react'
import { uploadFile } from '../api'

const ACCEPTED = '.pdf,.doc,.docx,.ppt,.pptx,.msg'

export default function UploadZone({ slug, onUploaded, onError }) {
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadingName, setUploadingName] = useState('')
  const inputRef = useRef()

  const handle = async (file) => {
    if (!file) return
    setUploading(true)
    setUploadingName(file.name)
    try {
      await uploadFile(slug, file)
      onUploaded()
    } catch (e) {
      onError(e.message)
    } finally {
      setUploading(false)
      setUploadingName('')
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handle(file)
  }

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
      onDragLeave={() => setDragging(false)}
      onDrop={onDrop}
      onClick={() => !uploading && inputRef.current?.click()}
      className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
        dragging
          ? 'border-blue-400 bg-blue-50'
          : uploading
          ? 'border-gray-300 bg-gray-50 cursor-not-allowed'
          : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50'
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED}
        className="hidden"
        onChange={(e) => handle(e.target.files[0])}
      />

      {uploading ? (
        <div>
          <div className="text-2xl mb-2 animate-bounce">⏳</div>
          <p className="text-sm text-gray-600">Uploading <strong>{uploadingName}</strong>...</p>
          <p className="text-xs text-gray-400 mt-1">Indexing will start automatically</p>
        </div>
      ) : (
        <div>
          <div className="text-3xl mb-3">☁️</div>
          <p className="text-sm font-medium text-gray-700">
            Drag & drop a file here, or <span className="text-blue-600">click to browse</span>
          </p>
          <p className="text-xs text-gray-400 mt-1">PDF, DOCX, PPT, MSG supported</p>
        </div>
      )}
    </div>
  )
}
