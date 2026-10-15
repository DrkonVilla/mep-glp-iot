"""WebSocket Server for EXPOSIS 2026 Digital Twin Gateway.

Broadcasts normalized TwinSnapshot JSON payloads to connected frontend clients (e.g. React/Three.js).
Handles multi-client lifecycle, graceful disconnections, and dispatches incoming control events.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Awaitable, Callable, Dict, Optional, Set

try:
    from websockets.asyncio.server import serve, Server as WebSocketServer
except ImportError:
    from websockets.server import serve, WebSocketServer

from websockets.exceptions import ConnectionClosed

from exposis_twin.gateway.twin_state import TwinSnapshot

logger = logging.getLogger(__name__)


class TwinWebSocketServer:
    """Asynchronous WebSocket server broadcasting twin state snapshots."""

    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8765,
        on_client_message: Optional[Callable[[Any, Dict[str, Any]], Awaitable[None]]] = None,
    ) -> None:
        self.host = host
        self.port = port
        self.on_client_message = on_client_message
        self.connected_clients: Set[Any] = set()
        self._server: Optional[WebSocketServer] = None
        self._is_running: bool = False

    async def start(self) -> None:
        """Start listening for incoming WebSocket connections."""
        self._server = await serve(self._handler, self.host, self.port)
        self._is_running = True
        logger.info("TwinWebSocketServer listening on ws://%s:%d", self.host, self.port)

    async def stop(self) -> None:
        """Close server and disconnect all connected clients."""
        self._is_running = False
        if self._server:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

        if self.connected_clients:
            close_tasks = [client.close() for client in list(self.connected_clients)]
            await asyncio.gather(*close_tasks, return_exceptions=True)
            self.connected_clients.clear()
        logger.info("TwinWebSocketServer stopped")

    async def broadcast(self, snapshot: TwinSnapshot) -> None:
        """Broadcast a TwinSnapshot dictionary to all connected clients."""
        if not self.connected_clients:
            return

        payload_json = json.dumps(snapshot.to_dict())
        stale_clients = []

        for client in list(self.connected_clients):
            try:
                await client.send(payload_json)
            except Exception as e:
                logger.debug("Failed to send snapshot to client: %s", e)
                stale_clients.append(client)

        for client in stale_clients:
            self.connected_clients.discard(client)

    async def send_to(self, client: Any, data: Dict[str, Any]) -> None:
        """Send a JSON message to a single specific client."""
        try:
            await client.send(json.dumps(data))
        except Exception as e:
            logger.debug("Failed to send message to client: %s", e)
            self.connected_clients.discard(client)

    async def _handler(self, websocket: Any) -> None:
        """Handle individual client connection lifecycle."""
        self.connected_clients.add(websocket)
        logger.debug("New client connected: %s (total: %d)", websocket.remote_address, len(self.connected_clients))
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                except Exception as e:
                    logger.warning("Invalid JSON from client %s: %s", websocket.remote_address, e)
                    await self.send_to(websocket, {"type": "error", "message": "Invalid JSON format"})
                    continue

                if self.on_client_message:
                    await self.on_client_message(websocket, data)
        except ConnectionClosed:
            logger.debug("Client connection closed: %s", websocket.remote_address)
        finally:
            self.connected_clients.discard(websocket)
            logger.debug("Client removed: %s (total: %d)", websocket.remote_address, len(self.connected_clients))
