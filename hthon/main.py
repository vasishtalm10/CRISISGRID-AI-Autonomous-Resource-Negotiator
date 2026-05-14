import asyncio
import random
import json
import time
import copy
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from typing import List, Dict

app = FastAPI()
app.mount("/static", StaticFiles(directory="frontend"), name="static")

class Agent:
    def __init__(self, id: int, a_type: str, lat: float, lon: float):
        self.id = id
        self.type = a_type 
        self.lat = lat
        self.lon = lon
        self.capacity = self.get_base_capacity()
        self.base_load_factor = random.uniform(0.3, 0.5)
        self.current_load = self.capacity * self.base_load_factor
        self.threshold = self.capacity * 0.8 
        self.status = "Green"
        self.base_priority = self.get_base_priority()
        self.dependencies = []
        self.reputation = 100

    def get_base_capacity(self):
        if self.type == "Power": return 1500
        if self.type == "Hospital": return 200
        if self.type == "Fire Station": return 100
        if self.type == "Water": return 150
        if self.type == "Industrial": return 50
        return 20

    def get_base_priority(self):
        if self.type == "Hospital": return 10
        if self.type == "Fire Station": return 8
        if self.type == "Water": return 7
        if self.type == "Industrial": return 6
        return 1

class Simulation:
    def __init__(self):
        self.agents: List[Agent] = []
        self.connections: List[Dict] = []
        self.logs: List[str] = []
        self.ai_enabled = True
        self.num_agents = 50
        self.scenario_active = False
        self.disaster_type = "storm" 
        self.response_time_ms = 0
        self.failure_start_time = 0
        self.weather = "72°F - Clear skies"
        self.warning_msg = None
        self.hour = 12
        self.state_history = []
        self.tick_counter = 0
        self.explanations = []

    def generate_city(self, count: int):
        self.agents = []
        self.num_agents = count
        base_lat, base_lon = 12.9259, 77.5857 # Bengaluru South
        types = ["Hospital", "Power", "Fire Station", "Water", "Industrial"] * 2 + ["Normal"] * 20
        
        for i in range(count):
            lat = base_lat + random.uniform(-0.04, 0.04)
            lon = base_lon + random.uniform(-0.04, 0.04)
            a_type = random.choice(types)
            if i == 0: a_type = "Power"
            if i == 1: a_type = "Hospital"
            if i == 2: a_type = "Fire Station"
            if i == 3: a_type = "Industrial"
            
            self.agents.append(Agent(i, a_type, lat, lon))
            
        # Generate Hardcoded Interdependencies
        power_agents = [a for a in self.agents if a.type == "Power"]
        water_agents = [a for a in self.agents if a.type == "Water"]
        
        for a in self.agents:
            # Critical infrastructure depends on Power and Water
            if a.type in ["Hospital", "Fire Station", "Industrial"] and power_agents:
                # Find nearest power
                nearest_power = min(power_agents, key=lambda p: (p.lat-a.lat)**2 + (p.lon-a.lon)**2)
                a.dependencies.append(nearest_power.id)
            if a.type in ["Hospital", "Fire Station"] and water_agents:
                nearest_water = min(water_agents, key=lambda w: (w.lat-a.lat)**2 + (w.lon-a.lon)**2)
                a.dependencies.append(nearest_water.id)

    def get_priority_weight(self, a_type: str):
        if self.disaster_type == "fire":
            if a_type == "Fire Station": return 1.5
            if a_type == "Hospital": return 1.2
            if a_type == "Industrial": return 1.0 
            return 0.5
        elif self.disaster_type == "medical":
            if a_type == "Hospital": return 1.5
            if a_type == "Power": return 1.2
            if a_type == "Industrial": return 1.0
            return 0.5
        elif self.disaster_type == "storm":
            if a_type == "Power": return 1.5
            if a_type == "Industrial": return 1.2
            return 0.8
        elif self.disaster_type == "traffic":
            if a_type == "Industrial": return 1.5
            if a_type == "Fire Station": return 1.2
            if a_type == "Hospital": return 1.2
            return 0.5
        return 1.0

    def update_time_based_load(self):
        # Morning (6-11): rising, Afternoon (12-16): peak, Evening (17-21): med, Night (22-5): low
        multiplier = 1.0
        period = "Off-Peak"
        if 6 <= self.hour <= 11:
            multiplier = 1.2; period = "Morning Ramp-Up"
        elif 12 <= self.hour <= 16:
            multiplier = 1.5; period = "Afternoon Peak"
        elif 17 <= self.hour <= 21:
            multiplier = 1.3; period = "Evening Load"
        else:
            multiplier = 0.8; period = "Nighttime Base"
            
        for a in self.agents:
            if not self.scenario_active and a.status == "Green":
                a.current_load = a.capacity * a.base_load_factor * multiplier
                # Hospitals have high load even at night
                if a.type == "Hospital" and multiplier < 1:
                    a.current_load = a.capacity * 0.7
        return period

    def trigger_failure(self):
        self.scenario_active = True
        self.state_history = []
        self.failure_start_time = time.perf_counter()
        self.response_time_ms = 0
        self.warning_msg = f"⚠️ CRITICAL: System failure detected! {self.disaster_type.upper()} protocol engaged."
        self.logs.insert(0, f"[ALERT] {self.disaster_type.upper()} Emergency declared!")
        
        epicenter_type = "Power" if self.disaster_type == "storm" else "Hospital" if self.disaster_type == "medical" else "Fire Station" if self.disaster_type == "fire" else "Industrial"
        
        targets = [a for a in self.agents if a.type == epicenter_type]
        if targets:
            target = random.choice(targets)
            target.current_load = target.capacity * 1.5
            target.status = "Red"
        
        for a in self.agents:
            if a.status != "Red" and random.random() < 0.4:
                a.current_load += a.capacity * random.uniform(0.3, 0.7)
                if a.current_load > a.capacity:
                    a.status = "Red" if not self.ai_enabled else "Yellow"

    def predict_overload(self):
        self.scenario_active = True
        self.state_history = []
        self.failure_start_time = time.perf_counter()
        self.warning_msg = f"⚠️ EARLY WARNING: Load spikes approaching 80% due to {self.disaster_type.upper()}."
        self.logs.insert(0, "[PREDICTIVE] AI detected load spikes reaching 80% threshold. Pre-allocating!")
        for a in self.agents:
            if random.random() < 0.3:
                a.current_load = a.threshold + (a.capacity * 0.05)
                a.status = "Yellow"

    def kill_random_agent(self):
        self.scenario_active = True
        if not self.state_history: self.state_history = []
        self.failure_start_time = time.perf_counter()
        valid_agents = [a for a in self.agents if a.status == "Green"]
        if valid_agents:
            target = random.choice(valid_agents)
            target.status = "Red"
            target.current_load = target.capacity * 2
            self.logs.insert(0, f"[FAULT] Agent {target.type}_{target.id} catastrophic failure!")

    def run_contract_net(self):
        tasks = [a for a in self.agents if a.current_load > a.threshold and a.status not in ["Red", "Rogue"]]
        if not tasks: return

        for task_agent in tasks:
            urgency = (task_agent.current_load / task_agent.capacity)
            units_needed = task_agent.current_load - (task_agent.threshold * 0.9)
            self.logs.insert(0, f"[REQUEST] {task_agent.type}_{task_agent.id} requests {units_needed:.1f} units (critical)")
            
            bids = []
            for supplier in self.agents:
                if supplier.id == task_agent.id or supplier.status in ["Red", "Rogue"] or supplier.current_load > supplier.threshold:
                    continue
                
                dist = ((task_agent.lat - supplier.lat)**2 + (task_agent.lon - supplier.lon)**2)**0.5
                weight = self.get_priority_weight(task_agent.type)
                load_factor = supplier.current_load / supplier.capacity
                
                score = (weight * urgency) / (dist + load_factor + 0.01)
                
                bids.append({"agent": supplier, "score": score, "weight": weight, "urgency": urgency, "load": load_factor})
                if len(bids) <= 3:
                    self.logs.insert(0, f"[BID] {supplier.type}_{supplier.id} requests to supply (Score: {score:.1f})")
                    
            if bids:
                self.logs.insert(0, f"[EVALUATION] Calculating weighted scores for {len(bids)} bids...")
                best_bid = max(bids, key=lambda x: x["score"])
                winner = best_bid["agent"]
                
                self.logs.insert(0, f"[DECISION] {winner.type}_{winner.id} prioritized (Score: {best_bid['score']:.1f})")
                
                explanation = f"[{winner.type}_{winner.id} ➔ {task_agent.type}_{task_agent.id}] "
                if best_bid['weight'] > 0.8:
                    explanation += f"{task_agent.type} prioritized due to critical disaster weight."
                elif best_bid['urgency'] > 0.9:
                    explanation += f"Selected due to extreme target urgency."
                else:
                    explanation += f"Chosen for optimal distance and load balancing."
                self.explanations.insert(0, explanation)
                if len(self.explanations) > 20: self.explanations.pop()
                
                self.connections.append({"source": winner.id, "target": task_agent.id})
                
                transferred_load = min(units_needed, winner.capacity * 0.2)
                task_agent.current_load -= transferred_load
                winner.current_load += transferred_load
                
                if task_agent.current_load <= task_agent.threshold:
                    task_agent.status = "Green"
                if winner.current_load > winner.threshold * 0.9:
                    winner.status = "Yellow"
                    
                self.logs.insert(0, f"[REALLOCATION] {task_agent.type}_{task_agent.id} reduced by {transferred_load:.1f} units")
        if self.failure_start_time > 0:
            # Only record response time when system is actually stabilized
            if not any(a.current_load > a.threshold for a in self.agents if a.status not in ["Red", "Rogue"]):
                self.response_time_ms = round((time.perf_counter() - self.failure_start_time) * 1000, 2)
                self.failure_start_time = 0

    def update(self):
        period = self.update_time_based_load()
        
        if self.scenario_active:
            if self.disaster_type == "fire": self.weather = "95°F - Dry, High Winds"
            elif self.disaster_type == "storm": self.weather = "60°F - Severe Thunderstorms"
            else: self.weather = "75°F - Normal"
            
            # Check dependency failures (Cascading propagation)
            for a in self.agents:
                if a.status != "Red":
                    for dep_id in a.dependencies:
                        dep_agent = next((x for x in self.agents if x.id == dep_id), None)
                        if dep_agent and dep_agent.status == "Red":
                            if random.random() < 0.2: # 20% chance per tick to fail if dep fails
                                a.status = "Red"
                                a.current_load = a.capacity * 1.5
                                self.logs.insert(0, f"[PROPAGATION] {a.type}_{a.id} failed due to dependency loss!")
            
            if self.ai_enabled:
                self.run_contract_net()
            else:
                stressed = [a for a in self.agents if a.status == "Red"]
                for s in stressed:
                    for a in self.agents:
                        if a.status != "Red" and random.random() < 0.05:
                            a.status = "Red"
                            a.current_load = a.capacity * 1.5
                            self.logs.insert(0, f"[CRITICAL] Cascading failure hit {a.type}_{a.id}")
                self.response_time_ms = "FAILED"
                
            if len(self.logs) > 15: self.logs = self.logs[:15]
            
            # Record state history (limit to 60 snapshots ~ 30 seconds at 2 ticks/sec)
            self.tick_counter += 1
            if self.tick_counter % 2 == 0: # record every other update to save memory
                snap = self.get_state_snapshot()
                self.state_history.append(snap)
                if len(self.state_history) > 60:
                    self.state_history.pop(0)
                    
            # Check if scenario ended
            red_count = sum(1 for a in self.agents if a.status == "Red")
            yellow_count = sum(1 for a in self.agents if a.status == "Yellow")
            if (self.ai_enabled and yellow_count == 0 and red_count == 0) or (not self.ai_enabled and red_count > self.num_agents * 0.8):
                self.scenario_active = False
                self.warning_msg = None
                eff = 100 - (red_count / self.num_agents * 100)
                final_score = {
                    "efficiency": round(eff, 1),
                    "prevented": self.num_agents - red_count,
                    "response": self.response_time_ms
                }
                return period, final_score

        else:
            self.weather = "72°F - Clear skies"
            
        return period, None

    def get_state_snapshot(self):
        return {
            "agents": [{"id": a.id, "type": a.type, "lat": a.lat, "lon": a.lon, "status": a.status, "load": a.current_load, "capacity": a.capacity, "deps": a.dependencies} for a in self.agents],
            "connections": copy.deepcopy(self.connections),
            "logs": list(self.logs)
        }

    def get_state(self, period="Off-Peak"):
        total_load = sum(a.current_load for a in self.agents)
        total_capacity = sum(a.capacity for a in self.agents)
        
        loads = [a.current_load/a.capacity for a in self.agents if a.capacity > 0]
        n = len(loads)
        fairness = (sum(loads)**2) / (n * sum(l**2 for l in loads)) if n > 0 and sum(l**2 for l in loads) > 0 else 1.0

        return {
            "agents": [{"id": a.id, "type": a.type, "lat": a.lat, "lon": a.lon, "status": a.status, "load": a.current_load, "capacity": a.capacity, "deps": a.dependencies, "reputation": a.reputation} for a in self.agents],
            "connections": self.connections,
            "logs": self.logs,
            "explanations": self.explanations,
            "fairness_score": round(fairness, 2),
            "ai_enabled": self.ai_enabled,
            "scenario_active": self.scenario_active,
            "response_time_ms": self.response_time_ms,
            "disaster_type": self.disaster_type,
            "weather": self.weather,
            "warning_msg": self.warning_msg,
            "period": period,
            "total_load": total_load,
            "total_capacity": total_capacity,
            "hour": self.hour
        }

