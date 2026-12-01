"""Minimal HTTP CONNECT proxy for the RSS batch on AutoDL: tunnels HTTPS to OpenAI's hosts only.

Bound to 127.0.0.1 on the laptop; the AutoDL containers reach it through a reverse SSH tunnel
(ssh -R <port>:127.0.0.1:<port>), so Codex there can call the OpenAI API, which AutoDL cannot reach directly.
Any other host gets 403.
"""

import asyncio
import sys

ALLOW = {"api.openai.com", "chatgpt.com", "auth.openai.com", "ab.chatgpt.com",
         "generativelanguage.googleapis.com",  # Gemini API (user approved 2026-11-04)
         "openaiisshit.azure-api.net"}  # Azure OpenAI gateway (user provided 2026-11-05)


async def pipe(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


async def handle(cr, cw):
    try:
        line = (await cr.readline()).decode()
        while (await cr.readline()) not in (b"\r\n", b""):
            pass
        method, target, _ = line.split()
        host, port = target.rsplit(":", 1)
        if method != "CONNECT" or host not in ALLOW:
            cw.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
            await cw.drain()
            cw.close()
            return
        ur, uw = await asyncio.open_connection(host, int(port))
        cw.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await cw.drain()
        await asyncio.gather(pipe(cr, uw), pipe(ur, cw))
    except Exception:
        try:
            cw.close()
        except Exception:
            pass


async def main(port):
    server = await asyncio.start_server(handle, "127.0.0.1", port)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 18888))
