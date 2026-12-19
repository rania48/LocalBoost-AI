import L from 'leaflet'
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, Circle } from 'react-leaflet'

const CAT_COLORS = {
  enseignement: '#2563eb', bureaux: '#7c3aed', hotels: '#db2777', sport: '#059669', transport: '#d97706',
  tourisme: '#0891b2', sante: '#dc2626', commerces: '#65a30d',
}
export const CAT_LABELS = {
  enseignement: 'Enseignement', bureaux: 'Bureaux', hotels: 'Hôtels', sport: 'Sport', transport: 'Transport',
  tourisme: 'Tourisme', sante: 'Santé', commerces: 'Commerces',
}

const homeIcon = L.divIcon({ className: 'home-pin', html: '<span>★</span>', iconSize: [30, 30], iconAnchor: [15, 15] })
const compIcon = L.divIcon({ className: 'comp-pin', html: '<span>C</span>', iconSize: [22, 22], iconAnchor: [11, 11] })

export default function MapView({ center, name, places = [], competitors = [] }) {
  if (!center?.lat) return <div className="map-empty">Commerce non géolocalisé : carte indisponible.</div>
  return (
    <div className="map-wrap">
      <MapContainer center={[center.lat, center.lon]} zoom={15} scrollWheelZoom={false} className="map">
        <TileLayer attribution='&copy; contributeurs <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
        <Circle center={[center.lat, center.lon]} radius={1000} pathOptions={{ color: '#1F6F5B', weight: 1, fillOpacity: 0.04 }} />
        <Marker position={[center.lat, center.lon]} icon={homeIcon}><Popup><b>{name}</b><br />Votre commerce</Popup></Marker>
        {places.map((p, i) => (
          <CircleMarker key={`p${i}`} center={[p.lat, p.lon]} radius={6} pathOptions={{ color: CAT_COLORS[p.category] || '#555', fillOpacity: 0.8, weight: 1 }}>
            <Popup><b>{p.name}</b><br />{CAT_LABELS[p.category] || p.category} · {p.distance_m} m</Popup>
          </CircleMarker>
        ))}
        {competitors.map((c, i) => (
          <Marker key={`c${i}`} position={[c.lat, c.lon]} icon={compIcon}><Popup><b>{c.name}</b><br />Concurrent · {c.distance_m} m</Popup></Marker>
        ))}
      </MapContainer>
      <div className="legend">
        <span><i className="dot dot-home" /> Votre commerce</span>
        <span><i className="dot dot-comp" /> Concurrents</span>
        {Object.entries(CAT_LABELS).map(([k, v]) => <span key={k}><i className="dot" style={{ background: CAT_COLORS[k] }} /> {v}</span>)}
      </div>
    </div>
  )
}
