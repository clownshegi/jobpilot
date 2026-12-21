"""
`python -m app [--host 0.0.0.0] [--port 8100]`: runs the service with uvicorn.

Psycopg's async driver cannot use Windows' default ProactorEventLoop, so the server
always runs on a SelectorEventLoop. On Linux (Docker, CI) this changes nothing.
"""

import argparse
import asyncio

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8100)
    args = parser.parse_args()

    server = uvicorn.Server(uvicorn.Config("app.main:app", host=args.host, port=args.port))
    asyncio.run(server.serve(), loop_factory=asyncio.SelectorEventLoop)


if __name__ == "__main__":
    main()
