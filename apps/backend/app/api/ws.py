"""WebSocket API endpoints."""

from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.websocket import manager
from app.core.security import decode_token
from app.core.logging import get_logger

router = APIRouter(redirect_slashes=False)
logger = get_logger(__name__)


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token for authentication"),
    project_id: Optional[str] = Query(None, description="Project ID to join"),
):
    """
    WebSocket endpoint for real-time notifications.

    Authentication is done via JWT token in query parameter.

    Message format (JSON):
    {
        "event": "event_name",
        "data": { ... }
    }

    Client can send:
    - {"type": "join_project", "project_id": "uuid"}
    - {"type": "leave_project", "project_id": "uuid"}
    - {"type": "ping"}
    """
    # Authenticate user
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4001, reason="Invalid token")
            return
    except Exception as e:
        logger.warning(f"WebSocket auth failed: {e}")
        await websocket.close(code=4001, reason="Authentication failed")
        return

    # Connect
    await manager.connect(websocket, user_id)

    # Join initial project if provided
    if project_id:
        manager.join_project(user_id, project_id)

    try:
        # Send connection confirmation
        await websocket.send_json({
            "event": "connected",
            "data": {
                "user_id": user_id,
                "message": "Successfully connected to WebSocket",
            }
        })

        # Handle incoming messages
        while True:
            try:
                data = await websocket.receive_json()
                await _handle_message(websocket, user_id, data)
            except Exception as e:
                logger.debug(f"WebSocket message error: {e}")
                break

    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)


async def _handle_message(websocket: WebSocket, user_id: str, data: dict) -> None:
    """Handle incoming WebSocket message."""
    msg_type = data.get("type")

    if msg_type == "join_project":
        project_id = data.get("project_id")
        if project_id:
            manager.join_project(user_id, project_id)
            await websocket.send_json({
                "event": "joined_project",
                "data": {"project_id": project_id}
            })

    elif msg_type == "leave_project":
        project_id = data.get("project_id")
        if project_id:
            manager.leave_project(user_id, project_id)
            await websocket.send_json({
                "event": "left_project",
                "data": {"project_id": project_id}
            })

    elif msg_type == "ping":
        await websocket.send_json({
            "event": "pong",
            "data": {}
        })

    else:
        await websocket.send_json({
            "event": "error",
            "data": {"message": f"Unknown message type: {msg_type}"}
        })
