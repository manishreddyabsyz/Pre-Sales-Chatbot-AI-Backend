import { useState, useEffect } from 'react'
import Sidebar from './components/Sidebar'
import CollectionView from './components/CollectionView'
import { fetchCollections } from './api'

export default function App() {
  const [collections, setCollections] = useState([])
  const [activeSlug, setActiveSlug] = useState('case_studies')
  const [loading, setLoading] = useState(true)

  const loadCollections = async () => {
    try {
      const data = await fetchCollections()
      setCollections(data)
    } catch (e) {
      console.error('Failed to load collections', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadCollections()
    const interval = setInterval(loadCollections, 5000) // poll every 5s for status
    return () => clearInterval(interval)
  }, [])

  const active = collections.find(c => c.slug === activeSlug)

  return (
    <div className="flex h-screen bg-gray-50 text-gray-800">
      <Sidebar
        collections={collections}
        activeSlug={activeSlug}
        onSelect={setActiveSlug}
      />
      <main className="flex-1 overflow-y-auto p-8">
        {loading ? (
          <div className="text-gray-400 mt-20 text-center">Connecting to backend...</div>
        ) : active ? (
          <CollectionView
            key={activeSlug}
            collection={active}
            onRefresh={loadCollections}
          />
        ) : (
          <div className="text-gray-400 mt-20 text-center">Select a collection</div>
        )}
      </main>
    </div>
  )
}
