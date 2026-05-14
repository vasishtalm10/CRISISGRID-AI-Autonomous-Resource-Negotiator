from base_agent import BaseAgent

class FireStationAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="FireStationAgent",
            port=5004,
            priority_score=9.0,
            criticality_index=9.0,
            min_power=20.0,
            base_demand=40.0
        )

if __name__ == "__main__":
    agent = FireStationAgent()
    print("Starting FireStationAgent on port 5004...")
    agent.run()
