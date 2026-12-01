"""TCP balancer on an AutoDL host (2026-11-06): listen on 127.0.0.1:18888 (the agents' proxy address) and spread
connections over several reverse tunnels to the laptop proxy (ports 18891..), fewest open connections first.
The AutoDL SSH gateway limits each TCP connection to ~40 KB/s; one tunnel for all agents starved the API calls."""
import asyncio, sys
LISTEN = 18888; PORTS = [int(p) for p in sys.argv[1:]] or [18891, 18892, 18893, 18894]
active = {p: 0 for p in PORTS}

async def pipe(r, w):
    try:
        while True:
            b = await r.read(65536)
            if not b: break
            w.write(b); await w.drain()
    except Exception: pass
    finally:
        try: w.close()
        except Exception: pass

async def handle(cr, cw):
    for p in sorted(PORTS, key=lambda q: active[q]):
        try:
            ur, uw = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", p), 5); break
        except Exception: continue
    else:
        cw.close(); return
    active[p] += 1
    try: await asyncio.gather(pipe(cr, uw), pipe(ur, cw))
    finally: active[p] -= 1

async def main():
    s = await asyncio.start_server(handle, "127.0.0.1", LISTEN)
    async with s: await s.serve_forever()
asyncio.run(main())
