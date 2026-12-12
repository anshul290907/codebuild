import { useEffect, useRef, useState, type FormEvent } from 'react'
import maplibregl, { type Map as MapLibreMap, type Marker } from 'maplibre-gl'
import { Maximize2, Minus, Plus, RotateCcw, Search, X } from 'lucide-react'

export type LocationData = { name: string; category: string; date: string; status: string; source: string; summary: string; coordinates: [number, number]; color: string }
export const monitoringLocations: LocationData[] = []

const esri = (labels = false) => ({
  version: 8,
  sources: {
    esri: {
      type: 'raster',
      tiles: [`https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}`],
      tileSize: 256,
      attribution: 'Tiles © Esri — Source: Esri, Maxar, Earthstar Geographics, and the GIS User Community',
    },
    ...(labels ? { reference: { type: 'raster', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, attribution: 'Labels © Esri' } } : {}),
  },
  layers: [
    { id: 'satellite', type: 'raster', source: 'esri', minzoom: 0, maxzoom: 19 },
    ...(labels ? [{ id: 'place-labels', type: 'raster', source: 'reference', minzoom: 0, maxzoom: 19 }] : []),
  ],
})

export default function GeoMap({ locations, selected, onSelect }: { locations: LocationData[]; selected: LocationData | null; onSelect: (loc: LocationData) => void }) {
  const container = useRef<HTMLDivElement>(null)
  const map = useRef<MapLibreMap | null>(null)
  const markers = useRef<{ marker: Marker; location: LocationData }[]>([])
  const selectionMarker = useRef<Marker | null>(null)
  const [style, setStyle] = useState('Satellite')
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<{ name: string; coordinates: [number, number] }[]>([])
  const [searching, setSearching] = useState(false)
  const [searchError, setSearchError] = useState('')

  const selectPoint = (name: string, coordinates: [number, number]) => {
    if (!map.current) return
    selectionMarker.current?.remove()
    const marker = document.createElement('div')
    marker.className = 'map-marker map-selected-marker'
    marker.setAttribute('aria-label', `Selected location: ${name}`)
    marker.innerHTML = '<span></span>'
    selectionMarker.current = new maplibregl.Marker({ element: marker, anchor: 'center' }).setLngLat(coordinates).addTo(map.current)
    map.current.flyTo({ center: coordinates, zoom: Math.max(map.current.getZoom(), 6), duration: 800 })
    onSelect({
      name,
      category: 'Location selected',
      date: '—',
      status: 'Ready for analysis',
      source: 'Map selection',
      summary: 'Location selected. Connect observation data to view satellite scenes and environmental analysis for this area.',
      coordinates,
      color: '#5a9a74',
    })
    setResults([])
  }

  const searchPlace = async (event: FormEvent) => {
    event.preventDefault()
    const value = query.trim()
    if (!value) return
    setSearching(true)
    setSearchError('')
    try {
      const response = await fetch(`https://photon.komoot.io/api/?q=${encodeURIComponent(value)}&limit=5`)
      if (!response.ok) throw new Error('Search service unavailable')
      const data = await response.json()
      const found = (data.features ?? []).map((feature: any) => ({
        name: [feature.properties?.name, feature.properties?.city, feature.properties?.country].filter(Boolean).filter((v: string, i: number, a: string[]) => a.indexOf(v) === i).join(', '),
        coordinates: feature.geometry.coordinates as [number, number],
      })).filter((place: { name: string }) => place.name)
      setResults(found)
      if (!found.length) setSearchError('No matching places found.')
    } catch {
      setSearchError('Place search is temporarily unavailable.')
    } finally {
      setSearching(false)
    }
  }
  useEffect(() => {
    if (!container.current || map.current) return
    const m = new maplibregl.Map({ container: container.current, style: esri() as any, center: [83.1, 23.5], zoom: 3.45, minZoom: 2, maxZoom: 12, pitch: 0, attributionControl: false })
    m.addControl(new maplibregl.AttributionControl({ compact: true }), 'bottom-right')
    map.current = m
    m.on('load', () => m.resize())
    m.on('click', e => selectPoint('Selected map location', [e.lngLat.lng, e.lngLat.lat]))
    return () => { markers.current.forEach(m => m.marker.remove()); selectionMarker.current?.remove(); m.remove(); map.current = null }
  }, [])
  useEffect(() => {
    if (!map.current) return
    markers.current.forEach(m => m.marker.remove())
    markers.current = locations.map(loc => {
      const el = document.createElement('button')
      el.className = 'map-marker'
      el.style.setProperty('--marker-color', loc.color)
      el.title = loc.name
      el.setAttribute('aria-label', `${loc.name}: ${loc.category}`)
      el.innerHTML = '<span></span>'
      el.onclick = () => onSelect(loc)
      const marker = new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat(loc.coordinates).addTo(map.current!)
      return { marker, location: loc }
    })
  }, [locations, onSelect])
  useEffect(() => {
    if (selected && map.current) map.current.flyTo({ center: selected.coordinates, zoom: Math.max(map.current.getZoom(), 4.4), duration: 700 })
  }, [selected])
  const changeStyle = (next: string) => {
    setStyle(next)
    if (next === 'Satellite' || next === 'Satellite + Labels') map.current?.setStyle(esri(next === 'Satellite + Labels') as any)
    else map.current?.setStyle(next === 'Terrain'
      ? 'https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json'
      : 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json')
  }
  return <div className="map-wrap"><div ref={container} className="map-canvas" />
    <form className="map-search" onSubmit={searchPlace}><Search size={14} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Search a place…" aria-label="Search a place" />{query && <button type="button" aria-label="Clear search" onClick={() => { setQuery(''); setResults([]); setSearchError('') }}><X size={13} /></button>}<button className="map-search-submit" type="submit" disabled={searching} aria-label="Submit place search">{searching ? '…' : 'Go'}</button>
      {(results.length > 0 || searchError) && <div className="map-search-results">{searchError && <p>{searchError}</p>}{results.map((place, index) => <button type="button" key={`${place.name}-${index}`} onClick={() => { selectPoint(place.name, place.coordinates); setQuery(place.name) }}>{place.name}</button>)}</div>}
    </form>
    <div className="map-style-control">{['Satellite', 'Satellite + Labels', 'Streets', 'Terrain'].map(s => <button onClick={() => changeStyle(s)} className={style === s ? 'active' : ''} key={s}>{s}</button>)}</div><div className="map-zoom"><button onClick={() => map.current?.zoomIn()} aria-label="Zoom in"><Plus size={15} /></button><button onClick={() => map.current?.zoomOut()} aria-label="Zoom out"><Minus size={15} /></button><button onClick={() => map.current?.resetNorth()} aria-label="Reset rotation"><RotateCcw size={14} /></button></div><button className="map-fullscreen" aria-label="Toggle fullscreen" onClick={() => { const el = container.current?.parentElement; if (!document.fullscreenElement) el?.requestFullscreen?.(); else document.exitFullscreen?.() }}><Maximize2 size={15} /></button></div>
}
