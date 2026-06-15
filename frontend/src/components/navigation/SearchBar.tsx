import { useState, useEffect, useRef } from 'react'
import { useSearchParams } from 'react-router-dom'
import './SearchBar.css'

export default function SearchBar() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [value, setValue] = useState(searchParams.get('search') || '')
  const timerRef = useRef<ReturnType<typeof setTimeout>>()

  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current)
    timerRef.current = setTimeout(() => {
      const params = new URLSearchParams(searchParams)
      if (value) params.set('search', value)
      else params.delete('search')
      params.delete('page') // Reset page on search
      setSearchParams(params)
    }, 300)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [value]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="search-bar">
      <span className="search-icon">&#x1F50D;</span>
      <input
        type="text"
        value={value}
        onChange={e => setValue(e.target.value)}
        placeholder="Buscar noticias..."
        aria-label="Buscar noticias"
      />
      {value && (
        <button className="search-clear" onClick={() => setValue('')} aria-label="Limpiar búsqueda">
          &#x2715;
        </button>
      )}
    </div>
  )
}
