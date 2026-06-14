import asyncio
import json
import random
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import websockets
from agents.medical_agent import run_medical_agent
from agents.rescue_agent import run_rescue_agent
from agents.shelter_agent import run_shelter_agent, load_shelters
from agents.logistics_agent import run_logistics_agent

DATA_DIR = Path(__file__).resolve().parent / 'data'
HISTORY_PATH = DATA_DIR / 'simulation_history.json'
BROADCAST_PORT = 8765
BROADCAST_PATH = '/ws'

SIMULATION_HISTORY: List[Dict[str, Any]] = []
CONNECTED_CLIENTS: set = set()
HISTORY_LOCK = asyncio.Lock()

SEVERITY_OPTIONS = ['low', 'medium', 'high', 'critical']
EMERGENCY_TYPES = [
    'Flood rescue',
    'Medical evacuation',
    'Trapped civilians',
    'Roadway collapse',
    'Power outage',
]
LOCATION_TEMPLATES = [
    'Memorial Dr & Main St, Houston, TX',
    'Westheimer Rd & Shepherd Dr, Houston, TX',
    'Buffalo Bayou Park, Houston, TX',
    'Bellaire Blvd & Kirby Dr, Houston, TX',
    'North Loop West, Houston, TX',
]
HOUSTON_COORDS = [
    (29.7607, -95.3698),
    (29.7528, -95.3768),
    (29.7318, -95.4200),
    (29.7227, -95.3998),
    (29.7733, -95.3933),
]


def normalize_position(index: int) -> Dict[str, float]:
    lat, lon = HOUSTON_COORDS[index % len(HOUSTON_COORDS)]
    offset = (random.random() - 0.5) * 0.02
    return {
        'latitude': round(lat + offset, 6),
        'longitude': round(lon + offset, 6),
    }


def generate_emergency_request() -> Dict[str, Any]:
    index = random.randrange(len(LOCATION_TEMPLATES))
    position = normalize_position(index)
    severity = random.choices(SEVERITY_OPTIONS, weights=[15, 25, 35, 25], k=1)[0]
    people_count = random.randint(1, 8)
    elderly_present = random.random() < 0.35
    medical_emergency = random.random() < 0.55

    return {
        'id': f'EMR-{uuid.uuid4().hex[:8].upper()}',
        'type': random.choice(EMERGENCY_TYPES),
        'location': LOCATION_TEMPLATES[index],
        'latitude': position['latitude'],
        'longitude': position['longitude'],
        'severity': severity,
        'people_count': people_count,
        'elderly_present': elderly_present,
        'medical_emergency': medical_emergency,
        'timestamp': datetime.utcnow().isoformat() + 'Z',
    }


def build_logistics_request(request_data: Dict[str, Any], shelter_output: Dict[str, Any]) -> Dict[str, Any]:
    start_location = {
        'latitude': request_data['latitude'],
        'longitude': request_data['longitude'],
    }
    end_location = {'latitude': 29.7604, 'longitude': -95.3698}

    if shelter_output and shelter_output.get('shelter_name'):
        target = next(
            (s for s in load_shelters() if s['name'] == shelter_output['shelter_name']),
            None,
        )
        if target:
            end_location = {
                'latitude': target['location']['latitude'],
                'longitude': target['location']['longitude'],
            }

    return {
        'start_location': start_location,
        'end_location': end_location,
    }


async def save_history(entry: Dict[str, Any]) -> None:
    async with HISTORY_LOCK:
        SIMULATION_HISTORY.append(entry)
        history_json = json.dumps(SIMULATION_HISTORY, indent=2)
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_PATH.write_text(history_json, encoding='utf-8')


async def broadcast_update(message: Dict[str, Any]) -> None:
    if not CONNECTED_CLIENTS:
        return

    payload = json.dumps({'type': 'simulation_update', 'payload': message}, default=str)
    disconnected = set()

    for websocket in CONNECTED_CLIENTS:
        try:
            await websocket.send(payload)
        except Exception:
            disconnected.add(websocket)

    for websocket in disconnected:
        CONNECTED_CLIENTS.discard(websocket)


async def simulation_tick() -> Dict[str, Any]:
    request_data = generate_emergency_request()
    rescue_output = run_rescue_agent(request_data)
    medical_output = run_medical_agent(request_data)
    shelter_output = run_shelter_agent(request_data)
    logistics_output = run_logistics_request(request_data, shelter_output)
    logistics_output = run_logistics_agent(logistics_output)

    record = {
        'request': request_data,
        'rescue_agent': rescue_output,
        'medical_agent': medical_output,
        'shelter_agent': shelter_output,
        'logistics_agent': logistics_output,
        'generated_at': datetime.utcnow().isoformat() + 'Z',
    }

    await save_history(record)
    await broadcast_update(record)
    return record


async def simulation_loop(interval_seconds: int = 10) -> None:
    print(f'[Simulation] starting disaster simulation engine (interval={interval_seconds}s)')
    while True:
        try:
            record = await simulation_tick()
            print(f"[Simulation] broadcasted update for request {record['request']['id']}")
        except Exception as exc:
            print(f'[Simulation] error during tick: {exc}')
        await asyncio.sleep(interval_seconds)


async def websocket_handler(websocket: Any, path: str) -> None:
    print('[WebSocket] client connected')
    CONNECTED_CLIENTS.add(websocket)
    try:
        await websocket.send(json.dumps({'type': 'connection', 'message': 'SentinelAI simulation connected'}))
        await websocket.wait_closed()
    finally:
        CONNECTED_CLIENTS.discard(websocket)
        print('[WebSocket] client disconnected')


async def start_server() -> None:
    server = await websockets.serve(websocket_handler, '0.0.0.0', BROADCAST_PORT, ping_interval=20)
    print(f'[WebSocket] server listening on ws://0.0.0.0:{BROADCAST_PORT}{BROADCAST_PATH}')
    await server.wait_closed()


async def main(interval_seconds: int = 10) -> None:
    await asyncio.gather(start_server(), simulation_loop(interval_seconds))


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Run the SentinelAI disaster simulation engine.')
    parser.add_argument('--interval', type=int, default=10, help='Seconds between generated emergency requests')
    args = parser.parse_args()

    try:
        asyncio.run(main(args.interval))
    except KeyboardInterrupt:
        print('\n[Simulation] shutdown requested, exiting...')
