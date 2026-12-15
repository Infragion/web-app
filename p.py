import asyncio
import base64
import hashlib
import ssl

TARGET_HOST = "divine-scene-d9ac.egorbugor161.workers.dev"
TARGET_PORT = 443
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

async def pipe(reader, writer):
    try:
        while True:
            data = await reader.read(16384)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass

async def handle_client(c_reader, c_writer):
    try:
        raw_req = await asyncio.wait_for(c_reader.readuntil(b"\r\n\r\n"), timeout=10)
    except Exception:
        c_writer.close()
        return

    headers = {}
    lines = raw_req.decode("latin1").split("\r\n")
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()

    if headers.get("upgrade", "").lower() != "websocket":
        resp = b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK"
        c_writer.write(resp)
        await c_writer.drain()
        c_writer.close()
        return

    ws_key = headers.get("sec-websocket-key", "")
    accept_key = base64.b64encode(hashlib.sha1((ws_key + GUID).encode()).digest()).decode()

    ctx = ssl.create_default_context()
    try:
        w_reader, w_writer = await asyncio.open_connection(TARGET_HOST, TARGET_PORT, ssl=ctx, server_hostname=TARGET_HOST)
    except Exception:
        c_writer.close()
        return

    ws_req = (
        f"GET /ws HTTP/1.1\r\n"
        f"Host: {TARGET_HOST}\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {ws_key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n\r\n"
    ).encode("latin1")
    w_writer.write(ws_req)
    await w_writer.drain()

    try:
        w_resp = await asyncio.wait_for(w_reader.readuntil(b"\r\n\r\n"), timeout=10)
    except Exception:
        c_writer.close()
        w_writer.close()
        return

    if b"101 " not in w_resp.split(b"\r\n")[0]:
        c_writer.close()
        w_writer.close()
        return

    c_resp = (
        f"HTTP/1.1 101 Switching Protocols\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Sec-WebSocket-Accept: {accept_key}\r\n\r\n"
    ).encode("latin1")
    c_writer.write(c_resp)
    await c_writer.drain()

    await asyncio.gather(pipe(c_reader, w_writer), pipe(w_reader, c_writer))

async def main():
    server = await asyncio.start_server(handle_client, "0.0.0.0", 8080)
    async with server:
        await server.serve_forever()

asyncio.run(main())
