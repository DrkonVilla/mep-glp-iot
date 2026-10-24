import asyncio
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request
import websockets

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE_DIR = r"C:\Users\villa\.gemini\antigravity-ide\brain\174adc43-72bf-4663-8327-fbd345c869b6\scratch\chrome_profile_live"
ARTIFACT_DIR = r"C:\Users\villa\.gemini\antigravity-ide\brain\174adc43-72bf-4663-8327-fbd345c869b6"

class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self._next_id = 1
        self._pending = {}
        self.events = []
        self._reader_task = asyncio.create_task(self._reader())

    async def _reader(self):
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                msg_id = msg.get("id")
                if msg_id in self._pending:
                    fut = self._pending.pop(msg_id)
                    fut.set_result(msg)
                else:
                    self.events.append(msg)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print("CDP reader exception:", e, flush=True)

    async def send(self, method, params=None):
        msg_id = self._next_id
        self._next_id += 1
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        self._pending[msg_id] = fut
        req = {"id": msg_id, "method": method}
        if params:
            req["params"] = params
        await self.ws.send(json.dumps(req))
        return await fut

    async def eval(self, expr):
        res = await self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        return res.get("result", {}).get("result", {}).get("value")

    async def screenshot(self, filename):
        res = await self.send("Page.captureScreenshot", {"format": "png"})
        b64 = res["result"]["data"]
        data = base64.b64decode(b64)
        file_path = os.path.join(ARTIFACT_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(data)
        print(f"[SCREENSHOT] Saved: {filename} ({len(data)} bytes)", flush=True)
        return file_path

    async def close(self):
        self._reader_task.cancel()

async def main():
    os.makedirs(PROFILE_DIR, exist_ok=True)
    cmd = [
        CHROME_PATH,
        "--headless=new",
        "--remote-debugging-port=9222",
        "--window-size=1920,1080",
        "--disable-gpu",
        f"--user-data-dir={PROFILE_DIR}",
        "http://localhost:5173",
    ]
    proc = subprocess.Popen(cmd)

    try:
        ws_url = None
        for _ in range(25):
            await asyncio.sleep(0.4)
            try:
                with urllib.request.urlopen("http://127.0.0.1:9222/json") as resp:
                    tabs = json.loads(resp.read().decode())
                    for tab in tabs:
                        if tab.get("type") == "page":
                            ws_url = tab.get("webSocketDebuggerUrl")
                            break
                    if ws_url:
                        break
            except Exception:
                pass

        if not ws_url:
            raise RuntimeError("Failed to attach to Chrome CDP")

        print("[CDP] Connected to Chrome", flush=True)
        async with websockets.connect(ws_url, max_size=25_000_000) as cdp_ws:
            cdp = CDPClient(cdp_ws)
            await cdp.send("Page.enable")
            await cdp.send("Runtime.enable")
            
            # Wait 3.5s for WebSocket connection and Three.js canvas to render live frames
            await asyncio.sleep(3.5)

            # Check text content of page
            text = await cdp.eval("document.body.innerText")
            print("--- BODY SNIPPET ---")
            for line in text.splitlines():
                if any(k in line for k in ["LIVE", "ESP32", "Dispositivo", "Sensor", "CRUDO", "LÍNEA", "DELTA", "Ventilación"]):
                    print("  >", line)
            print("--------------------")

            # Capture top-aligned full resolution screenshot
            shot1 = await cdp.screenshot("exposis_live_esp32_01.png")
            print("Captured top screenshot:", shot1)

            # Scroll aside down slightly to see sensors and network clearly
            await cdp.eval("const aside = document.querySelector('aside'); if (aside) aside.scrollTop = 320;")
            await asyncio.sleep(0.5)
            shot2 = await cdp.screenshot("exposis_live_esp32_01_scrolled.png")
            print("Captured scrolled screenshot:", shot2)

            await cdp.close()

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()

if __name__ == "__main__":
    asyncio.run(main())
