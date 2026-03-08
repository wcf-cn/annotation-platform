"""WebSocket connection manager."""

import json
from typing import Any, Optional
from collections import defaultdict

from fastapi import WebSocket

from app.core.logging import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections.

    Supports:
    - User-based connections (user can have multiple tabs/devices)
    - Project-based rooms (users in same project receive updates)
    """

    def __init__(self):
        # user_id -> set of WebSocket connections
        self._user_connections: dict[str, set[WebSocket]] = defaultdict(set)
        # project_id -> set of user_ids
        self._project_rooms: dict[str, set[str]] = defaultdict(set)
        # websocket -> user_id mapping
        self._connection_user: dict[WebSocket, str] = {}

    async def connect(self, websocket: WebSocket, user_id: str) -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self._user_connections[user_id].add(websocket)
        self._connection_user[websocket] = user_id
        logger.info(f"WebSocket connected for user {user_id}")

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        user_id = self._connection_user.pop(websocket, None)
        if user_id:
            self._user_connections[user_id].discard(websocket)
            # Remove from all project rooms
            for project_id in list(self._project_rooms.keys()):
                self._project_rooms[project_id].discard(user_id)
            logger.info(f"WebSocket disconnected for user {user_id}")

    def join_project(self, user_id: str, project_id: str) -> None:
        """Add user to a project room."""
        self._project_rooms[project_id].add(user_id)
        logger.debug(f"User {user_id} joined project {project_id}")

    def leave_project(self, user_id: str, project_id: str) -> None:
        """Remove user from a project room."""
        self._project_rooms[project_id].discard(user_id)
        logger.debug(f"User {user_id} left project {project_id}")

    async def send_to_user(self, user_id: str, event: str, data: dict[str, Any]) -> None:
        """Send a message to all connections of a specific user."""
        connections = self._user_connections.get(user_id, set())
        message = json.dumps({"event": event, "data": data})

        disconnected = set()
        for connection in connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.warning(f"Failed to send to user {user_id}: {e}")
                disconnected.add(connection)

        # Clean up disconnected connections
        for conn in disconnected:
            self.disconnect(conn)

    async def send_to_project(self, project_id: str, event: str, data: dict[str, Any]) -> None:
        """Send a message to all users in a project room."""
        user_ids = self._project_rooms.get(project_id, set())
        for user_id in user_ids:
            await self.send_to_user(user_id, event, data)

    async def broadcast(self, event: str, data: dict[str, Any]) -> None:
        """Broadcast a message to all connected users."""
        for user_id in list(self._user_connections.keys()):
            await self.send_to_user(user_id, event, data)

    def get_user_count(self) -> int:
        """Get number of connected users."""
        return len(self._user_connections)

    def get_project_user_count(self, project_id: str) -> int:
        """Get number of users in a project room."""
        return len(self._project_rooms.get(project_id, set()))


# Global connection manager
manager = ConnectionManager()
