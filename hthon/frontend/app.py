import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import time

# Configure page
st.set_page_config(page_title="CRISISGRID AI", layout="wide", page_icon="⚡")

GRID_URL = "http://127.0.0.1:5002"

# Session state for logs
if 'logs' not in st.session_state:
    st.session_state.logs = []

def add_log(msg):
    timestamp = time.strftime("%H:%M:%S")
    st.session_state.logs.insert(0, f"[{timestamp}] {msg}")
    if len(st.session_state.logs) > 50:
        st.session_state.logs.pop()

def fetch_dashboard_data():
    try:
        resp = requests.get(f"{GRID_URL}/dashboard_data", timeout=2.0)
        if resp.status_code == 200:
            return resp.json()
    except requests.exceptions.RequestException:
        return None
    return None

def set_scenario(scenario_name):
    try:
        requests.post(f"{GRID_URL}/scenario", json={"scenario": scenario_name}, timeout=1.0)
        add_log(f"Scenario changed to: {scenario_name}")
    except requests.exceptions.RequestException:
        st.error("Failed to connect to Grid Agent.")

# Sidebar for Scenario Control
st.sidebar.title("🚨 Scenario Control")
st.sidebar.markdown("Select a disaster scenario to simulate the grid's autonomous response.")

if st.sidebar.button("Normal (100% Power)"):
    set_scenario("Normal")
if st.sidebar.button("Flood (70% Power)"):
    set_scenario("Flood")
if st.sidebar.button("Earthquake (40% Power + Demand Spike)"):
    set_scenario("Earthquake")
if st.sidebar.button("Cyber Attack (Rogue Agent Behavior)"):
    set_scenario("Cyber Attack")

# Main Dashboard Header
st.title("⚡ CRISISGRID AI")
st.subheader("Autonomous Multi-Agent Negotiation System for Crisis Resource Allocation")

data = fetch_dashboard_data()

if not data:
    st.warning("Waiting for Grid Agent to start... Ensure you have run 'python run_all.py'")
    time.sleep(2)
    st.rerun()

scenario = data.get("scenario", "Unknown")
total_power = data.get("total_available_power", 0)
agents = data.get("agent_states", {})
allocations = data.get("latest_allocations", {})

total_demand = sum(a.get("requested_power", 0) for a in agents.values())
total_allocated = sum(allocations.values())

# Top KPIs
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Current Scenario", scenario)
with col2:
    st.metric("Total Available Power", f"{total_power:.1f} MW")
with col3:
    color = "normal" if total_demand <= total_power else "inverse"
    st.metric("Total Demand", f"{total_demand:.1f} MW", delta=f"{total_power - total_demand:.1f} Margin" if total_power >= total_demand else f"{total_power - total_demand:.1f} Shortage", delta_color=color)
with col4:
    st.metric("Total Allocated", f"{total_allocated:.1f} MW")

st.divider()

# Prepare DataFrame for visualizations
df_data = []
for agent_id, state in agents.items():
    if state.get("is_offline"):
        df_data.append({
            "Agent": agent_id,
            "Demand": 0,
            "Allocation": 0,
            "Status": "Offline",
            "Reputation": state.get("reputation_score", 0),
            "Fulfillment %": 0
        })
        continue
        
    demand = state.get("requested_power", 0)
    alloc = allocations.get(agent_id, 0)
    rep = state.get("reputation_score", 100)
    is_rogue = state.get("is_rogue", False)
    
    fulfillment = (alloc / demand * 100) if demand > 0 else 100
    
    status = "Stable"
    if is_rogue:
        status = "ROGUE"
    elif fulfillment < 80:
        status = "Critical"
        
    df_data.append({
        "Agent": agent_id,
        "Demand": demand,
        "Allocation": alloc,
        "Status": status,
        "Reputation": rep,
        "Fulfillment %": fulfillment
    })

df = pd.DataFrame(df_data)

# Layout: Left for Graphs, Right for Details/Logs
left_col, right_col = st.columns([2, 1])

with left_col:
    st.markdown("### 📊 Power Allocation vs Demand")
    if not df.empty:
        # Melt dataframe for grouped bar chart
        df_melted = pd.melt(df, id_vars=['Agent'], value_vars=['Demand', 'Allocation'], var_name='Type', value_name='Power (MW)')
        fig = px.bar(df_melted, x='Agent', y='Power (MW)', color='Type', barmode='group',
                     color_discrete_map={'Demand': '#ef553b', 'Allocation': '#00cc96'})
        st.plotly_chart(fig, use_container_width=True)
        
    st.markdown("### 🏥 Agent Status")
    
    # Custom colored metric cards
    cols = st.columns(len(df))
    for i, row in df.iterrows():
        with cols[i]:
            st.markdown(f"**{row['Agent']}**")
            
            # Color logic
            color = "green"
            if row['Status'] == "ROGUE":
                color = "purple"
            elif row['Status'] == "Critical" or row['Status'] == "Offline":
                color = "red"
                
            st.markdown(f"<div style='background-color:{color}; padding:10px; border-radius:5px; color:white; text-align:center;'>", unsafe_allow_html=True)
            st.markdown(f"Allocated: {row['Allocation']:.1f}<br>Demand: {row['Demand']:.1f}", unsafe_allow_html=True)
            st.markdown(f"Reputation: {row['Reputation']:.0f}<br>Status: {row['Status']}", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

with right_col:
    st.markdown("### 📜 Live Negotiation Logs")
    
    # Generate some logs based on current state
    if df['Status'].str.contains("ROGUE").any():
        rogues = df[df['Status'] == "ROGUE"]['Agent'].tolist()
        add_log(f"ALERT: {', '.join(rogues)} flagged as ROGUE due to low reputation/overbidding! Isolating allocations.")
    
    if total_demand > total_power:
        add_log(f"Shortage detected! Demand: {total_demand:.1f}, Supply: {total_power:.1f}. Triggering negotiation engine.")
        
    # Log display container
    log_container = st.empty()
    log_html = "<div style='height:400px; overflow-y:auto; font-family:monospace; font-size:0.9em; background-color:#1e1e1e; padding:10px; border-radius:5px; color:#d4d4d4;'>"
    for log in st.session_state.logs:
        if "ALERT" in log or "ROGUE" in log:
            log_html += f"<p style='color:#ff5555; margin:2px 0;'>{log}</p>"
        elif "Shortage" in log:
            log_html += f"<p style='color:#ffaa00; margin:2px 0;'>{log}</p>"
        else:
            log_html += f"<p style='color:#a8c7fa; margin:2px 0;'>{log}</p>"
    log_html += "</div>"
    
    log_container.markdown(log_html, unsafe_allow_html=True)

# Auto-refresh loop
time.sleep(2)
st.rerun()
