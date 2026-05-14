// Initialize Leaflet Map - Centered on Bengaluru South
const map = L.map('map').setView([12.9259, 77.5857], 13);

const lightTiles = L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; CartoDB',
    subdomains: 'abcd',
    maxZoom: 19
});

const darkTiles = L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; CartoDB',
    subdomains: 'abcd',
    maxZoom: 19
});

let currentTheme = 'light';
lightTiles.addTo(map);

const agentMarkers = {};
const edgeLayer = L.layerGroup().addTo(map);
let loadChart;
let lastUpdate = 0;
let aiEnabled = true;

// Dictionary to track agents undergoing recovery transition
const transitioningAgents = {};
let showDeps = false;
const depLinesTracker = {};
const connLinesTracker = {};

// Replay State
let isReplaying = false;
let replayHistory = [];
let replayIndex = 0;
let replayInterval = null;

// Chart.js Setup
const ctx = document.getElementById('loadChart').getContext('2d');
loadChart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [
            { label: 'System Capacity', borderColor: '#10b981', backgroundColor: 'rgba(16, 185, 129, 0.1)', borderWidth: 2, pointRadius: 0, fill: true, data: [] },
            { label: 'Current Load', borderColor: '#ef4444', backgroundColor: 'rgba(239, 68, 68, 0.1)', borderWidth: 2, pointRadius: 0, fill: true, data: [] },
            { label: 'Threshold', borderColor: '#FACC15', borderDash: [5, 5], borderWidth: 2, pointRadius: 0, fill: false, data: [] }
        ]
    },
    options: {
        responsive: true, maintainAspectRatio: false, animation: { duration: 300 },
        scales: { x: { display: false }, y: { beginAtZero: true, suggestedMax: 15000 } },
        plugins: { legend: { position: 'top' } }
    }
});

let timeStep = 0;

// WebSocket Setup
const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const ws = new WebSocket(`${wsProtocol}//${window.location.host}/ws`);

ws.onopen = () => console.log("Connected to CrisisGrid AI V5 WebSocket");

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === "replay_data") {
        startReplay(data.history);
        return;
    }
    
    if (isReplaying) return; // Ignore live updates during replay

    processState(data);
};

function applyTheme(newTheme, isStorm) {
    if (newTheme !== currentTheme) {
        currentTheme = newTheme;
        if (newTheme === 'dark') {
            document.body.classList.add('dark-theme');
            map.removeLayer(lightTiles);
            darkTiles.addTo(map);
        } else {
            document.body.classList.remove('dark-theme');
            map.removeLayer(darkTiles);
            lightTiles.addTo(map);
        }
    }
    
    // Lightning Override
    if (isStorm) {
        document.body.classList.add('storm-mode');
    } else {
        document.body.classList.remove('storm-mode');
    }
}

