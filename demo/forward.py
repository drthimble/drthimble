"""127.0.0.1:<listen> -> an upstream host:port, so the screenshots show no address of a network.

Usage: forward.py HOST PORT LISTEN"""
import asyncio
import sys

HOST, PORT = sys.argv[1], int(sys.argv[2])
LISTEN = int(sys.argv[3]) if len(sys.argv) > 3 else 47300
async def pipe(r, w):
    try:
        while data := await r.read(65536):
            w.write(data); await w.drain()
    finally:
        w.close()
async def handle(cr, cw):
    ur, uw = await asyncio.open_connection(HOST, PORT)
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw), return_exceptions=True)
async def main():
    s = await asyncio.start_server(handle, "127.0.0.1", LISTEN)
    async with s:
        await s.serve_forever()
asyncio.run(main())
