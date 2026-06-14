export type EmergencyRequest = {
  id: string;
  location: string;
  description: string;
  priority: 'Critical' | 'High' | 'Medium' | 'Low';
  peopleCount: number;
  position: [number, number];
};

export type AgentDecision = {
  id: string;
  title: string;
  subtitle: string;
  recommendation: string;
  status: 'Severe' | 'Stable' | 'Monitor';
};

export type ShelterStatus = {
  name: string;
  location: string;
  capacityAvailable: number;
  position: [number, number];
};

export type HospitalStatus = {
  name: string;
  statusText: string;
  availability: 'High' | 'Medium' | 'Low';
  position: [number, number];
};

export const EmergencyRequest: EmergencyRequest[] = [
  {
    id: 'REQ-001',
    location: '1420 Memorial Dr, Houston, TX',
    description: 'Flooded basement, elderly residents trapped.',
    priority: 'Critical',
    peopleCount: 6,
    position: [29.7607, -95.3870],
  },
  {
    id: 'REQ-002',
    location: 'Westheimer Rd & Shepherd Dr',
    description: 'Roadway debris and a possible vehicle collision.',
    priority: 'High',
    peopleCount: 3,
    position: [29.7415, -95.4144],
  },
  {
    id: 'REQ-003',
    location: 'Bellaire Blvd Shelter Entrance',
    description: 'Need immediate medical triage and evacuation support.',
    priority: 'Medium',
    peopleCount: 4,
    position: [29.7132, -95.4492],
  },
];

export const AgentDecision: AgentDecision[] = [
  {
    id: 'DEC-001',
    title: 'Flood containment breach detected',
    subtitle: 'Multipoint risk near west corridor',
    recommendation: 'Deploy two rescue teams to the southwest zone and reroute ambulances along the inner bypass.',
    status: 'Severe',
  },
  {
    id: 'DEC-002',
    title: 'Medical triage hotspot identified',
    subtitle: 'Clustering of high-priority injuries',
    recommendation: 'Assign advanced life support units and prepare Houston Methodist for incoming patients.',
    status: 'Monitor',
  },
  {
    id: 'DEC-003',
    title: 'Shelter activation confirmed',
    subtitle: 'Capacity surge response active',
    recommendation: 'Keep evacuation corridors clear for rapid entry and manage capacity at all locations.',
    status: 'Stable',
  },
];

export const ShelterStatus: ShelterStatus[] = [
  {
    name: 'Metropolitan Multi-Service Center',
    location: 'Downtown Houston',
    capacityAvailable: 75,
    position: [29.7530, -95.3575],
  },
  {
    name: 'West Houston Community Shelter',
    location: 'Westchase District',
    capacityAvailable: 55,
    position: [29.8017, -95.5836],
  },
  {
    name: 'Northside Resilience Hub',
    location: 'North Loop',
    capacityAvailable: 28,
    position: [29.7868, -95.3867],
  },
];

export const HospitalStatus: HospitalStatus[] = [
  {
    name: 'Houston Methodist Hospital',
    statusText: 'Trauma unit at 70% capacity',
    availability: 'High',
    position: [29.7139, -95.3989],
  },
  {
    name: 'Ben Taub Hospital',
    statusText: 'ER overflow alert active',
    availability: 'Medium',
    position: [29.7087, -95.3995],
  },
  {
    name: 'St. Joseph Medical Center',
    statusText: 'Stabilized capacity, transfer teams ready',
    availability: 'High',
    position: [29.7440, -95.3580],
  },
];
