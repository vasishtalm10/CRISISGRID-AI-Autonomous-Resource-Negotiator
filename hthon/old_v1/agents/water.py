from base_agent import BaseAgent
import random

class WaterPlantAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="WaterPlantAgent",
            port=5003,
            priority_score=7.0,
            criticality_index=8.0,
            min_power=30.0,
            base_demand=60.0
        )

    def adjust_behavior_for_scenario(self):
        super().adjust_behavior_for_scenario()
        if self.scenario == "Cyber Attack":
            # Simulate a rogue agent by requesting an absurd amount of power
            print("WaterPlantAgent hacked! Requesting massive power...")
            self.requested_power = self.base_demand * 5.0
            self.is_rogue = True # It's acting rogue, reputation will catch this

if __name__ == "__main__":
    agent = WaterPlantAgent()
    print("Starting WaterPlantAgent on port 5003...")
    agent.run()
