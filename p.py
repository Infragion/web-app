import asyncio
import aiohttp
from aiohttp import web

TARGET = "wss://divine-scene-d9ac.egorbugor161.workers.dev"

async def handler(request):
    if request.headers.get("Upgrade", "").lower() != "websocket":
        return web.Response(text="OK")
    
    ws_server = web.WebSocketResponse()
    await ws_server.prepare(request)
    
    async with aiohttp.ClientSession() as session:
        async with session.ws_connect(TARGET) as ws_client:
            async def client_to_worker():
                try:
                    async for msg in ws_server:
                        if msg.type == aiohttp.WSMsgType.BINARY:
                            await ws_client.send_bytes(msg.data)
                except Exception:
                    pass

            async def worker_to_client():
                try:
                    async for msg in ws_client:
                        if msg.type == aiohttp.WSMsgType.BINARY:
                            await ws_server.send_bytes(msg.data)
                except Exception:
                    pass

            await asyncio.gather(client_to_worker(), worker_to_client())
    return ws_server

app = web.Application()
app.router.add_get("/{tail:.*}", handler)
web.run_app(app, port=8080)
