import asyncio
import anthropic
import os
from dotenv import load_dotenv
from retriever import search

load_dotenv()

claude = anthropic.Anthropic(api_key=os.getenv("ANTROPIC_API_KEY"))


async def answer_question(query: str) -> str:
    # 1. Find relevant chunks
    chunks = await search(query, limit=3)

    # 2. Build context
    context = "\n\n".join(
        [
            f"[Chunk {i + 1}, similarity {c['similarity']:.2f}]\n{c['content']}"
            for i, c in enumerate(chunks)
        ]
    )

    # 3. Build prompt for Claude
    system_prompt = """Ти асистент стоматологічної клініки Віта Дент.
    Відповідай українською мовою на основі наданого контексту.
    Якщо в контексті немає відповіді — скажи "На жаль, в мене немає цієї інформації, зателефонуйте в клініку".
    Будь коротким і конкретним."""

    user_prompt = f"""Контекст з бази знань:
    {context}
    Питання клієнта: {query}
    Дай відповідь."""

    # 4. Call Claude
    response = await asyncio.to_thread(
        claude.messages.create,
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )

    return response.content[0].text


if __name__ == "__main__":
    questions = [
        "Скільки коштує лікування карієсу?",
        "Коли ви працюєте в суботу?",
        "Чи робите ви тату?",
    ]

    for q in questions:
        print(f"\n🤔 {q}")
        answer = asyncio.run(answer_question(q))
        print(f"💬 {answer}")
        print("-" * 50)
