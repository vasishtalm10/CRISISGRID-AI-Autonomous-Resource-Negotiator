def evaluate_reputation(agent_id, requested_power, avg_historical_demand, is_offline, current_reputation):
    """
    Evaluates and updates the reputation score of an agent.
    
    - Over-demand (> threshold) -> -20
    - Goes offline -> -30
    - Repeated overbidding -> flag as rogue
    """
    new_reputation = current_reputation
    is_rogue = False

    if is_offline:
        new_reputation -= 30
        
    # Check if requested power is suspiciously high (e.g., more than double historical avg + some buffer)
    if requested_power > (avg_historical_demand * 2.0) + 10:
        new_reputation -= 20
        
    # Recover reputation slightly if behaving normally over time
    if requested_power <= avg_historical_demand * 1.5 and not is_offline:
        new_reputation = min(100, new_reputation + 5)

    if new_reputation < 50:
        is_rogue = True
        
    return new_reputation, is_rogue
