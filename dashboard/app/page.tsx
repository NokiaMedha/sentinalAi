import type { ReactNode } from 'react';
import DisasterMap from '../components/DisasterMap';
import { EmergencyRequest, AgentDecision, ShelterStatus, HospitalStatus } from '../mock-data';

const floodZones = [
  {
    id: 'FZ-001',
    name: 'Buffalo Bayou Flood Sector',
    risk: 'High',
    coordinates: [29.7586, -95.3966],
  },
  {
    id: 'FZ-002',
    name: 'West Houston Flood Watch',
    risk: 'Medium',
    coordinates: [29.7980, -95.5231],
  },
  {
    id: 'FZ-003',
    name: 'North Loop Surge Zone',
    risk: 'Extreme',
    coordinates: [29.7902, -95.3750],
  },
];

function Badge({ label, variant }: { label: string; variant?: string }) {
  const base = 'inline-flex rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wide';
  const color = variant === 'danger'
    ? 'bg-red-500/15 text-red-300'
    : variant === 'warning'
    ? 'bg-amber-500/15 text-amber-300'
    : variant === 'success'
    ? 'bg-emerald-500/15 text-emerald-300'
    : 'bg-slate-500/10 text-slate-200';
  return <span className={`${base} ${color}`}>{label}</span>;
}

function SectionTitle({ title, description }: { title: string; description: string }) {
  return (
    <div className="mb-6 flex flex-col gap-2">
      <div className="text-xs uppercase tracking-[0.3em] text-slate-400">{title}</div>
      <h2 className="text-3xl font-semibold text-white">{description}</h2>
    </div>
  );
}

function StatPanel({ label, value, help }: { label: string; value: string; help: string }) {
  return (
    <div className="rounded-3xl border border-white/10 bg-white/5 p-5 shadow-panel backdrop-blur-xl">
      <p className="text-sm uppercase tracking-[0.25em] text-slate-400">{label}</p>
      <p className="mt-4 text-3xl font-semibold text-white">{value}</p>
      <p className="mt-3 text-sm leading-6 text-slate-300">{help}</p>
    </div>
  );
}

function Card({ children }: { children: ReactNode }) {
  return <div className="rounded-3xl border border-white/10 bg-white/5 p-6 shadow-panel">{children}</div>;
}

