import { useEffect, useMemo, useState } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { Activity, Anchor, ArrowDownRight, ArrowLeft, ArrowRight, ArrowUpRight, BarChart3, Bell, BookOpen, Check, ChevronDown, ChevronRight, CircleHelp, Compass, Crosshair, Download, Earth, ExternalLink, Eye, Filter, Globe2, Layers, LifeBuoy, Menu, Mountain, Radio, Search, Settings2, ShieldCheck, SlidersHorizontal, Waves, X } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { motion } from 'framer-motion'
import { apiConfigured, apiRequest } from './services/api'
import GeoMap, { monitoringLocations, type LocationData } from './components/GeoMap'
import InteractiveGlobe from './components/InteractiveGlobe'

const navItems = [
  { label: 'Overview', to: '/dashboard', icon: BarChart3 },
  { label: 'Disaster monitoring', to: '/disasters', icon: Activity },
  { label: 'Marine intelligence', to: '/marine', icon: Waves },
  { label: 'Satellite explorer', to: '/satellites', icon: Radio },
  { label: 'Historical analysis', to: '/history', icon: Compass },
]

function Logo({ compact = false }: { compact?: boolean }) {
  return <Link className="brand" to="/"><span className="brand-mark"><Earth size={21} /><span className="brand-pulse" /></span>{!compact && <span>Geo<span>Pulse</span></span>}</Link>
}

export default function App() {
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const isLanding = location.pathname === '/'
  return <div className={`app-shell ${isLanding ? 'landing-shell' : ''}`}>
    {!isLanding && <aside className={`sidebar ${menuOpen ? 'open' : ''}`}>
      <div className="side-top"><Logo /><button className="icon-btn mobile-close" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={18} /></button></div>
      <div className="workspace"><div className="workspace-icon"><Globe2 size={16} /></div><div><b>Earth intelligence</b><small>Global workspace</small></div><ChevronDown size={15} /></div>
      <p className="nav-caption">WORKSPACE</p>
      <nav className="side-nav">{navItems.map(item => <NavLink key={item.to} to={item.to} onClick={() => setMenuOpen(false)} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><item.icon size={17} /><span>{item.label}</span>{item.to === '/disasters' && <i className="nav-dot" />}</NavLink>)}</nav>
      <p className="nav-caption">LEARN</p><NavLink to="/about" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}><BookOpen size={17} /><span>About GeoPulse</span></NavLink>
      <div className="side-bottom"><div className="system-status"><span className="pulse-dot" /><div><b>Earth intelligence</b><small>Workspace</small></div><ChevronRight size={14} /></div><div className="profile"><div className="avatar">GP</div><div><b>GeoPulse Explorer</b><small>Research workspace</small></div><Settings2 size={17} /></div></div>
    </aside>}
    <div className="main-column">
      <header className={`topbar ${isLanding ? 'topbar-landing' : ''}`}>
        {!isLanding && <button className="icon-btn mobile-menu" aria-label="Open menu" onClick={() => setMenuOpen(true)}><Menu size={20} /></button>}
        {isLanding && <Logo />}
        {!isLanding && <div className="crumb"><span>Workspace</span><ChevronRight size={13} /><b>{navItems.find(n => n.to === location.pathname)?.label ?? 'About GeoPulse'}</b></div>}
        <div className="top-actions"><button className="icon-btn" aria-label="Notifications"><Bell size={17} /></button>{isLanding ? <Link className="button button-small" to="/dashboard">Open dashboard <ArrowUpRight size={15} /></Link> : <div className="avatar avatar-small">GP</div>}</div>
      </header>
      {menuOpen && <button className="mobile-scrim" onClick={() => setMenuOpen(false)} aria-label="Close navigation" />}
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/disasters" element={<Disasters />} />
        <Route path="/marine" element={<Marine />} />
        <Route path="/satellites" element={<Satellites />} />
        <Route path="/history" element={<History />} />
        <Route path="/about" element={<About />} />
        <Route path="*" element={<Dashboard />} />
      </Routes>
      <footer className="site-footer"><span>© 2026 GeoPulse Earth Intelligence</span><a href="https://www.esri.com/en-us/arcgis/products/arcgis-living-atlas/overview" target="_blank" rel="noreferrer">Imagery attribution <ExternalLink size={12} /></a></footer>
    </div>
  </div>
}

