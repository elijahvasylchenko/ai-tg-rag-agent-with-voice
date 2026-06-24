import asyncio
import asyncpg
from openai import OpenAI
import os
import json
from dotenv import load_dotenv
from pgvector.asyncpg import register_vector
import numpy as np

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def get_embedding(text: str) -> list[float]:
    response = client.embeddings.create(model="text-embedding-3-small", input=text)
    return response.data[0].embedding


async def search(query: str, limit: int = 3) -> list[dict]:
    query_embedding = get_embedding(query)

    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    await register_vector(conn)

    count = await conn.fetchval("SELECT COUNT(*) FROM documents")
    print(f"Total documents in DB: {count}")

    rows = await conn.fetch(
        """
        SELECT content, metadata,
               1 - (embedding <=> $1) as similarity
        FROM documents
        ORDER BY embedding <=> $1
        LIMIT $2
        """,
        np.array(query_embedding),
        limit,
    )

    print(f"Found {len(rows)} rows")
    await conn.close()

    return [
        {
            "content": row["content"],
            "metadata": json.loads(row["metadata"]),
            "similarity": row["similarity"],
        }
        for row in rows
    ]


if __name__ == "__main__":
    results = asyncio.run(search("лікування карієсу вартість"))
    for r in results:
        print(f"Similarity: {r['similarity']:.3f}")
        print(f"Content: {r['content'][:100]}")
        print("---")
