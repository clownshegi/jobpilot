import psycopg
from pgvector.psycopg import register_vector_async
from psycopg import sql
from psycopg_pool import AsyncConnectionPool


async def ensure_schema(database_url: str, schema: str, dimensions: int) -> None:
    """
    Creates the service's schema and table if they are missing. Idempotent, runs on startup.

    The vector size is fixed by the embedding model, so switching to a model with another size
    needs a re-index: the table is checked and a clear error is raised instead of failing on insert.
    """
    async with await psycopg.AsyncConnection.connect(database_url, autocommit=True) as conn:
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        await conn.execute(sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(schema)))
        await conn.execute(
            sql.SQL(
                """
                CREATE TABLE IF NOT EXISTS {table} (
                    vacancy_id   bigint PRIMARY KEY,
                    model        text        NOT NULL,
                    content_hash char(64)    NOT NULL,
                    embedding    vector({dimensions}) NOT NULL,
                    updated_at   timestamptz NOT NULL DEFAULT now()
                )
                """
            ).format(table=sql.Identifier(schema, "vacancy_embeddings"), dimensions=sql.Literal(dimensions))
        )
        await conn.execute(
            sql.SQL(
                "CREATE INDEX IF NOT EXISTS vacancy_embeddings_hnsw ON {table} "
                "USING hnsw (embedding vector_cosine_ops)"
            ).format(table=sql.Identifier(schema, "vacancy_embeddings"))
        )

        cursor = await conn.execute(
            """
            SELECT format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute a
            WHERE a.attrelid = %s::regclass AND a.attname = 'embedding'
            """,
            (f'"{schema}".vacancy_embeddings',),
        )
        row = await cursor.fetchone()
        if row is None or row[0] != f"vector({dimensions})":
            raise RuntimeError(
                f'"{schema}".vacancy_embeddings stores {row[0] if row else "no"} embeddings, but the model '
                f"produces vector({dimensions}). Drop the table to re-index with the new model."
            )


async def create_pool(database_url: str) -> AsyncConnectionPool:
    async def configure(conn: psycopg.AsyncConnection) -> None:
        await register_vector_async(conn)
        await conn.set_autocommit(True)

    pool = AsyncConnectionPool(database_url, min_size=1, max_size=5, configure=configure, open=False)
    await pool.open(wait=True)
    return pool
