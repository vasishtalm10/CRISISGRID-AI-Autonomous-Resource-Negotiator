def compute_allocation(agents_data, total_available_power):
    """
    Computes power allocation for each agent based on their metrics.
    
    agents_data is a list of dicts:
    {
        "agent_id": str,
        "priority_score": float (1-10),
        "criticality_index": float (1-10),
        "current_load_ratio": float (1-10),
        "minimum_power_threshold": float,
        "requested_power": float,
        "reputation_score": float,
        "is_rogue": bool
    }
    """
    allocations = {}
    total_demand = sum(a["requested_power"] for a in agents_data)

    if total_available_power >= total_demand:
        # Normal scenario: everyone gets what they want
        for a in agents_data:
            allocations[a["agent_id"]] = a["requested_power"]
        return allocations

    # Shortage Scenario
    scores = {}
    total_score = 0
    valid_agents = []
    
    # Pre-filter and isolate rogues
    for a in agents_data:
        if a["reputation_score"] < 50 or a.get("is_rogue", False):
            # Give rogue agent a minimal or zero allocation
            allocations[a["agent_id"]] = min(a["minimum_power_threshold"], a["requested_power"]) * 0.5
            total_available_power -= allocations[a["agent_id"]]
        else:
            valid_agents.append(a)

    for a in valid_agents:
        score = (a["priority_score"] * 0.5) + (a["criticality_index"] * 0.3) + (a["current_load_ratio"] * 0.2)
        scores[a["agent_id"]] = score
        total_score += score

    # Distribute remaining power proportionally to valid agents
    # First pass: try to meet minimum thresholds
    remaining_power = total_available_power
    
    # Sort agents by score descending
    valid_agents.sort(key=lambda x: scores[x["agent_id"]], reverse=True)
    
    for a in valid_agents:
        min_p = a["minimum_power_threshold"]
        if remaining_power >= min_p:
            allocations[a["agent_id"]] = min_p
            remaining_power -= min_p
        else:
            allocations[a["agent_id"]] = remaining_power
            remaining_power = 0
            
    # Second pass: distribute the rest proportionally based on score and requested power
    if remaining_power > 0:
        for a in valid_agents:
            if remaining_power <= 0:
                break
            shortfall = a["requested_power"] - allocations[a["agent_id"]]
            if shortfall > 0:
                # Proportional to score
                proportion = scores[a["agent_id"]] / total_score if total_score > 0 else 0
                share = min(shortfall, proportion * total_available_power) # use original total for ratio
                allocations[a["agent_id"]] += share
                remaining_power -= share

    return allocations