function PageHeading({ eyebrow, title, children, action }: { eyebrow?: string; title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return <div className="page-heading"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h1>{title}</h1>{children && <p className="heading-copy">{children}</p>}</div>{action}</div>
}

function Landing() {
  const capabilities = [
    { icon: Activity, title: 'Flood detection', copy: 'Map changing surface-water extent with radar observations.', color: 'mint' },
    { icon: Mountain, title: 'Ground movement', copy: 'Investigate terrain change with repeat satellite passes.', color: 'blue' },
    { icon: Waves, title: 'Marine intelligence', copy: 'Explore ocean temperature and productivity patterns.', color: 'cyan' },
    { icon: WindIcon, title: 'Cyclone monitoring', copy: 'Bring coastal observations and weather context together.', color: 'amber' },
    { icon: Layers, title: 'Desert monitoring', copy: 'Track shifting dunes and land-surface change over time.', color: 'orange' },
    { icon: Globe2, title: 'Glacier monitoring', copy: 'Observe glacier boundaries and high-altitude water bodies.', color: 'blue' },
  ]
  const stages = [
    ['01', 'Observe', 'Collect repeat satellite observations across land and sea.', 'Orbiting instruments record radar, optical, thermal and ocean-colour signals.'],
    ['02', 'Process', 'Prepare consistent, analysis-ready geospatial data.', 'Observations are aligned, quality-checked and transformed into comparable layers.'],
    ['03', 'Detect', 'Identify patterns and changes worth investigating.', 'Change detection and machine-learning methods surface signals for expert review.'],
    ['04', 'Understand', 'Turn the evidence into useful Earth intelligence.', 'Context, uncertainty and limitations accompany every insight and recommendation.'],
  ]
  const [stage, setStage] = useState(0)
  return <main className="landing">
    <section className="hero"><div className="hero-copy"><div className="eyebrow"><span className="pulse-dot" /> EARTH INTELLIGENCE PLATFORM</div><h1>Feel the pulse<br />of our <em>planet.</em></h1><p>Discover how our planet is changing. GeoPulse transforms satellite observations into environmental intelligence using AI, machine learning and geospatial analytics.</p><div className="hero-actions"><Link to="/dashboard" className="button">Explore intelligence <ArrowRight size={16} /></Link><a href="#how-it-works" className="button button-quiet">Discover how it works <ArrowDownRight size={16} /></a></div><div className="hero-proof"><div className="proof-icon"><Crosshair size={16} /></div><span><b>One planet. A changing picture.</b><small>Explore a connected view of Earth's systems.</small></span></div></div>
      <InteractiveGlobe />
    </section>
    <section className="landing-band"><div><span className="eyebrow">A PLANET IN MOTION</span><h2>See the signals.<br /><em>Understand the change.</em></h2></div><p>From water and land to oceans and ice, GeoPulse brings diverse satellite observations into one place to help people explore a changing Earth.</p><Link to="/dashboard" className="text-link">Open Earth intelligence <ArrowRight size={15} /></Link></section>
    <section className="capabilities section-wrap"><div className="section-title"><div><p className="eyebrow">PLANETARY SIGNALS</p><h2>Environmental intelligence,<br />from orbit to insight.</h2></div><span className="small-muted">Six ways to explore a changing planet</span></div><div className="cap-grid">{capabilities.map(c => <Link to={c.title === 'Marine intelligence' ? '/marine' : c.title === 'Ground movement' ? '/disasters' : '/disasters'} className="cap-card" key={c.title}><span className={`cap-icon ${c.color}`}><c.icon size={19} /></span><h3>{c.title}</h3><p>{c.copy}</p><span className="cap-arrow"><ArrowUpRight size={16} /></span></Link>)}</div></section>
    <section id="how-it-works" className="how-section"><div className="section-wrap how-inner"><div className="how-copy"><p className="eyebrow">FROM OBSERVATION TO UNDERSTANDING</p><h2>Four steps to a<br /><em>clearer picture.</em></h2><p className="body-copy">Environmental intelligence starts with evidence. Explore how satellite observations become a grounded view of change.</p><div className="stage-list">{stages.map((s, i) => <button key={s[0]} onClick={() => setStage(i)} className={`stage-item ${stage === i ? 'selected' : ''}`}><span>{s[0]}</span><b>{s[1]}</b><ChevronRight size={15} /></button>)}</div></div><motion.div key={stage} className="stage-visual" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}><div className="stage-index">STAGE {stages[stage][0]} / 04</div><div className="stage-art"><div className="stage-rings" /><div className="stage-earth"><Earth size={83} strokeWidth={0.75} /></div><div className="data-sweep" /><div className="stage-point point-one" /><div className="stage-point point-two" /><div className="stage-point point-three" /></div><h3>{stages[stage][1]}<span>.</span></h3><p>{stages[stage][3]}</p><div className="stage-controls"><button onClick={() => setStage((stage + 3) % 4)} aria-label="Previous stage"><ArrowLeft size={15} /></button><span>{stage + 1} <i>/</i> 4</span><button onClick={() => setStage((stage + 1) % 4)} aria-label="Next stage"><ArrowRight size={15} /></button></div></motion.div></div></section>
    <section className="landing-cta"><div className="cta-symbol"><Globe2 size={24} /><span /></div><p className="eyebrow">THE VIEW FROM ABOVE, MADE USEFUL</p><h2>Our planet is always telling a story.</h2><p>Start exploring the signals behind a changing Earth.</p><Link to="/dashboard" className="button">Enter GeoPulse <ArrowRight size={16} /></Link></section>
  </main>
}

function WindIcon({ size = 20 }: { size?: number }) { return <Activity size={size} /> }

