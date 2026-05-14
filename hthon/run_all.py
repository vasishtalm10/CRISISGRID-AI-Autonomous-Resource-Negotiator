import subprocess
import time
import sys
import webbrowser
import os

def run_services():
    try:
        print("Starting CRISISGRID AI V2...")
        
        # Start FastAPI Backend
        p = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"])
        
        # Give it a second to boot
        time.sleep(1.5)
        
        url = "http://localhost:8000/static/index.html"
        print(f"\nOpening {url} in your browser...")
        webbrowser.open(url)
        
        print("\n" + "="*50)
        print("CRISISGRID AI V2 IS RUNNING!")
        print("Press Ctrl+C to stop the server.")
        print("="*50 + "\n")
        
        # Keep main process alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nStopping server...")
        p.terminate()
        p.wait()
        print("Server stopped. Goodbye!")

if __name__ == "__main__":
    if not os.path.exists("main.py") or not os.path.exists("frontend"):
        print("Error: Please run this script from the root of the project directory.")
        sys.exit(1)
    run_services()
