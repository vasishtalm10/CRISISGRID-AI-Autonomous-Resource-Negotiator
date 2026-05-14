from base_agent import BaseAgent

class HospitalAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="HospitalAgent",
            port=5001,
            priority_score=10.0,
            criticality_index=10.0,
            min_power=50.0,
            base_demand=100.0
        )

if __name__ == "__main__":
    agent = HospitalAgent()
    print("Starting HospitalAgent on port 5001...")
    agent.run()
