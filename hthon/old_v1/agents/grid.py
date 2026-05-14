import os
import sys
import threading
import time
import requests
from flask import jsonify, request

# Add parent dir to path so we can import utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.base_agent import BaseAgent
from utils.negotiation import compute_allocation
from utils.reputation import evaluate_reputation

OTHER_AGENTS = {
    "HospitalAgent": "http://127.0.0.1:5001",
    "WaterPlantAgent": "http://127.0.0.1:5003",
    "FireStationAgent": "http://127.0.0.1:5004",
    "EmergencyServicesAgent": "http://127.0.0.1:5005"
}

NORMAL_POWER = 500.0

class PowerGridAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="PowerGridAgent",
            port=5002,
            priority_score=10.0,
            criticality_index=10.0,
            min_power=100.0,
            base_demand=200.0
        )
        self.total_available_power = NORMAL_POWER
        self.agent_states = {}  # Store latest states for dashboard
        self.latest_allocations = {}
        self.reputations = {name: 100 for name in OTHER_AGENTS.keys()}
        self.base_demands = {
            "HospitalAgent": 100.0,
            "WaterPlantAgent": 60.0,
            "FireStationAgent": 40.0,
            "EmergencyServicesAgent": 50.0
        }
        
        # Override /scenario endpoint to propagate
        @self.app.route('/scenario', methods=['POST'], endpoint='set_scenario_grid')
        def set_scenario_grid():
            data = request.json
            new_scenario = data.get("scenario", "Normal")
            self.scenario = new_scenario
            self.adjust_behavior_for_scenario()
            
            # Propagate to other agents
            for name, url in OTHER_AGENTS.items():
                try:
                    requests.post(f"{url}/scenario", json={"scenario": new_scenario}, timeout=1.0)
                except requests.exceptions.RequestException:
                    pass
                    
            return jsonify({"status": "success"})

        @self.app.route('/dashboard_data', methods=['GET'])
        def dashboard_data():
            return jsonify({
                "scenario": self.scenario,
                "total_available_power": self.total_available_power,
                "agent_states": self.agent_states,
                "latest_allocations": self.latest_allocations
            })

    def adjust_behavior_for_scenario(self):
        super().adjust_behavior_for_scenario()
        if self.scenario == "Normal":
            self.total_available_power = NORMAL_POWER
        elif self.scenario == "Flood":
            self.total_available_power = NORMAL_POWER * 0.7
        elif self.scenario == "Earthquake":
            self.total_available_power = NORMAL_POWER * 0.4
        elif self.scenario == "Cyber Attack":
            self.total_available_power = NORMAL_POWER * 0.4

    def negotiation_loop(self):
        while True:
            time.sleep(2)
            self._run_negotiation_cycle()

    def _run_negotiation_cycle(self):
        agents_data = []
        current_agent_states = {}
        
        # 1. Collect Grid's own data
        grid_data = {
            "agent_id": self.name,
            "priority_score": self.priority_score,
            "criticality_index": self.criticality_index,
            "current_load_ratio": self.current_load_ratio,
            "minimum_power_threshold": self.minimum_power_threshold,
            "requested_power": self.requested_power,
            "reputation_score": self.reputation_score,
            "is_rogue": False
        }
        agents_data.append(grid_data)
        current_agent_states[self.name] = grid_data

        # 2. Collect other agents' data
        for name, url in OTHER_AGENTS.items():
            is_offline = False
            data = None
            try:
                resp = requests.get(f"{url}/status", timeout=1.0)
                if resp.status_code == 200:
                    data = resp.json()
                else:
                    is_offline = True
            except requests.exceptions.RequestException:
                is_offline = True

            # Evaluate reputation
            req_power = data["requested_power"] if data else 0.0
            avg_demand = self.base_demands.get(name, 50.0)
            
            new_rep, is_rogue = evaluate_reputation(
                agent_id=name,
                requested_power=req_power,
                avg_historical_demand=avg_demand,
                is_offline=is_offline,
                current_reputation=self.reputations[name]
            )
            self.reputations[name] = new_rep

            if data:
                # Override reputation and rogue status with evaluated ones for negotiation
                data["reputation_score"] = new_rep
                data["is_rogue"] = is_rogue
                agents_data.append(data)
                current_agent_states[name] = data
            else:
                current_agent_states[name] = {
                    "agent_id": name,
                    "is_offline": True,
                    "reputation_score": new_rep,
                    "is_rogue": is_rogue,
                    "requested_power": 0
                }

        self.agent_states = current_agent_states

        # 3. Compute allocations
        allocations = compute_allocation(agents_data, self.total_available_power)
        self.latest_allocations = allocations

        # 4. Distribute allocations
        self.allocated_power = allocations.get(self.name, 0)
        for name, url in OTHER_AGENTS.items():
            if name in allocations:
                try:
                    requests.post(f"{url}/receive_allocation", json={"allocation": allocations[name]}, timeout=1.0)
                except requests.exceptions.RequestException:
                    pass

    def run(self):
        # Start negotiation thread
        t = threading.Thread(target=self.negotiation_loop, daemon=True)
        t.start()
        super().run()

if __name__ == "__main__":
    agent = PowerGridAgent()
    print("Starting PowerGridAgent on port 5002...")
    agent.run()