const metricCards = [
  { title: 'Regions monitored', value: '—', sub: 'Awaiting data source', icon: Crosshair, tone: 'mint', delta: 'No connection' },
  { title: 'Analyses performed', value: '—', sub: 'Awaiting data source', icon: BarChart3, tone: 'blue', delta: 'No connection' },
  { title: 'Environmental changes', value: '—', sub: 'Awaiting data source', icon: Activity, tone: 'amber', delta: 'No connection' },
  { title: 'Observations available', value: '—', sub: 'Awaiting data source', icon: Eye, tone: 'purple', delta: 'No connection' },
]

function Dashboard() {
  const route = useLocation()
  const [filter, setFilter] = useState('All categories')
  const [selected, setSelected] = useState<LocationData | null>((route.state as { selectedLocation?: LocationData } | null)?.selectedLocation ?? null)
  useEffect(() => {
    const fromGlobe = (route.state as { selectedLocation?: LocationData } | null)?.selectedLocation
    if (fromGlobe) setSelected(fromGlobe)
  }, [route.state])
  const options = ['All categories', 'Floods', 'Landslides', 'Marine conditions', 'Cyclones', 'Sand dunes', 'Glaciers']
  const locations = useMemo(() => filter === 'All categories' ? monitoringLocations : monitoringLocations.filter(l => l.category.toLowerCase().includes(filter.replace(/s$/, '').toLowerCase()) || (filter === 'Landslides' && l.category === 'Ground movement') || (filter === 'Sand dunes' && l.category === 'Desert change') || (filter === 'Glaciers' && l.category === 'Glacier monitoring') || (filter === 'Marine conditions' && l.category === 'Marine intelligence')), [filter])
  return <main className="page-content dashboard-page">
    <PageHeading eyebrow="MONITORING WORKSPACE" title="Earth Intelligence Overview">A connected view of environmental signals from across our planet.</PageHeading>
    <div className="metrics-grid">{metricCards.map(m => <div className="metric-card" key={m.title}><div className={`metric-icon ${m.tone}`}><m.icon size={17} /></div><span className="metric-delta">{m.delta}</span><p>{m.title}</p><strong>{m.value}</strong><small>{m.sub}</small></div>)}</div>
    <div className="dashboard-grid"><section className="panel map-panel"><div className="panel-head"><div><span className="eyebrow">GEOSPATIAL VIEW</span><h2>Monitoring map</h2></div><button className="select-button"><Layers size={15} /> Satellite <ChevronDown size={14} /></button></div><div className="map-filters">{options.map(o => <button key={o} className={filter === o ? 'chosen' : ''} onClick={() => setFilter(o)}>{o}</button>)}</div><GeoMap locations={locations} selected={selected} onSelect={setSelected} /><div className="map-legend"><span><i className="legend-mint" /> Monitoring location</span><span className="map-credit">Imagery © Esri & contributors</span></div></section>
      <section className="panel location-panel"><div className="panel-head"><div><span className="eyebrow">SELECTED OBSERVATION</span><h2>{selected?.name ?? 'No observation selected'}</h2></div><button className="icon-btn" aria-label="More location options"><SlidersHorizontal size={16} /></button></div>{selected ? <><div className="location-label"><span className="status-tag">{selected.category}</span></div><dl className="detail-list"><div><dt>Observation date</dt><dd>{selected.date}</dd></div><div><dt>Analysis status</dt><dd><span className="status-dot" />{selected.status}</dd></div><div><dt>Data source</dt><dd>{selected.source}</dd></div></dl><div className="analysis-summary"><span className="eyebrow">ANALYSIS SUMMARY</span><p>{selected.summary}</p></div><Link className="button button-full" to="/disasters">View detailed analysis <ArrowRight size={15} /></Link></> : <div className="empty-selection">Connect an observation source to explore locations and analysis details.</div>}</section></div>
    <section className="panel activity-panel"><div className="panel-head"><div><span className="eyebrow">OBSERVATION HISTORY</span><h2>Environmental signals over time</h2></div><span className="time-pill">Date range <ChevronDown size={13} /></span></div><div className="chart-empty">Time-series data will appear here when an observation source is connected.</div></section>
  </main>
}

const chartData: { date: string; signals: number }[] = []