export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-command-surface via-[#06111A] to-[#081623] px-6 py-8 text-slate-100">
      <div className="mx-auto flex max-w-[1600px] flex-col gap-8">
        <header className="grid gap-6 rounded-[2rem] border border-white/10 bg-white/5 p-6 shadow-panel backdrop-blur-xl md:grid-cols-[1fr_auto]">
          <div>
            <p className="text-sm uppercase tracking-[0.35em] text-slate-400">SentinalAI Command Center</p>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight text-white">Disaster Response Dashboard</h1>
            <p className="mt-4 max-w-2xl text-slate-300">Monitor emergency activity, AI agent decisions, shelter capacity, hospital readiness, and safe routing in a unified command center experience.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <StatPanel label="Active Incidents" value="12" help="Emergencies currently being monitored." />
            <StatPanel label="Mission Readiness" value="98%" help="AI, shelter, and hospital networks are operating nominally." />
          </div>
        </header>

        <section className="grid gap-6 xl:grid-cols-[1.6fr_0.9fr]">
          <div className="grid gap-6">
            <Card>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Live Map</p>
                  <h3 className="mt-2 text-2xl font-semibold text-white">Regional Threat Overview</h3>
                </div>
                <Badge label="Operational" variant="success" />
              </div>
              <div className="mt-6 h-[420px] overflow-hidden rounded-[1.75rem] border border-white/10 bg-slate-900/80 p-1 shadow-inner">
                <DisasterMap
                  floodZones={floodZones}
                  emergencies={EmergencyRequest}
                  shelters={ShelterStatus}
                  hospitals={HospitalStatus}
                />
              </div>
            </Card>

            <Card>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Emergency Requests</p>
                  <h3 className="mt-2 text-2xl font-semibold text-white">Active Cases</h3>
                </div>
                <Badge label="Prioritized" />
              </div>
              <div className="mt-6 space-y-4">
                {EmergencyRequest.map((item) => (
                  <div key={item.id} className="rounded-3xl border border-white/10 bg-slate-950/80 p-5">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div>
                        <p className="text-sm font-semibold text-white">{item.location}</p>
                        <p className="mt-1 text-sm text-slate-400">{item.description}</p>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <Badge label={item.priority} variant={item.priority === 'Critical' ? 'danger' : item.priority === 'High' ? 'warning' : 'success'} />
                        <Badge label={`${item.peopleCount} people`} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <div className="grid gap-6">
            <Card>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm uppercase tracking-[0.35em] text-slate-400">AI Agent Decisions</p>
                  <h3 className="mt-2 text-2xl font-semibold text-white">Automated Response Summary</h3>
                </div>
                <Badge label="Realtime" />
              </div>
              <div className="mt-6 grid gap-4">
                {AgentDecision.map((decision) => (
                  <div key={decision.id} className="rounded-3xl border border-white/10 bg-slate-950/80 p-5">
                    <div className="flex items-center justify-between gap-4">
                      <div>
                        <p className="text-base font-semibold text-white">{decision.title}</p>
                        <p className="mt-1 text-sm text-slate-400">{decision.subtitle}</p>
                      </div>
                      <Badge label={decision.status} variant={decision.status === 'Severe' ? 'danger' : decision.status === 'Monitor' ? 'warning' : 'success'} />
                    </div>
                    <p className="mt-4 text-sm leading-6 text-slate-300">{decision.recommendation}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Status Grid</p>
                  <h3 className="mt-2 text-2xl font-semibold text-white">Shelter & Hospital Readiness</h3>
                </div>
                <Badge label="Network Stable" variant="success" />
              </div>
              <div className="mt-6 grid gap-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="rounded-3xl border border-white/10 bg-slate-950/80 p-5">
                    <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Shelter Capacity</p>
                    <div className="mt-4 space-y-3">
                      {ShelterStatus.map((shelter) => (
                        <div key={shelter.name} className="flex items-center justify-between gap-3 rounded-2xl bg-white/5 p-3">
                          <div>
                            <p className="font-medium text-white">{shelter.name}</p>
                            <p className="text-xs text-slate-400">{shelter.location}</p>
                          </div>
                          <Badge label={`${shelter.capacityAvailable}%`} variant={shelter.capacityAvailable < 30 ? 'warning' : 'success'} />
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-3xl border border-white/10 bg-slate-950/80 p-5">
                    <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Hospital Readiness</p>
                    <div className="mt-4 space-y-3">
                      {HospitalStatus.map((hospital) => (
                        <div key={hospital.name} className="flex items-center justify-between gap-3 rounded-2xl bg-white/5 p-3">
                          <div>
                            <p className="font-medium text-white">{hospital.name}</p>
                            <p className="text-xs text-slate-400">{hospital.statusText}</p>
                          </div>
                          <Badge label={`${hospital.availability}`} variant={hospital.availability === 'High' ? 'success' : hospital.availability === 'Medium' ? undefined : 'warning'} />
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
                <div className="rounded-3xl border border-white/10 bg-slate-950/80 p-5">
                  <p className="text-sm uppercase tracking-[0.35em] text-slate-400">Command Metrics</p>
                  <div className="mt-5 grid gap-4 sm:grid-cols-3">
                    <div className="rounded-3xl bg-slate-900/70 p-4 text-center">
                      <p className="text-sm uppercase tracking-[0.25em] text-slate-400">Rescues</p>
                      <p className="mt-3 text-3xl font-semibold text-white">7</p>
                    </div>
                    <div className="rounded-3xl bg-slate-900/70 p-4 text-center">
                      <p className="text-sm uppercase tracking-[0.25em] text-slate-400">Evacuations</p>
                      <p className="mt-3 text-3xl font-semibold text-white">34</p>
                    </div>
                    <div className="rounded-3xl bg-slate-900/70 p-4 text-center">
                      <p className="text-sm uppercase tracking-[0.25em] text-slate-400">Shelter Rate</p>
                      <p className="mt-3 text-3xl font-semibold text-white">86%</p>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </div>
        </section>
      </div>
    </main>
  );
}
