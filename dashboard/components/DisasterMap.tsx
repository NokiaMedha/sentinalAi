'use client';

import { useMemo } from 'react';
import { MapContainer, TileLayer, Circle, Marker, Popup, Tooltip, LayersControl, LayerGroup } from 'react-leaflet';
import L from 'leaflet';

export type FloodZone = {
  id: string;
  name: string;
  risk: 'Extreme' | 'High' | 'Medium';
  coordinates: [number, number][];
};

export type EmergencyLocation = {
  id: string;
  label: string;
  description: string;
  priority: 'Critical' | 'High' | 'Medium' | 'Low';
  peopleCount: number;
  position: [number, number];
};

export type ShelterLocation = {
  name: string;
  location: string;
  capacityAvailable: number;
  position: [number, number];
};

export type HospitalLocation = {
  name: string;
  statusText: string;
  availability: 'High' | 'Medium' | 'Low';
  position: [number, number];
};

const getFloodColor = (risk: FloodZone['risk']) => {
  switch (risk) {
    case 'Extreme':
      return 'rgba(255, 88, 88, 0.35)';
    case 'High':
      return 'rgba(255, 170, 61, 0.3)';
    default:
      return 'rgba(77, 179, 255, 0.28)';
  }
};

const IconFactory = (color: string) =>
  new L.DivIcon({
    html: `<span style="display:inline-block;width:18px;height:18px;border-radius:50%;background:${color};border:3px solid #fff;box-shadow:0 0 0 2px rgba(15,23,42,.3);"></span>`,
    className: 'custom-marker-icon',
  });

const emergencyIcon = IconFactory('#ff5566');
const shelterIcon = IconFactory('#4ddaa5');
const hospitalIcon = IconFactory('#6b8cff');

export default function DisasterMap({
  center = [29.75, -95.37],
  floodZones,
  emergencies,
  shelters,
  hospitals,
}: {
  center?: [number, number];
  floodZones: FloodZone[];
  emergencies: EmergencyLocation[];
  shelters: ShelterLocation[];
  hospitals: HospitalLocation[];
}) {
  const bounds = useMemo(() => {
    const allPoints: [number, number][] = [center];
    floodZones.forEach((zone) => allPoints.push(...zone.coordinates));
    emergencies.forEach((item) => allPoints.push(item.position));
    shelters.forEach((item) => allPoints.push(item.position));
    hospitals.forEach((item) => allPoints.push(item.position));
    return L.latLngBounds(allPoints.map(([lat, lon]) => [lat, lon]));
  }, [center, floodZones, emergencies, shelters, hospitals]);

  return (
    <div className="h-full rounded-[1.5rem] border border-white/10 bg-slate-950/80 shadow-inner">
      <MapContainer
        center={center}
        zoom={12}
        scrollWheelZoom={false}
        className="h-full w-full rounded-[1.5rem]"
        whenCreated={(map) => map.fitBounds(bounds.pad(0.15))}
      >
        <TileLayer
          attribution='&copy; OpenStreetMap contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <LayersControl position="topright">
          <LayersControl.Overlay checked name="Flood Zones">
            <LayerGroup>
              {floodZones.map((zone) => (
                <Circle
                  key={zone.id}
                  center={zone.coordinates[0]}
                  radius={1800}
                  pathOptions={{
                    color: getFloodColor(zone.risk),
                    fillColor: getFloodColor(zone.risk),
                    fillOpacity: 0.18,
                    weight: 2,
                  }}
                >
                  <Tooltip direction="top" offset={[0, -12]} opacity={0.95}>
                    <span>{zone.name} ({zone.risk})</span>
                  </Tooltip>
                </Circle>
              ))}
            </LayerGroup>
          </LayersControl.Overlay>
          <LayersControl.Overlay checked name="Emergency Locations">
            <LayerGroup>
              {emergencies.map((item) => (
                <Marker key={item.id} position={item.position} icon={emergencyIcon}>
                  <Popup>
                    <div className="space-y-2">
                      <strong>{item.label}</strong>
                      <p>{item.description}</p>
                      <p className="text-sm text-slate-600">Priority: {item.priority}</p>
                      <p className="text-sm text-slate-600">People: {item.peopleCount}</p>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </LayerGroup>
          </LayersControl.Overlay>
          <LayersControl.Overlay checked name="Shelters">
            <LayerGroup>
              {shelters.map((shelter) => (
                <Marker key={shelter.name} position={shelter.position} icon={shelterIcon}>
                  <Popup>
                    <div className="space-y-2">
                      <strong>{shelter.name}</strong>
                      <p>{shelter.location}</p>
                      <p className="text-sm text-slate-600">Capacity available: {shelter.capacityAvailable}%</p>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </LayerGroup>
          </LayersControl.Overlay>
          <LayersControl.Overlay checked name="Hospitals">
            <LayerGroup>
              {hospitals.map((hospital) => (
                <Marker key={hospital.name} position={hospital.position} icon={hospitalIcon}>
                  <Popup>
                    <div className="space-y-2">
                      <strong>{hospital.name}</strong>
                      <p>{hospital.statusText}</p>
                      <p className="text-sm text-slate-600">Availability: {hospital.availability}</p>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </LayerGroup>
          </LayersControl.Overlay>
        </LayersControl>
      </MapContainer>
    </div>
  );
}
