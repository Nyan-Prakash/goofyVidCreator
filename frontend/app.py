"""
Launch script for the GoofyVidCreator FastAPI server.
This wraps server.py for easier launching.
"""

if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    
    # Ensure we're in the right directory
    frontend_dir = Path(__file__).parent
    sys.path.insert(0, str(frontend_dir.parent / "src"))
    
    print("🚀 Starting GoofyVidCreator Web App...")
    print("📂 Working directory:", frontend_dir)
    print("🌐 Open http://localhost:8000 in your browser")
    print("📖 API docs available at http://localhost:8000/docs")
    print("")
    print("Press Ctrl+C to stop the server")
    print("")
    
    # Import and run the FastAPI app from server.py
    from server import app
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
