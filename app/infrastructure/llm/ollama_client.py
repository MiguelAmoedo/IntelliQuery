import httpx
from typing import List, Dict, Optional, AsyncGenerator
from app.core.config.settings import get_settings
from app.core.logging.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()


class OllamaClient:
    """Cliente HTTP para comunicação com Ollama."""

    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.embedding_model = settings.OLLAMA_EMBEDDING_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT
        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> AsyncGenerator[str, None]:
        """Gera texto usando o modelo Ollama."""

        payload = {
            "model": self.model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": stream,
        }

        if system_prompt:
            payload["system"] = system_prompt

        if max_tokens:
            payload["options"] = {"num_predict": max_tokens}

        try:
            logger.info("Generating text with Ollama", model=self.model)

            async with self.client.stream(
                "POST", f"{self.base_url}/api/generate", json=payload
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.strip():
                        import json

                        try:
                            data = json.loads(line)
                            if "response" in data:
                                yield data["response"]
                            if data.get("done", False):
                                break
                        except json.JSONDecodeError:
                            continue

        except httpx.HTTPError as e:
            logger.error("Ollama HTTP error", error=str(e))
            raise
        except Exception as e:
            logger.error("Ollama generation error", error=str(e))
            raise

    async def generate_chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> AsyncGenerator[str, None]:
        """Gera resposta em formato de chat."""

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": stream,
        }

        if max_tokens:
            payload["options"] = {"num_predict": max_tokens}

        try:
            logger.info("Generating chat response", model=self.model)

            async with self.client.stream(
                "POST", f"{self.base_url}/api/chat", json=payload
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if line.strip():
                        import json

                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                yield data["message"]["content"]
                            if data.get("done", False):
                                break
                        except json.JSONDecodeError:
                            continue

        except Exception as e:
            logger.error("Ollama chat error", error=str(e))
            raise

    async def generate_embedding(self, text: str) -> List[float]:
        """Gera embedding para o texto usando modelo de embeddings."""

        payload = {"model": self.embedding_model, "prompt": text}

        try:
            logger.info("Generating embedding", model=self.embedding_model)

            response = await self.client.post(
                f"{self.base_url}/api/embeddings", json=payload
            )
            response.raise_for_status()

            data = response.json()
            embedding = data.get("embedding", [])

            if not embedding:
                raise ValueError("Empty embedding received from Ollama")

            return embedding

        except Exception as e:
            logger.error("Embedding generation error", error=str(e))
            raise

    async def generate_embeddings_batch(
        self, texts: List[str]
    ) -> List[List[float]]:
        """Gera embeddings em batch."""
        embeddings = []
        for text in texts:
            embedding = await self.generate_embedding(text)
            embeddings.append(embedding)
        return embeddings

    async def list_models(self) -> List[Dict]:
        """Lista modelos disponíveis no Ollama."""

        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])

        except Exception as e:
            logger.error("Failed to list Ollama models", error=str(e))
            return []

    async def health_check(self) -> bool:
        """Verifica se o Ollama está disponível."""

        try:
            response = await self.client.get(
                f"{self.base_url}/api/tags", timeout=5.0
            )
            return response.status_code == 200
        except:
            return False

    async def close(self):
        """Fecha a conexão HTTP."""
        await self.client.aclose()
