import json
from typing import Set, Dict
from uuid import UUID

from fastapi import WebSocket, WebSocketDisconnect

from app.infrastructure.cache.redis_cache import cache
from app.infrastructure.llm.ollama_client import OllamaClient
from app.core.logging.logger import get_logger

logger = get_logger(__name__)

# Gerenciamento de conexões ativas
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        if client_id not in self.active_connections:
            self.active_connections[client_id] = set()
        self.active_connections[client_id].add(websocket)
        logger.info("WebSocket connected", client_id=client_id)

    def disconnect(self, websocket: WebSocket, client_id: str):
        if client_id in self.active_connections:
            self.active_connections[client_id].discard(websocket)
            if not self.active_connections[client_id]:
                del self.active_connections[client_id]
        logger.info("WebSocket disconnected", client_id=client_id)

    async def send_message(self, message: dict, client_id: str):
        if client_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[client_id]:
                try:
                    await connection.send_json(message)
                except:
                    disconnected.append(connection)

            # Remove conexões quebradas
            for conn in disconnected:
                self.active_connections[client_id].discard(conn)


manager = ConnectionManager()


async def chat_websocket_endpoint(websocket: WebSocket, client_id: str):
    """Endpoint WebSocket para chat em tempo real."""
    await manager.connect(websocket, client_id)

    try:
        while True:
            # Recebe mensagem
            data = await websocket.receive_text()
            message = json.loads(data)

            action = message.get("action")

            if action == "query":
                await handle_query(websocket, message, client_id)
            elif action == "subscribe_document":
                await handle_document_subscription(websocket, message, client_id)
            else:
                await websocket.send_json({"error": "Unknown action"})

    except WebSocketDisconnect:
        manager.disconnect(websocket, client_id)
    except Exception as e:
        logger.error("WebSocket error", error=str(e), client_id=client_id)
        manager.disconnect(websocket, client_id)


async def handle_query(websocket: WebSocket, message: dict, client_id: str):
    """Processa uma query via WebSocket."""
    query = message.get("query", "")
    chat_id = message.get("chat_id")
    document_ids = message.get("document_ids", [])

    if not query:
        await websocket.send_json({"error": "Query is required"})
        return

    # Notifica que está processando
    await websocket.send_json({"type": "status", "status": "processing"})

    try:
        # Aqui você integraria com o use case de RAG
        # Por enquanto, envia uma resposta placeholder
        llm = OllamaClient()

        messages = [
            {"role": "system", "content": "Você é um assistente útil."},
            {"role": "user", "content": query},
        ]

        full_response = []
        async for chunk in llm.generate_chat(messages, stream=True):
            full_response.append(chunk)
            await websocket.send_json({"type": "chunk", "content": chunk})

        await websocket.send_json({
            "type": "complete",
            "content": "".join(full_response),
        })

    except Exception as e:
        logger.error("Query error", error=str(e))
        await websocket.send_json({"type": "error", "error": str(e)})


async def handle_document_subscription(websocket: WebSocket, message: dict, client_id: str):
    """Assina atualizações de processamento de documento."""
    document_id = message.get("document_id")

    if not document_id:
        await websocket.send_json({"error": "Document ID is required"})
        return

    # Inicia listener do Redis
    pubsub = await cache.subscribe(f"document:{document_id}")

    if not pubsub:
        await websocket.send_json({"error": "Failed to subscribe"})
        return

    await websocket.send_json({
        "type": "subscribed",
        "document_id": document_id,
    })

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                data = json.loads(message["data"])
                await websocket.send_json({
                    "type": "document_update",
                    "document_id": document_id,
                    "data": data,
                })
    except Exception as e:
        logger.error("Document subscription error", error=str(e))
