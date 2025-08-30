#!/usr/bin/env python3
"""
UPSC AI Assistant - Main Launcher
"""

import os
import sys
import subprocess

def main():
    """Launch the application"""
    # Add src to Python path
    src_path = os.path.join(os.path.dirname(__file__), 'src')
    if src_path not in sys.path:
        sys.path.insert(0, src_path)
    
    try:
        # Check if vector store exists
        if not os.path.exists('chroma_dv'):
            print("Vector store not found. Please run: python src/create_vectorstore.py")
            return
        
        # Launch Streamlit
        print("Starting UPSC AI Assistant...")
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            "src/frontend.py", 
            "--server.port", "8501",
            "--server.headless", "true"
        ])
        
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()