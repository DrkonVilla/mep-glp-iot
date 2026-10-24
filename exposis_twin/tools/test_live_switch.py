import asyncio
import json
import websockets

async def main():
    async with websockets.connect("ws://127.0.0.1:8765") as ws:
        init = json.loads(await ws.recv())
        print("Initial:", init.get("source"), init.get("deviceId"))
        
        # Send control
        cmd = {"type": "control", "action": "setMode", "value": "LIVE"}
        await ws.send(json.dumps(cmd))
        print("Sent setMode LIVE")
        
        for i in range(10):
            raw = await ws.recv()
            data = json.loads(raw)
            print(f"[{i}] source={data.get('source')} device={data.get('deviceId')} mq2={data.get('sensors', {}).get('mq2')}")
            if data.get("source") == "LIVE":
                print("SUCCESSFULLY IN LIVE MODE!")
                break

if __name__ == "__main__":
    asyncio.run(main())