function processState(state) {
    document.getElementById('top-agents').innerText = state.agents.length;
    document.getElementById('top-period').innerText = state.period;
    
    if(state.weather) {
        let weatherStr = state.weather;
        let fMatch = weatherStr.match(/(\d+(?:\.\d+)?)°F/);
        if (fMatch) {
            let fTemp = parseFloat(fMatch[1]);
            let cTemp = Math.round((fTemp - 32) * 5 / 9);
            weatherStr = weatherStr.replace(`${fMatch[1]}°F`, `${cTemp}°C`);
        }
        document.getElementById('top-weather').innerHTML = `<i class="fa-solid fa-cloud-sun"></i> ${weatherStr}`;
    }
    
    // Day/Night Theme Logic
    let isNight = state.hour >= 18 || state.hour <= 6;
    let isStorm = false;
    
    // Weather Override
    let currentWeathStr = (state.weather || "").toLowerCase();
    if (currentWeathStr.includes('storm') || currentWeathStr.includes('rain') || currentWeathStr.includes('thunderstorm') || currentWeathStr.includes('fog')) {
        isNight = true; // Force dark mode for emergencies
        if (currentWeathStr.includes('storm') || currentWeathStr.includes('thunderstorm')) {
            isStorm = true;
        }
    }
    
    applyTheme('light', isStorm);
    
    // Handle Warning Banner
    const banner = document.getElementById('warning-banner');
    if(state.warning_msg) {
        banner.innerHTML = state.warning_msg;
        banner.className = 'warning-banner alert';
    } else {
        banner.innerHTML = '<i class="fa-solid fa-circle-check"></i> SYSTEM ONLINE AND STABLE';
        banner.className = 'warning-banner stable';
    }

    let redCount = state.agents.filter(a => a.status === 'Red').length;
    let yellowCount = state.agents.filter(a => a.status === 'Yellow').length;
    
    let loadPercent = 0;
    if (state.total_capacity > 0) {
        loadPercent = (state.total_load / state.total_capacity) * 100;
    }
    
    let isCritical = redCount > 0 || loadPercent >= 95;
    let isWarning = yellowCount > 0 || loadPercent >= 80;
    
    if (state.scenario_active) {
        if (redCount > state.agents.length * 0.3) {
            document.getElementById('top-status').innerText = "SYSTEM COLLAPSE";
            document.getElementById('top-status').style.color = "var(--red)";
        } else if (isCritical) {
            document.getElementById('top-status').innerText = "CRITICAL FAILURE";
            document.getElementById('top-status').style.color = "var(--red)";
        } else if (isWarning) {
            document.getElementById('top-status').innerText = "HIGH LOAD WARNING";
            document.getElementById('top-status').style.color = "var(--yellow)";
        } else {
            document.getElementById('top-status').innerText = "STABILIZED";
            document.getElementById('top-status').style.color = "var(--green)";
        }
    } else {
        if (isCritical) {
            document.getElementById('top-status').innerText = "CRITICAL FAILURE";
            document.getElementById('top-status').style.color = "var(--red)";
        } else if (isWarning) {
            document.getElementById('top-status').innerText = "HIGH LOAD WARNING";
            document.getElementById('top-status').style.color = "var(--yellow)";
        } else {
            document.getElementById('top-status').innerText = "STABLE";
            document.getElementById('top-status').style.color = "var(--green)";
        }
    }

    if(state.response_time_ms !== undefined) {
        document.getElementById('top-response').innerText = state.response_time_ms === "FAILED" ? "FAILED" : state.response_time_ms + " ms";
        document.getElementById('top-response').style.color = state.response_time_ms === "FAILED" ? "var(--red)" : "var(--accent)";
    }

    if(state.fairness_score !== undefined) {
        let f_elem = document.getElementById('top-fairness');
        if (f_elem) f_elem.innerText = state.fairness_score;
    }

    // Process logs
    const logOutput = document.getElementById('log-output');
    logOutput.innerHTML = '';
    state.logs.forEach(log => {
        let className = 'log-info';
        if(log.includes('[BID]')) className = 'log-bid';
        if(log.includes('[DECISION]') || log.includes('[REALLOCATION]') || log.includes('[ASSIGNED]')) className = 'log-assign';
        if(log.includes('[ALERT]') || log.includes('[CRITICAL]') || log.includes('[FAULT]') || log.includes('[PROPAGATION]') || log.includes('[ROGUE]')) className = 'log-alert';
        logOutput.innerHTML += `<p class="${className}">${log}</p>`;
    });
    
    // Process XAI
    const xaiOutput = document.getElementById('xai-output');
    if (xaiOutput && state.explanations) {
        xaiOutput.innerHTML = '';
        state.explanations.forEach(expl => {
            xaiOutput.innerHTML += `<p class="log-info" style="margin-bottom: 6px; font-size: 0.85rem;"><i class="fa-solid fa-robot" style="color: var(--accent); margin-right: 5px;"></i> ${expl}</p>`;
        });
    }

    updateMap(state.agents, state.connections);
    
    if (state.total_capacity && state.total_load) {
        updateChart(state.total_load, state.total_capacity);
    }
    
    // Check for Final Score
    if(state.final_score) {
        showScoreModal(state.final_score);
    }
}

function updateChart(load, capacity) {
    timeStep++;
    let threshold = capacity * 0.8;
    
    loadChart.data.labels.push(timeStep);
    loadChart.data.datasets[0].data.push(capacity);
    loadChart.data.datasets[1].data.push(load);
    loadChart.data.datasets[2].data.push(threshold);
    
    if(loadChart.data.labels.length > 20) {
        loadChart.data.labels.shift();
        loadChart.data.datasets.forEach(ds => ds.data.shift());
    }
    loadChart.update();
}

