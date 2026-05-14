import os
import logging
from flask import Flask, request, jsonify
import random
import threading
import time

class BaseAgent:
    def __init__(self, name, port, priority_score, criticality_index, min_power, base_demand):
        self.name = name
        self.port = port
        self.priority_score = priority_score
        self.criticality_index = criticality_index
        self.current_load_ratio = 5.0
        self.minimum_power_threshold = min_power
        self.base_demand = base_demand
        self.requested_power = base_demand
        self.reputation_score = 100
        self.allocated_power = base_demand
        self.is_offline = False
        self.is_rogue = False
        self.scenario = "Normal"
        
        self.app = Flask(self.name)
        self.setup_routes()

    def setup_routes(self):
        @self.app.route('/status', methods=['GET'])
        def status():
            return jsonify({
                "agent_id": self.name,
                "priority_score": self.priority_score,
                "criticality_index": self.criticality_index,
                "current_load_ratio": self.current_load_ratio,
                "minimum_power_threshold": self.minimum_power_threshold,
                "requested_power": self.requested_power,
                "reputation_score": self.reputation_score,
                "allocated_power": self.allocated_power,
                "is_offline": self.is_offline,
                "is_rogue": self.is_rogue,
                "scenario": self.scenario
            })

        @self.app.route('/scenario', methods=['POST'])
        def set_scenario():
            data = request.json
            self.scenario = data.get("scenario", "Normal")
            self.adjust_behavior_for_scenario()
            return jsonify({"status": "success"})

        @self.app.route('/receive_allocation', methods=['POST'])
        def receive_allocation():
            data = request.json
            self.allocated_power = data.get("allocation", 0)
            
            # Adjust load ratio based on allocation vs requested
            if self.requested_power > 0:
                fulfillment = self.allocated_power / self.requested_power
                if fulfillment < 0.8:
                    self.current_load_ratio = min(10.0, self.current_load_ratio + 1.0)
                else:
                    self.current_load_ratio = max(1.0, self.current_load_ratio - 0.5)
            
            # Reduce demand slightly if system is constrained
            if self.allocated_power < self.requested_power:
                self.requested_power = max(self.minimum_power_threshold, self.requested_power * 0.95)
                
            return jsonify({"status": "success", "allocated": self.allocated_power})

    def adjust_behavior_for_scenario(self):
        # Default behavior, can be overridden by subclasses
        if self.scenario == "Normal":
            self.requested_power = self.base_demand
            self.is_offline = False
        elif self.scenario == "Flood":
            # Some demand increase
            self.requested_power = self.base_demand * 1.1
        elif self.scenario == "Earthquake":
            # Spike in demand
            self.requested_power = self.base_demand * 1.5
        elif self.scenario == "Cyber Attack":
            # Default behavior for normal agents during cyber attack
            self.requested_power = self.base_demand

    def run(self):
        # Disable Flask logging for cleaner output
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        self.app.run(host='0.0.0.0', port=self.port, debug=False, use_reloader=False)

