import subprocess
import time
import sys
import os

def run_services():
    processes = []
    try:
        print("Starting CRISISGRID AI Services...")
        
        # Start Agents
        agents = [
            ("HospitalAgent", "agents/hospital.py"),
            ("PowerGridAgent", "agents/grid.py"),
            ("WaterPlantAgent", "agents/water.py"),
            ("FireStationAgent", "agents/fire.py"),
            ("EmergencyServicesAgent", "agents/emergency.py")
        ]
        
        for name, script in agents:
            print(f"Starting {name}...")
            p = subprocess.Popen([sys.executable, script])
            processes.append(p)
            time.sleep(1) # Stagger starts slightly
            
        print("\nAll agents started successfully.")
        print("Starting Streamlit Dashboard...")
        
        # Start Streamlit
        p_stream = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "frontend/app.py", "--server.port=8501", "--server.headless=true"])
        processes.append(p_stream)
        
        print("\n" + "="*50)
        print("CRISISGRID AI IS RUNNING!")
        print("Access the dashboard at: http://localhost:8501")
        print("Press Ctrl+C to stop all services.")
        print("="*50 + "\n")
        
        # Keep main process alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping all services...")
        for p in processes:
            p.terminate()
        for p in processes:
            p.wait()
        print("All services stopped. Goodbye!")

if __name__ == "__main__":
    # Ensure we are in the correct directory
    if not os.path.exists("agents") or not os.path.exists("frontend"):
        print("Error: Please run this script from the root of the project directory.")
        sys.exit(1)
    run_services()