// Helper to force re-render during async setTimeout transitions
function updateMarkerUI(id, agentData) {
    let markerObj = agentMarkers[id];
    if (markerObj) {
        let displayStatus = transitioningAgents[id] || agentData.status;
        markerObj.marker.setIcon(getIconHtml(agentData, displayStatus));
        markerObj.displayStatus = displayStatus;
    }
}

function getIconHtml(agent, displayStatus) {
    let iconClass = 'icon-normal';
    let iconSymbol = 'fa-solid fa-house';
    
    if (agent.type === 'Power') { iconClass = 'icon-power'; iconSymbol = 'fa-solid fa-bolt'; }
    else if (agent.type === 'Hospital') { iconClass = 'icon-medical'; iconSymbol = 'fa-solid fa-hospital'; }
    else if (agent.type === 'Fire Station') { iconClass = 'icon-fire'; iconSymbol = 'fa-solid fa-fire-extinguisher'; }
    else if (agent.type === 'Water') { iconClass = 'icon-water'; iconSymbol = 'fa-solid fa-droplet'; }
    else if (agent.type === 'Industrial') { iconClass = 'icon-industrial'; iconSymbol = 'fa-solid fa-industry'; }
    
    let iconStr = `<i class="${iconSymbol} ${iconClass}"></i>`;
    
    // Set base background class by state
    let stateClass = 'state-stable';
    let extraClass = '';
    
    if(displayStatus === 'Yellow') stateClass = 'state-load';
    if(displayStatus === 'Red') {
        stateClass = 'state-fail';
        extraClass = 'node-pulse-red';
    }
    if(displayStatus === 'Rogue') {
        stateClass = 'state-fail';
        extraClass = 'node-pulse-rogue';
    }
    if(displayStatus === 'Green-Pop') {
        stateClass = 'state-stable';
        extraClass = 'recovered';
    }
    
    let size = [32, 32];
    
    let hoverText = `${agent.type} #${agent.id} | Status: ${agent.status} | Load: ${agent.load.toFixed(1)}/${agent.capacity}`;
    if (agent.reputation !== undefined) {
        hoverText += ` | Rep: ${agent.reputation}`;
        if (agent.reputation < 50) hoverText = `⚠️ ISOLATED ROGUE AGENT ⚠️ | ` + hoverText;
    }
    
    return L.divIcon({
        className: 'custom-marker-wrapper',
        html: `<div class="node-icon ${stateClass} ${extraClass}" title="${hoverText}">${iconStr}</div>`,
        iconSize: size,
        iconAnchor: [18, 18],
        popupAnchor: [0, -18]
    });
}

