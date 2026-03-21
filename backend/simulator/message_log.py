import uuid
from collections import deque
from datetime import datetime, timezone

from backend.database import async_session_factory
from backend.db.models import MessageLog


class MessageRingBuffer:
    """In-memory ring buffer for recent OCPP messages per connection.

    Also writes each message to the DB asynchronously.
    """

    def __init__(self, connection_id: str, station_id: str, max_size: int = 200):
        self.connection_id = connection_id
        self.station_id = station_id
        self._buffer: deque[dict] = deque(maxlen=max_size)

    async def log(
        self,
        direction: str,
        action: str,
        message_id: str,
        payload: dict,
        raw: dict | None = None,
        session_id: str | None = None,
    ):
        entry = {
            "id": str(uuid.uuid4()),
            "direction": direction,
            "action": action,
            "message_id": message_id,
            "payload": payload,
            "raw": raw or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
        }
        self._buffer.appendleft(entry)

        # Write to DB (fire-and-forget, don't block the OCPP flow)
        try:
            async with async_session_factory() as db:
                db.add(MessageLog(
                    connection_id=uuid.UUID(self.connection_id),
                    session_id=uuid.UUID(session_id) if session_id else None,
                    station_id=self.station_id,
                    direction=direction,
                    action=action,
                    message_id=message_id,
                    payload=payload,
                    raw=raw or {},
                ))
                await db.commit()
        except Exception:
            pass  # Don't let DB errors kill the OCPP flow

    def get_recent(
        self,
        limit: int = 50,
        action: str | None = None,
        direction: str | None = None,
    ) -> list[dict]:
        results = []
        for entry in self._buffer:
            if action and entry["action"] != action:
                continue
            if direction and entry["direction"] != direction:
                continue
            results.append(entry)
            if len(results) >= limit:
                break
        return results
