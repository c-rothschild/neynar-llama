#!/usr/bin/env python3
"""
Development server runner for the Neynar RAG Agent API
"""

import os
import sys
import uvicorn
from pathlib import Path

def main():
    # Add the backend directory to Python path
    backend_dir = Path(__file__).parent
    sys.path.insert(0, str(backend_dir))
    
    # Set environment variables for development
    os.environ.setdefault('PORT', '8000')
    os.environ.setdefault('NEYNAR_RAG_PERSIST', str(backend_dir / 'storage'))
    
    # Run the development server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=int(os.environ['PORT']),
        reload=True,
        log_level="info",
        reload_dirs=[str(backend_dir)]
    )

if __name__ == "__main__":
    main()