function updateMap(agents, connections) {
    let currentIds = new Set();
    
    // Handle Dependencies
    if (showDeps) {
        agents.forEach(a => {
            if (a.deps && a.deps.length > 0) {
                a.deps.forEach(depId => {
                    let target = agents.find(x => x.id === depId);
                    if (target) {
                        let key = `dep_${a.id}_${depId}`;
                        let isFailing = a.status === 'Red' || target.status === 'Red';
                        let color = isFailing ? '#ef4444' : '#94a3b8';
                        let weight = isFailing ? 3 : 1;
                        
                        if (!depLinesTracker[key]) {
                            depLinesTracker[key] = L.polyline([[a.lat, a.lon], [target.lat, target.lon]], {
                                color: color,
                                weight: weight,
                                dashArray: '6, 10',
                                opacity: 0.6,
                                className: isFailing ? 'flowing-line-fast' : 'flowing-line'
                            }).addTo(edgeLayer);
                        } else {
                            depLinesTracker[key].setStyle({ color: color, weight: weight, className: isFailing ? 'flowing-line-fast' : 'flowing-line' });
                        }
                    }
                });
            }
        });
    } else {
        // Cleanup deps if toggled off
        for (let key in depLinesTracker) {
            edgeLayer.removeLayer(depLinesTracker[key]);
            delete depLinesTracker[key];
        }
    }

    // Draw Agents
    agents.forEach(agent => {
        let markerObj = agentMarkers[agent.id];
        let prevStatus = markerObj ? markerObj.lastStatusRaw : agent.status;
        
        // 1. Intercept Status for Delayed Recovery (Red -> Green)
        if (prevStatus === 'Red' && agent.status === 'Green' && !transitioningAgents[agent.id]) {
            // Start Recovery Animation Sequence
            transitioningAgents[agent.id] = 'Yellow';
            console.log(`[Transition] ${agent.id}: Failure -> High Load (Delaying Stable)`);
            
            setTimeout(() => {
                if (transitioningAgents[agent.id]) {
                    transitioningAgents[agent.id] = 'Green-Pop';
                    console.log(`[Transition] ${agent.id}: High Load -> Stable (Popping!)`);
                    updateMarkerUI(agent.id, agent);
                }
            }, 800);
            
            setTimeout(() => {
                delete transitioningAgents[agent.id];
                updateMarkerUI(agent.id, agent);
            }, 1200);
        }
        
        // 2. Determine Display Status
        let displayStatus = transitioningAgents[agent.id] || agent.status;
        let icon = getIconHtml(agent, displayStatus);
        
        if(!markerObj) {
            let m = L.marker([agent.lat, agent.lon], {icon: icon}).addTo(map);
            m.bindPopup(`<b>${agent.type}</b><br>Load: ${agent.load.toFixed(1)} / ${agent.capacity}`);
            agentMarkers[agent.id] = { marker: m, lastStatusRaw: agent.status, displayStatus: displayStatus };
        } else {
            markerObj.marker.setIcon(icon);
            markerObj.marker.getPopup().setContent(`<b>${agent.type}</b><br>Load: ${agent.load.toFixed(1)} / ${agent.capacity}`);
            markerObj.lastStatusRaw = agent.status;
            markerObj.displayStatus = displayStatus;
        }
    });

    // Cleanup Removed Agents
    for (let id in agentMarkers) {
        if (!agents.find(a => a.id == id)) {
            map.removeLayer(agentMarkers[id].marker);
            delete agentMarkers[id];
            
            // Also cleanup related lines
            for (let key in depLinesTracker) {
                if (key.includes(`_${id}_`) || key.endsWith(`_${id}`)) {
                    edgeLayer.removeLayer(depLinesTracker[key]);
                    delete depLinesTracker[key];
                }
            }
        }
    }
    
    // Draw connections
    let activeConns = new Set();
    connections.forEach(conn => {
        let key = `conn_${conn.source}_${conn.target}`;
        activeConns.add(key);
        
        if (!connLinesTracker[key]) {
            let source = agents.find(a => a.id === conn.source);
            let target = agents.find(a => a.id === conn.target);
            if(source && target) {
                connLinesTracker[key] = L.polyline([[source.lat, source.lon], [target.lat, target.lon]], {
                    color: '#2563eb', 
                    weight: 2, 
                    opacity: 0.8,
                    dashArray: '8, 12',
                    className: 'flowing-line-fast'
                }).addTo(edgeLayer);
            }
        }
    });
    
    // Cleanup old connections (e.g., after a reset)
    for (let key in connLinesTracker) {
        if (!activeConns.has(key)) {
            edgeLayer.removeLayer(connLinesTracker[key]);
            delete connLinesTracker[key];
        }
    }
}

// Replay System
function startReplay(history) {
    if(!history || history.length === 0) {
        alert("No scenario history available to replay.");
        return;
    }
    isReplaying = true;
    replayHistory = history;
    replayIndex = 0;
    
    document.getElementById('top-status').innerText = "REPLAY MODE";
    document.getElementById('top-status').style.color = "var(--accent)";
    
    if(replayInterval) clearInterval(replayInterval);
    replayInterval = setInterval(() => {
        if (replayIndex >= replayHistory.length) {
            clearInterval(replayInterval);
            isReplaying = false;
            document.getElementById('top-status').innerText = "REPLAY ENDED";
            return;
        }
        let snap = replayHistory[replayIndex];
        // Re-use logic
        const logOutput = document.getElementById('log-output');
        logOutput.innerHTML = '';
        snap.logs.forEach(log => {
            let className = 'log-info';
            if(log.includes('[BIDDING]')) className = 'log-bid';
            if(log.includes('[ASSIGNED]')) className = 'log-assign';
            if(log.includes('[ALERT]') || log.includes('[CRITICAL]') || log.includes('[FAULT]') || log.includes('[PROPAGATION]')) className = 'log-alert';
            logOutput.innerHTML += `<p class="${className}">${log}</p>`;
        });
        
        updateMap(snap.agents, snap.connections);
        replayIndex++;
    }, 500); // playback speed
}