sim = Simulation()
sim.generate_city(50)

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try: await connection.send_text(message)
            except Exception: pass

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            
            if payload.get("action") == "set_scale":
                sim.generate_city(int(payload["value"]))
                sim.connections = []
                sim.scenario_active = False
                sim.logs = ["[INFO] City regenerated."]
            elif payload.get("action") == "set_disaster":
                sim.disaster_type = payload["value"]
                sim.logs.insert(0, f"[INFO] Disaster profile updated to: {payload['value'].upper()}")
            elif payload.get("action") == "toggle_ai":
                sim.ai_enabled = payload["value"]
                sim.logs.insert(0, f"[INFO] CrisisGrid AI {'ENABLED' if sim.ai_enabled else 'DISABLED'}")
            elif payload.get("action") == "trigger_failure":
                sim.trigger_failure()
            elif payload.get("action") == "predict_overload":
                sim.predict_overload()
            elif payload.get("action") == "kill_agent":
                sim.kill_random_agent()
            elif payload.get("action") == "set_time":
                sim.hour = int(payload["value"])
            elif payload.get("action") == "request_replay":
                await websocket.send_text(json.dumps({"type": "replay_data", "history": sim.state_history}))
            elif payload.get("action") == "reset":
                sim.generate_city(sim.num_agents)
                sim.connections = []
                sim.scenario_active = False
                sim.response_time_ms = 0
                sim.logs = ["[INFO] System reset to Normal state."]
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)

async def simulation_loop():
    while True:
        period, score = sim.update()
        state = sim.get_state(period)
        if score:
            state["final_score"] = score
        await manager.broadcast(json.dumps(state))
        await asyncio.sleep(0.5)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(simulation_loop())
