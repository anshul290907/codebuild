import { useEffect, useRef, useState } from 'react'
import Globe from 'react-globe.gl'
import { useNavigate } from 'react-router-dom'

type GlobeLabel = { name: string; detail: string; lat: number; lng: number; color: string }

const labels: GlobeLabel[] = [
  { name: 'Assam', detail: 'SOUTH ASIA', lat: 26.2, lng: 91.7, color: '#79c77a' },
  { name: 'Arabian Sea', detail: 'NORTH INDIAN OCEAN', lat: 17.2, lng: 65.5, color: '#9bcf81' },
  { name: 'Himalaya', detail: 'HIGH MOUNTAIN ASIA', lat: 30.1, lng: 79.2, color: '#d8ad5a' },
]

export default function InteractiveGlobe() {
  const navigate = useNavigate()
  const globe = useRef<any>(null)
  const host = useRef<HTMLDivElement>(null)
  const [size, setSize] = useState(420)

  useEffect(() => {
    const node = host.current
    if (!node) return
    const resize = () => setSize(Math.max(280, Math.min(node.clientWidth, node.clientHeight, 540)))
    const observer = new ResizeObserver(resize)
    observer.observe(node)
    resize()
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const controls = globe.current?.controls?.()
    if (!controls) return
    controls.autoRotate = true
    controls.autoRotateSpeed = 0.34
    controls.enablePan = false
    controls.minDistance = 170
    controls.maxDistance = 360
  }, [size])

  return <div className="earth-scene globe-scene" ref={host} aria-label="Interactive 3D Earth globe. Drag to rotate and scroll to zoom.">
    <div className="globe-orbit orbit-one" /><div className="globe-orbit orbit-two" /><div className="globe-orbit orbit-three" />
    <Globe
      ref={globe}
      width={size}
      height={size}
      backgroundColor="rgba(0,0,0,0)"
      globeImageUrl="https://unpkg.com/three-globe/example/img/earth-blue-marble.jpg"
      bumpImageUrl="https://unpkg.com/three-globe/example/img/earth-topology.png"
      showAtmosphere
      atmosphereColor="#83c982"
      atmosphereAltitude={0.16}
      enablePointerInteraction
      htmlElementsData={labels}
      htmlLat={(d: object) => (d as GlobeLabel).lat}
      htmlLng={(d: object) => (d as GlobeLabel).lng}
      htmlElement={(d: object) => {
        const item = d as GlobeLabel
        const el = document.createElement('div')
        el.className = 'globe-location-label'
        el.innerHTML = `<span style="--label-color:${item.color}"></span><b>${item.name}</b><small>${item.detail} · OPEN MAP</small>`
        el.style.pointerEvents = 'auto'
        el.style.cursor = 'pointer'
        el.title = `Explore ${item.name} on the map`
        el.onclick = () => navigate('/dashboard', { state: { selectedLocation: {
          name: item.name,
          category: 'Place selected',
          date: '—',
          status: 'Ready for analysis',
          source: 'Globe selection',
          summary: 'Place selected. Connect observation data to view satellite scenes and environmental analysis for this area.',
          coordinates: [item.lng, item.lat],
          color: item.color,
        } } })
        return el
      }}
      htmlAltitude={0.025}
      htmlTransitionDuration={250}
    />
    <div className="globe-satellite"><span>✦</span></div>
    <div className="globe-readout"><small>ORBITAL OBSERVATION</small><b>Earth, in focus.</b><span><i /> DRAG TO EXPLORE</span></div>
  </div>
}
