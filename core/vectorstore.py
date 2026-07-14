from __future__ import annotations
import os
from core.logging import log
from qdrant_client import QdrantClient, models

class VectorStore:
    def __init__(
        self,
        host: str,
        collection: str,
        dim: int,
        grpc_port: int = 6334,
        rest_port: int = 6333,
        distance: models.Distance = models.Distance.COSINE,
        api_key: str | None = None,
    ):
        # gRPC로 통신
        self.client = QdrantClient(
            host=host,
            port=rest_port,        # 일부 admin 호출은 REST를 타므로 함께 지정
            grpc_port=grpc_port,
            prefer_grpc=True,      # ← 핵심: 지원되는 연산은 gRPC로
            api_key=api_key,
        )
        self.collection = collection
        self.dim = dim
        self.distance = distance
        self._ensure_collection()

    def _ensure_collection(self) -> None:
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=models.VectorParams(size=self.dim, distance=self.distance),
            )

    def upsert(self, points: list[tuple[str | int, list[float], dict]]) -> None:
        self.client.upsert(
            collection_name=self.collection,
            points=[
                models.PointStruct(id=pid, vector=vec, payload=payload)
                for pid, vec, payload in points
            ],
        )

    def search(
        self,
        vector: list[float],
        limit: int = 5,
        query_filter: models.Filter | None = None,
    ):
        res = self.client.query_points(
            collection_name=self.collection,
            query=vector,
            limit=limit,
            query_filter=query_filter,
            with_payload=True,
        )
        return res.points

    def close(self) -> None:
        self.client.close()        # gRPC 채널 정리

    def ping(self) -> bool:
        try:
            collections = self.client.get_collections()
            log.info(f"Qdrant Collections: {collections}")
            return True
        except Exception as e:
            log.error(f"Qdrant Connection Error: {e}")
            return False