// Score & Phonebook Modals
function showScoreModal(score) {
    document.getElementById('score-text').innerText = `System Efficiency: ${score.efficiency}%`;
    document.getElementById('score-prevented').innerText = score.prevented;
    document.getElementById('score-response').innerText = score.response === "FAILED" ? "FAILED" : score.response + " ms";
    document.getElementById('score-preserved').innerText = `${score.efficiency}%`;
    document.getElementById('score-modal').style.display = "flex";
}

document.getElementById('close-modal').onclick = () => {
    document.getElementById('score-modal').style.display = "none";
};

document.getElementById('btn-phonebook').addEventListener('click', () => {
    document.getElementById('phonebook-modal').style.display = "flex";
});

document.getElementById('close-phonebook').onclick = () => {
    document.getElementById('phonebook-modal').style.display = "none";
};

// UI Controls
document.getElementById('ai-toggle').addEventListener('change', (e) => {
    aiEnabled = e.target.checked;
    document.getElementById('ai-status-text').innerText = aiEnabled ? "WITH CrisisGrid AI" : "WITHOUT AI (Standard Grid)";
    ws.send(JSON.stringify({action: "toggle_ai", value: aiEnabled}));
});

document.getElementById('dep-toggle').addEventListener('change', (e) => {
    showDeps = e.target.checked;
});

document.getElementById('disaster-type').addEventListener('change', (e) => {
    ws.send(JSON.stringify({action: "set_disaster", value: e.target.value}));
});

document.getElementById('btn-predict').addEventListener('click', () => {
    ws.send(JSON.stringify({action: "predict_overload"}));
});

document.getElementById('btn-trigger').addEventListener('click', () => {
    ws.send(JSON.stringify({action: "trigger_failure"}));
});

document.getElementById('btn-kill').addEventListener('click', () => {
    ws.send(JSON.stringify({action: "kill_agent"}));
});

document.getElementById('btn-replay').addEventListener('click', () => {
    ws.send(JSON.stringify({action: "request_replay"}));
});

document.getElementById('btn-reset').addEventListener('click', () => {
    ws.send(JSON.stringify({action: "reset"}));
    loadChart.data.labels = [];
    loadChart.data.datasets[0].data = [];
    loadChart.data.datasets[1].data = [];
    loadChart.update();
    if(replayInterval) clearInterval(replayInterval);
    isReplaying = false;
    document.getElementById('score-modal').style.display = "none";
});

document.getElementById('time-slider').addEventListener('input', (e) => {
    let newHour = parseInt(e.target.value);
    document.getElementById('time-val').innerText = newHour + ":00";
    ws.send(JSON.stringify({action: "set_time", value: newHour}));
    
    let weatherStr = (document.getElementById('top-weather').innerText || "").toLowerCase();
    let isNight = newHour >= 18 || newHour <= 6;
    let isStorm = false;
    if (weatherStr.includes('storm') || weatherStr.includes('rain') || weatherStr.includes('thunderstorm') || weatherStr.includes('fog')) {
        isNight = true;
        if (weatherStr.includes('storm') || weatherStr.includes('thunderstorm')) {
            isStorm = true;
        }
    }
    applyTheme('light', isStorm);
});

document.getElementById('agent-slider').addEventListener('input', (e) => {
    document.getElementById('slider-val').innerText = e.target.value;
});

document.getElementById('agent-slider').addEventListener('change', (e) => {
    ws.send(JSON.stringify({action: "set_scale", value: parseInt(e.target.value)}));
});
