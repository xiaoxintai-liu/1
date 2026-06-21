#!/usr/bin/env python3
"""
NiiView Segmentation API Server Launcher
"""
import sys
import argparse
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from app.config import settings


def main():
    parser = argparse.ArgumentParser(description="NiiView Segmentation API Server")
    parser.add_argument(
        "--host",
        type=str,
        default=settings.HOST,
        help=f"Host to bind to (default: {settings.HOST})"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=settings.PORT,
        help=f"Port to bind to (default: {settings.PORT})"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default=settings.LOG_LEVEL.lower(),
        choices=["debug", "info", "warning", "error", "critical"],
        help="Logging level"
    )

    args = parser.parse_args()

    print(f"""
╔══════════════════════════════════════════════════════════╗
║           NiiView Segmentation API Server                ║
╠══════════════════════════════════════════════════════════╣
║  Host:      {args.host:<20}                           ║
║  Port:      {args.port:<20}                           ║
║  Log Level: {args.log_level:<20}                           ║
╚══════════════════════════════════════════════════════════╝
    """)

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
        access_log=True
    )


if __name__ == "__main__":
    main()
