from base_agent import BaseAgent

class EmergencyServicesAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="EmergencyServicesAgent",
            port=5005,
            priority_score=9.0,
            criticality_index=9.0,
            min_power=25.0,
            base_demand=50.0
        )

if __name__ == "__main__":
    agent = EmergencyServicesAgent()
    print("Starting EmergencyServicesAgent on port 5005...")
    agent.run()
