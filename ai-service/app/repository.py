from dataclasses import dataclass

import numpy as np
from psycopg import sql
from psycopg_pool import AsyncConnectionPool


@dataclass(frozen=True)
class StoredEmbedding:
    vacancy_id: int
    model: str
    content_hash: str
    embedding: list[float]


@dataclass(frozen=True)
class Neighbour:
    vacancy_id: int
    similarity: float


class VacancyEmbeddings:
    """
    Vacancy embeddings in Postgres (pgvector).

    Vacancy ids are Laravel's; this service stores no user data.
    """

    def __init__(self, pool: AsyncConnectionPool, schema: str) -> None:
        self._pool = pool
        self._table = sql.Identifier(schema, "vacancy_embeddings")

    async def find(self, vacancy_id: int) -> StoredEmbedding | None:
        query = sql.SQL("SELECT vacancy_id, model, content_hash, embedding FROM {} WHERE vacancy_id = %s")
        async with self._pool.connection() as conn:
            cursor = await conn.execute(query.format(self._table), (vacancy_id,))
            row = await cursor.fetchone()

        if row is None:
            return None
        return StoredEmbedding(row[0], row[1], row[2], [float(value) for value in row[3].to_list()])

    async def save(self, vacancy_id: int, model: str, content_hash: str, embedding: list[float]) -> None:
        query = sql.SQL(
            """
            INSERT INTO {} (vacancy_id, model, content_hash, embedding, updated_at)
            VALUES (%s, %s, %s, %s, now())
            ON CONFLICT (vacancy_id) DO UPDATE
            SET model = EXCLUDED.model, content_hash = EXCLUDED.content_hash,
                embedding = EXCLUDED.embedding, updated_at = now()
            """
        )
        async with self._pool.connection() as conn:
            await conn.execute(
                query.format(self._table), (vacancy_id, model, content_hash, np.array(embedding))
            )

    async def delete(self, vacancy_id: int) -> bool:
        query = sql.SQL("DELETE FROM {} WHERE vacancy_id = %s")
        async with self._pool.connection() as conn:
            cursor = await conn.execute(query.format(self._table), (vacancy_id,))
            return cursor.rowcount > 0

    async def nearest(self, embedding: list[float], vacancy_ids: list[int], limit: int) -> list[Neighbour]:
        """
        Cosine-nearest vacancies among `vacancy_ids`. The caller passes the ids it is allowed to see,
        which keeps per-user scoping in Laravel, where the users live.
        """
        query = sql.SQL(
            """
            SELECT vacancy_id, 1 - (embedding <=> %s) AS similarity
            FROM {}
            WHERE vacancy_id = ANY(%s)
            ORDER BY embedding <=> %s
            LIMIT %s
            """
        )
        vector = np.array(embedding)
        async with self._pool.connection() as conn:
            cursor = await conn.execute(query.format(self._table), (vector, vacancy_ids, vector, limit))
            rows = await cursor.fetchall()

        return [Neighbour(int(row[0]), float(row[1])) for row in rows]
