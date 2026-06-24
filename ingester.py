import asyncio
import asyncpg
from openai import OpenAI
import os
from dotenv import load_dotenv
import json
from pgvector.asyncpg import register_vector
import numpy as np

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


# Cut text into chunks
def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks


# Get OpenAI Embedding
def get_embedding(text: str) -> list[float]:
    response = client.embeddings.create(model="text-embedding-3-small", input=text)
    return response.data[0].embedding


# Save chunk + embedding in pgvector
async def save_chunk(conn, content: str, embedding: list[float], metadata: dict):
    await register_vector(conn)
    await conn.execute(
        """
        INSERT INTO documents (content, embedding, metadata)
        VALUES ($1, $2, $3)
        """,
        content,
        np.array(embedding),
        json.dumps(metadata),
    )


# Main ingest function
async def ingest_text(text: str, source: str = "manual"):
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    chunks = chunk_text(text)

    for i, chunk in enumerate(chunks):
        embedding = get_embedding(chunk)
        await save_chunk(conn, chunk, embedding, {"source": source, "chunk_index": i})
        print(f"Saved chunk {i + 1}/{len(chunks)}")

    await conn.close()


# test
if __name__ == "__main__":
    test_text = test_text = """
Стоматологічна клініка Віта Дент.

Наші послуги та ціни:
- Лікування карієсу — 800 грн
- Видалення зуба — 600 грн
- Відбілювання Zoom — 3000 грн
- Чистка зубів — 500 грн
- Імплантація — 15000 грн

Графік роботи:
Понеділок-п'ятниця: 9:00-19:00
Субота: 10:00-16:00
Неділя: вихідний

Контакти:
Адреса: вул. Головна 15, Біла Церква
Телефон: +380 67 123 4567
Email: info@vitadent.ua

Часті питання:
Чи боляче лікувати карієс? Ні, ми використовуємо сучасну анестезію.
Чи приймаєте дітей? Так, є дитячий стоматолог.
Чи можна записатись онлайн? Так, через сайт або Telegram бот.

Лікарі:
- Іваненко Петро - терапевт, 15 років досвіду
- Сидоренко Марія - хірург, 10 років досвіду
- Коваленко Олена - дитячий стоматолог, 8 років досвіду
"""
    asyncio.run(ingest_text(test_text, source="vita_dent"))