function Disasters() {
  const [tab, setTab] = useState('Floods')
  const [slider, setSlider] = useState(52)
  const [stage, setStage] = useState(0)
  const tabs = ['Floods', 'Ground movement', 'Cyclone & coast', 'Glaciers']
  const content: Record<string, { title: string; description: string; name: string; insight: string }> = {
    Floods: { title: 'Flood monitoring', description: 'Detect changes in surface-water coverage using satellite radar observations.', name: 'Assam · Brahmaputra basin', insight: 'Connect satellite observations to compare surface-water extent across selected dates.' },
    'Ground movement': { title: 'Landslide & ground movement', description: 'Monitor terrain changes and investigate possible ground displacement.', name: 'Uttarakhand · Himalayan foothills', insight: 'Surface change is not by itself evidence of a landslide. Terrain, vegetation, atmosphere and viewing geometry can affect observations.' },
    'Cyclone & coast': { title: 'Cyclone & coastal monitoring', description: 'Explore satellite observations and meteorological information associated with severe weather.', name: 'Odisha coast · Bay of Bengal', insight: 'Connect an authoritative meteorological feed for current coastal conditions and warnings.' },
    Glaciers: { title: 'Glacier monitoring', description: 'Observe changing glaciers and high-altitude water bodies.', name: 'Himalayas', insight: 'Connect repeat optical observations to assess glacier boundaries; seasonal snow and shadows affect delineation.' },
  }
  const current = content[tab]
  return <main className="page-content"><PageHeading eyebrow="NATURAL HAZARDS" title="Disaster monitoring">{current.description}</PageHeading><div className="module-tabs">{tabs.map(t => <button key={t} onClick={() => setTab(t)} className={tab === t ? 'active' : ''}>{t}</button>)}</div>
    <div className="disaster-layout"><section className="panel disaster-main"><div className="panel-head"><div><span className="eyebrow">OBSERVATION ANALYSIS</span><h2>{current.title}</h2></div><button className="select-button"><span className="status-dot" /> Source unavailable <ChevronDown size={13} /></button></div><p className="body-copy">{current.description}</p><div className="compare-frame"><div className="compare-before" style={{ clipPath: `inset(0 ${100 - slider}% 0 0)` }}><div className="terrain terrain-before"><span className="terrain-label">BEFORE · </span><div className="river river-a" /><div className="river river-b" /></div></div><div className="terrain terrain-after"><span className="terrain-label">AFTER · </span><div className="river river-a" /><div className="river river-b" /><div className="flood-zone" /></div><div className="compare-divider" style={{ left: `${slider}%` }}><span>↔</span></div><input className="compare-range" type="range" min="5" max="95" value={slider} onChange={e => setSlider(Number(e.target.value))} aria-label="Before and after comparison slider" /></div><div className="compare-caption"><span>{current.name}</span><span>Drag slider to compare</span></div><div className="insight-box"><span className="insight-icon"><Activity size={16} /></span><div><b>Analysis summary</b><p>{current.insight}</p></div></div><div className="chart-module"><div className="panel-head"><div><span className="eyebrow">OBSERVATION HISTORY</span><h3>{tab === 'Floods' ? 'Water extent index' : tab === 'Glaciers' ? 'Glacier area index' : 'Surface change index'}</h3></div><span className="meta-tag">AWAITING DATA</span></div><div className="chart-wrap chart-small"><ResponsiveContainer width="100%" height="100%"><LineChart data={chartData}><CartesianGrid stroke="#293a2c" vertical={false} /><XAxis dataKey="date" tickLine={false} axisLine={false} tick={{ fill: '#748297', fontSize: 10 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: '#748297', fontSize: 10 }} /><Tooltip contentStyle={{ background: '#17251b', border: '1px solid #314433', borderRadius: 8 }} /><Line type="monotone" dataKey="signals" stroke="#78c77a" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div></div></section>
      <aside className="panel side-info"><span className="eyebrow">EXPLORE REGION</span><h3>{current.name}</h3><label className="field-label">Monitoring location</label><select className="field-select"><option>{current.name}</option><option>Rajasthan · Thar region</option><option>Odisha coast</option></select><label className="field-label">Observation date</label><input className="field-select" type="date"  /><div className="divider" /><span className="eyebrow">DATA & METHODS</span><div className="info-line"><Layers size={15} /><span><b>Satellite layer</b><small>Sentinel-1 SAR · </small></span></div><div className="info-line"><ShieldCheck size={15} /><span><b>Analysis status</b><small>nstration · awaiting source</small></span></div><button className="button button-full" onClick={() => window.print()}><Download size={15} /> Export analysis report</button><p className="footnote">Connect an observation source to enable reports.</p></aside></div>
    {tab === 'Ground movement' && <section className="panel learning-panel"><button className="accordion-toggle" onClick={() => setStage(stage === 4 ? 0 : 4)}><span><Mountain size={17} /> How InSAR helps monitor ground movement</span><ChevronDown className={stage === 4 ? 'rotated' : ''} size={17} /></button>{stage === 4 && <p>Interferometric Synthetic Aperture Radar (InSAR) compares the phase of radar signals from repeat satellite passes to estimate surface displacement along the sensor's line of sight. Atmospheric effects, vegetation, decorrelation and geometry can limit interpretation; a signal requires expert validation and is not a confirmed landslide.</p>}</section>}
    {tab === 'Glaciers' && <section className="learning-panel gLoF"><span className="eyebrow">UNDERSTAND THE RISK</span><h3>What is a Glacial Lake Outburst Flood?</h3><p>As glaciers retreat, meltwater can collect in lakes held by ice or unstable natural dams. If a dam fails or is overtopped, water and debris may surge downstream. Satellite monitoring can help track lake extent, but it cannot alone predict a breach.</p><div className="flow-steps">{['Glacier melting', 'Lake expands', 'Dam destabilizes', 'Downstream flood'].map((s, i) => <div key={s} className={stage === i ? 'current' : ''}><button onClick={() => setStage(i)}>{i + 1}</button><span>{s}</span>{i < 3 && <ArrowRight size={15} />}</div>)}</div></section>}
    <Education stage={stage} setStage={setStage} /></main>
}

function Education({ stage, setStage }: { stage: number; setStage: (n: number) => void }) {
  const floodStages = [
    ['Heavy rainfall', 'Intense or prolonged rainfall adds water to catchments and soils.'],
    ['River overflow', 'When river discharge exceeds channel capacity, water can spill onto nearby floodplains.'],
    ['Water expands', 'Floodwater spreads across low-lying areas; radar imagery can help observe extent.'],
    ['Affected regions', 'Exposure mapping can support response, alongside ground reports and official information.'],
  ]
  return <section className="education-section"><div className="section-title"><div><p className="eyebrow">INTERACTIVE FIELD GUIDE</p><h2>Understand our changing planet.</h2></div><span className="small-muted">A learning experience · select a step</span></div><div className="education-card"><div className="education-flow">{floodStages.map((s, i) => <div key={s[0]} className={`edu-step ${stage % 4 === i ? 'active' : ''}`}><button onClick={() => setStage(i)}><span>{['☁', '⌁', '◉', '⌖'][i]}</span></button><b>{s[0]}</b>{i < 3 && <ArrowRight size={14} />}</div>)}</div><div className="education-explanation"><span className="eyebrow">STEP {String(stage % 4 + 1).padStart(2, '0')}</span><h3>{floodStages[stage % 4][0]}</h3><p>{floodStages[stage % 4][1]}</p></div></div><div className="learning-links"><button onClick={() => setStage((stage + 1) % 4)}><Mountain size={16} /><b>Landslide formation</b><span>Rainfall, slope and ground movement <ArrowRight size={13} /></span></button><button onClick={() => setStage((stage + 1) % 4)}><Waves size={16} /><b>Cyclone formation</b><span>Warm ocean, rising air and rotation <ArrowRight size={13} /></span></button><button onClick={() => setStage((stage + 1) % 4)}><Globe2 size={16} /><b>Marine ecosystem</b><span>From phytoplankton to larger fish <ArrowRight size={13} /></span></button></div></section>
}

const marinePlaces = [
  { name: 'Gujarat', temp: '—', chl: '—', note: 'Connect a marine observation source to retrieve indicators.' },
  { name: 'Maharashtra', temp: '—', chl: '—', note: 'Connect a marine observation source to retrieve indicators.' },
  { name: 'Kerala', temp: '—', chl: '—', note: 'Connect a marine observation source to retrieve indicators.' },
  { name: 'Tamil Nadu', temp: '—', chl: '—', note: 'Connect a marine observation source to retrieve indicators.' },
  { name: 'Odisha', temp: '—', chl: '—', note: 'Connect a marine observation source to retrieve indicators.' },
]

function Marine() {
  const [place, setPlace] = useState(marinePlaces[0])
  const [lesson, setLesson] = useState('Chlorophyll-a')
  return <main className="page-content"><PageHeading eyebrow="OCEAN OBSERVATION" title="Discover the ocean's hidden patterns.">Satellite-derived ocean indicators help us explore marine environments — not identify individual fish.</PageHeading>
    <div className="marine-top"><section className="panel marine-map-panel"><div className="panel-head"><div><span className="eyebrow">COASTAL OBSERVATION VIEW</span><h2>Indian Ocean coastline</h2></div><button className="select-button"><Layers size={14} /> Chlorophyll-a <ChevronDown size={13} /></button></div><div className="marine-map-graphic"><div className="ocean-grid" /><div className="coast-shape" /><div className="coast-label label-gujarat">GUJARAT</div><div className="coast-label label-maharashtra">MAHARASHTRA</div><div className="coast-label label-kerala">KERALA</div><div className="coast-label label-tamil">TAMIL NADU</div><div className="coast-label label-odisha">ODISHA</div>{marinePlaces.map((p, i) => <button key={p.name} className={`marine-pin pin-${i} ${place.name === p.name ? 'selected' : ''}`} onClick={() => setPlace(p)} aria-label={`Select ${p.name}`}><span /></button>)}<div className="map-attribution">Awaiting data coastline · </div></div><div className="marine-places">{marinePlaces.map(p => <button key={p.name} className={place.name === p.name ? 'active' : ''} onClick={() => setPlace(p)}>{p.name}</button>)}</div></section>
      <section className="panel indicator-panel"><span className="eyebrow">SELECTED COASTAL REGION</span><h2>{place.name}</h2><p className="small-muted">Marine indicators</p><div className="indicator-row"><div><span>SEA SURFACE TEMPERATURE</span><b>{place.temp}<small> °C</small></b><small>No data</small></div><div><span>CHLOROPHYLL-a</span><b>{place.chl}<small> mg/m³</small></b><small>No data</small></div></div><div className="suitability"><div><span>Potential fishing zone suitability</span><b>No data available</b></div><div className="suitability-meter"><i /></div><p>Connect ocean-colour and sea-surface-temperature products to calculate suitability.</p></div><div className="source-note"><CircleHelp size={15} />{place.note}</div></section></div>
    <section className="panel marine-process"><div><span className="eyebrow">FROM OBSERVATIONS TO CONTEXT</span><h2>Reading the ocean's signals.</h2></div><div className="process-flow">{['Satellite observations', 'SST + Chlorophyll', 'Oceanic features', 'Potential fishing zones'].map((s, i) => <div className="process-item" key={s}><span className="process-icon">{[<Radio size={18} />, <Waves size={18} />, <Activity size={18} />, <Anchor size={18} />][i]}</span><b>{s}</b><small>{['Sensors observe ocean properties', 'Indicators are interpreted together', 'Fronts and productive areas emerge', 'Areas may suit fish aggregation'][i]}</small>{i < 3 && <ArrowRight size={16} />}</div>)}</div></section>
    <section className="marine-learning"><div className="section-title"><div><p className="eyebrow">OCEAN SCIENCE, MADE CLEAR</p><h2>Explore the indicators.</h2></div></div><div className="marine-lessons">{['Chlorophyll-a', 'Sea surface temperature', 'Potential fishing zones'].map(t => <button key={t} className={lesson === t ? 'active' : ''} onClick={() => setLesson(t)}>{t}</button>)}</div><div className="lesson-detail"><span className="lesson-icon"><Waves size={19} /></span><div><h3>{lesson}</h3><p>{lesson === 'Chlorophyll-a' ? 'Chlorophyll-a is a pigment used as an indicator of phytoplankton abundance. Phytoplankton form the base of many marine food webs, and their distribution can reveal patterns of ocean productivity. Satellite estimates have limitations from clouds, water conditions and retrieval algorithms.' : lesson === 'Sea surface temperature' ? 'Sea surface temperature patterns can help reveal oceanic fronts, upwelling and other environmental features. These patterns are contextual indicators; they vary over time and do not directly indicate fish presence.' : 'Potential fishing zone approaches combine satellite-derived indicators such as sea surface temperature and chlorophyll to locate conditions where fish aggregation may be more likely. They are guidance, not a guarantee, and do not detect individual underwater fish.'}</p></div><span className="meta-tag">EDUCATIONAL</span></div></section>
    <Education stage={0} setStage={() => {}} /></main>
}

const missions = [
  { name: 'Sentinel-1', application: 'Radar & flood monitoring', sensor: 'C-band Synthetic Aperture Radar (SAR)', observes: 'Earth surface structure and change, day or night and through most cloud cover.', use: 'Flood extent mapping, surface change analysis and radar-based monitoring.', limitation: 'Radar interpretation can be affected by vegetation, roughness, geometry and decorrelation.' },
  { name: 'Sentinel-2', application: 'Land & vegetation monitoring', sensor: 'Multispectral Instrument (MSI)', observes: 'Optical reflectance across visible, near-infrared and shortwave-infrared bands.', use: 'Land cover, vegetation condition, burn scars and glacier boundary context.', limitation: 'Clouds and shadows obscure the surface; revisit and resolution vary.' },
  { name: 'Sentinel-3', application: 'Ocean colour & temperature', sensor: 'OLCI and SLSTR', observes: 'Ocean and land colour, sea/land surface temperature and related parameters.', use: 'Marine productivity and temperature context at broad spatial scales.', limitation: 'Coarse resolution and atmospheric conditions can constrain coastal interpretation.' },
  { name: 'Oceansat', application: 'Marine observations', sensor: 'Ocean Colour Monitor (OCM) and scatterometer instruments by mission', observes: 'Ocean colour and, for relevant missions, ocean surface wind information.', use: 'Marine productivity context and potential fishing zone workflows.', limitation: 'Sensor and product availability depends on mission, archive and access.' },
  { name: 'Landsat', application: 'Historical land & thermal monitoring', sensor: 'Operational Land Imager (OLI) and Thermal Infrared Sensor (TIRS)', observes: 'Long-running optical and thermal land observations.', use: 'Land cover, surface temperature and historical change comparisons.', limitation: 'Cloud cover, revisit interval and sensor changes must be considered.' },
]

function Satellites() {
  const [mission, setMission] = useState(missions[0])
  const [category, setCategory] = useState('All categories')
  return <main className="page-content"><PageHeading eyebrow="OBSERVATION CATALOGUE" title="Satellite explorer">Understand the missions behind Earth observation — and what their data can and cannot tell us.</PageHeading><div className="catalogue-toolbar"><label className="search-field"><Search size={16} /><input placeholder="Search missions or sensors" onChange={e => { const found = missions.find(m => m.name.toLowerCase().includes(e.target.value.toLowerCase())); if (found) setMission(found) }} /></label><select className="select-button" value={category} onChange={e => setCategory(e.target.value)}><option>All categories</option><option>Land monitoring</option><option>Marine monitoring</option><option>Radar</option></select><button className="select-button"><Filter size={14} /> Filters</button></div>
      <div className="mission-layout"><aside className="panel mission-list"><span className="eyebrow">MISSIONS · 05</span>{missions.map((m, i) => <button key={m.name} onClick={() => setMission(m)} className={mission.name === m.name ? 'active' : ''}><span className="mission-number">0{i + 1}</span><span><b>{m.name}</b><small>{m.application}</small></span><ChevronRight size={15} /></button>)}</aside><section className="panel mission-detail"><div className="mission-detail-head"><div className="mission-orbit"><Radio size={25} /></div><span className="meta-tag">MISSION REFERENCE</span></div><p className="eyebrow">MISSION PROFILE</p><h2>{mission.name}</h2><p className="mission-app">{mission.application}</p><div className="mission-data-grid"><div><span>RELEVANT SENSORS</span><p>{mission.sensor}</p></div><div><span>WHAT IT OBSERVES</span><p>{mission.observes}</p></div><div><span>HOW GEOPULSE USES IT</span><p>{mission.use}</p></div><div><span>LIMITATIONS</span><p>{mission.limitation}</p></div></div><div className="availability-note"><CircleHelp size={16} /><span><b>Observation availability is not confirmed</b><small>No satellite catalogue or provider has been queried. Choose mission and location to prepare a request when a data backend is connected.</small></span></div><button className="button" onClick={() => alert('Connect a satellite catalogue API to retrieve available scenes.')}>Inspect available observations <ArrowRight size={15} /></button></section></div><section className="analyst-panel"><div className="analyst-avatar"><Activity size={20} /></div><div><span className="eyebrow">GEOPULSE AI ANALYST</span><h2>Meet your GeoPulse Analyst.</h2><p>Structured analysis, grounded in observation data, with limitations and confidence clearly stated.</p></div><Link to="/dashboard" className="button button-quiet">Explore analyst view <ArrowRight size={15} /></Link></section><Analyst /></main>
}

function Analyst() {
  const [status, setStatus] = useState(apiConfigured ? 'ready' : 'offline')
  const runAnalysis = async () => {
    if (!apiConfigured) { setStatus('offline'); return }
    setStatus('loading')
    try {
      await apiRequest('/api/v1/analysis', { method: 'POST', body: JSON.stringify({ location: 'Assam', analysis_type: 'flood' }) })
      setStatus('ready')
    } catch { setStatus('error') }
  }
  return <section className="panel analyst-card"><div className="panel-head"><div><span className="eyebrow">STRUCTURED ANALYSIS PANEL</span><h2>GeoPulse Analyst</h2></div><span className={`status-tag ${status === 'error' ? 'warning-tag' : ''}`}>{status === 'loading' ? 'REQUESTING…' : status === 'error' ? 'API UNAVAILABLE' : status === 'offline' ? 'API NOT CONNECTED' : 'API CONNECTED'}</span></div><div className="analyst-grid"><div><span className="eyebrow">SELECTED LOCATION</span><b>None selected</b></div><div><span className="eyebrow">ANALYSIS TYPE</span><b>Awaiting request</b></div><div><span className="eyebrow">OBSERVATIONS</span><b>Not retrieved</b></div><div><span className="eyebrow">DETECTED CHANGES</span><b>Awaiting analysis</b></div></div><div className="analyst-explanation"><b>{status === 'offline' ? 'Connect an analysis service' : status === 'error' ? 'Backend connection failed' : status === 'loading' ? 'Requesting analysis' : 'Analysis service connected'}</b><p>{status === 'offline' ? 'Set VITE_API_BASE_URL and configure the FastAPI analysis endpoint to request structured results.' : status === 'error' ? 'The configured API could not be reached. Check VITE_API_BASE_URL and the backend service.' : status === 'loading' ? 'Waiting for a response from the configured analysis service.' : 'The analysis service is configured. Select a location and request an analysis to load results.'}</p></div><div className="analyst-foot"><span><ShieldCheck size={14} /> Confidence and data quality are reported by the backend</span><button className="button button-small" onClick={runAnalysis} disabled={status === 'offline' || status === 'loading'}>{status === 'loading' ? 'Connecting…' : 'Request analysis'} <ArrowRight size={14} /></button></div></section>
}

function History() {
  const [place, setPlace] = useState('Assam · Brahmaputra basin')
  const [module, setModule] = useState('Flood monitoring')
  const [range, setRange] = useState('Last 12 months')
  const [compare, setCompare] = useState(true)
  const rows = chartData.map((d, i) => ({ ...d, baseline: Math.max(3, d.signals - (i % 2 ? 4 : 2)) }))
  const download = () => {
    const csv = ['date,signals,baseline', ...rows.map(d => `${d.date},${d.signals},${d.baseline}`)].join('\n')
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'geopulse-history.csv'; a.click(); URL.revokeObjectURL(a.href)
  }
  return <main className="page-content"><PageHeading eyebrow="TEMPORAL INTELLIGENCE" title="Historical analysis">Compare observations across time to explore environmental change.</PageHeading><section className="panel history-filters"><div><label className="field-label">Location</label><select className="field-select" value={place} onChange={e => setPlace(e.target.value)}>{['Assam · Brahmaputra basin', 'Uttarakhand · Himalayan foothills', 'Odisha coast', 'Rajasthan · Thar region', 'Himalayas · glacier region'].map(x => <option key={x}>{x}</option>)}</select></div><div><label className="field-label">Monitoring module</label><select className="field-select" value={module} onChange={e => setModule(e.target.value)}>{['Flood monitoring', 'Ground movement', 'Marine intelligence', 'Glacier monitoring', 'Desert monitoring'].map(x => <option key={x}>{x}</option>)}</select></div><div><label className="field-label">Date range</label><select className="field-select" value={range} onChange={e => setRange(e.target.value)}>{['Last 30 days', 'Last 90 days', 'Last 12 months', 'Custom range'].map(x => <option key={x}>{x}</option>)}</select></div><button className="button" onClick={() => setCompare(!compare)}><SlidersHorizontal size={15} /> {compare ? 'Comparison on' : 'Compare'}</button></section><div className="-notice"><span className="notice-icon"><CircleHelp size={16} /></span><span><b>Observation time series</b><small>No observations are available until a satellite archive is connected.</small></span></div><section className="panel history-chart-panel"><div className="panel-head"><div><span className="eyebrow">{module.toUpperCase()} · {range.toUpperCase()}</span><h2>{place}</h2></div><button className="select-button" onClick={download} disabled={!rows.length}><Download size={14} /> Download CSV</button></div><div className="chart-wrap history-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={rows}><CartesianGrid stroke="#293a2c" vertical={false} /><XAxis dataKey="date" tickLine={false} axisLine={false} tick={{ fill: '#748297', fontSize: 11 }} /><YAxis tickLine={false} axisLine={false} tick={{ fill: '#748297', fontSize: 11 }} /><Tooltip contentStyle={{ background: '#17251b', border: '1px solid #314433', borderRadius: 8 }} /><Line name="Current period · " type="monotone" dataKey="signals" stroke="#78c77a" strokeWidth={2} dot={false} />{compare && <Line name="Comparison · " type="monotone" dataKey="baseline" stroke="#9bcf81" strokeWidth={2} strokeDasharray="5 5" dot={false} />}</LineChart></ResponsiveContainer></div><div className="chart-foot"><span><i className="legend-mint" /> Current period</span>{compare && <span><i className="legend-blue" /> Comparison period</span>}<span>No observations · not measured observations</span></div></section><div className="history-cards"><section className="panel"><span className="eyebrow">OBSERVATION COMPARISON</span><h3>Before & after</h3><p>Compare repeat observations from selected dates when imagery is connected.</p><div className="comparison-placeholder"><span><Layers size={19} /> Observation A</span><ArrowRight size={16} /><span><Layers size={19} /> Observation B</span></div><small>Imagery not connected ·  view</small></section><section className="panel"><span className="eyebrow">HISTORICAL RECORD</span><h3>Observation records</h3>{rows.slice(0, 3).map(r => <div className="history-row" key={r.date}><span className="status-dot" /><span>{r.date} · {module}</span><small>Awaiting data</small></div>)}</section></div><Analyst /></main>
}

function About() {
  return <main className="page-content"><PageHeading eyebrow="OUR MISSION" title="Earth intelligence for a changing planet.">GeoPulse makes satellite-based environmental insight easier to explore, understand and act on responsibly.</PageHeading><section className="about-hero"><div className="about-globe"><Earth size={100} strokeWidth={0.7} /><div className="about-orbit" /></div><div><span className="eyebrow">FEEL THE PULSE OF OUR PLANET.</span><h2>Turning satellite data<br />into Earth intelligence.</h2><p>Our planet is always changing. Satellite observations let us see patterns across vast distances and long periods of time. GeoPulse brings those signals together with geospatial analytics to support understanding of environmental change.</p><Link to="/dashboard" className="button">Explore the platform <ArrowRight size={15} /></Link></div></section><div className="about-values">{[['01', 'Evidence first', 'Insights should be grounded in observations and explain where the data comes from.'], ['02', 'Transparent uncertainty', 'Limitations and data quality matter as much as a detected signal.'], ['03', 'Built to investigate', 'Satellite analysis helps prioritize questions; expert and local validation remain essential.']].map(v => <div className="panel" key={v[0]}><span className="eyebrow">{v[0]} · PRINCIPLE</span><h3>{v[1]}</h3><p>{v[2]}</p></div>)}</div><section className="about-stack panel"><div><span className="eyebrow">PLATFORM FOUNDATION</span><h2>From orbital data to a clearer picture.</h2><p>Designed to connect Earth observation missions, spatial analysis and structured environmental interpretation.</p></div><div className="stack-tags">{['MapLibre GL', 'Sentinel missions', 'Geospatial analytics', 'FastAPI ready', 'AI-assisted analysis', 'Open standards'].map(t => <span key={t}>{t}</span>)}</div></section><Analyst /></main>
}
