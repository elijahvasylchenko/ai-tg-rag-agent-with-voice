import asyncpg
import os
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv
from ingester import ingest_text

load_dotenv()

router = Router()

ADMIN_IDS = [int(id) for id in os.getenv("ADMIN_IDS", "").split(",")]
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")


# FSM States
class AdminStates(StatesGroup):
    waiting_password = State()
    waiting_add_text = State()
    waiting_delete_id = State()
    waiting_upload = State()


# Check if user is admin
def is_admin(message: Message) -> bool:
    return message.from_user.id in ADMIN_IDS


# /add command
@router.message(Command("add"))
async def cmd_add(message: Message, state: FSMContext):
    if not is_admin(message):
        await message.answer("⛔ Access denied")
        return
    await state.set_state(AdminStates.waiting_password)
    await state.update_data(pending_command="add")
    await message.answer("🔐 Enter password:")


# /delete command
@router.message(Command("delete"))
async def cmd_delete(message: Message, state: FSMContext):
    if not is_admin(message):
        await message.answer("⛔ Access denied")
        return
    await state.set_state(AdminStates.waiting_password)
    await state.update_data(pending_command="delete")
    await message.answer("🔐 Enter password:")


# /list command
@router.message(Command("list"))
async def cmd_list(message: Message, state: FSMContext):
    if not is_admin(message):
        await message.answer("⛔ Access denied")
        return
    await state.set_state(AdminStates.waiting_password)
    await state.update_data(pending_command="list")
    await message.answer("🔐 Enter password:")


# /clear command
@router.message(Command("clear"))
async def cmd_clear(message: Message, state: FSMContext):
    if not is_admin(message):
        await message.answer("⛔ Access denied")
        return
    await state.set_state(AdminStates.waiting_password)
    await state.update_data(pending_command="clear")
    await message.answer("🔐 Enter password:")


# /upload command
@router.message(Command("upload"))
async def cmd_upload(message: Message, state: FSMContext):
    if not is_admin(message):
        await message.answer("⛔ Access denied")
        return
    await state.set_state(AdminStates.waiting_password)
    await state.update_data(pending_command="upload")
    await message.answer("🔐 Enter password:")


# Handle password input
@router.message(AdminStates.waiting_password)
async def handle_password(message: Message, state: FSMContext):
    if message.text != ADMIN_PASSWORD:
        await message.answer("❌ Wrong password")
        await state.clear()
        return

    data = await state.get_data()
    command = data.get("pending_command")

    print(f"DEBUG: password correct, command={command}")  # ← add this

    if command == "list":
        await state.clear()
        print("DEBUG: calling list_chunks")  # ← add this
        await list_chunks(message)

    elif command == "add":
        await state.set_state(AdminStates.waiting_add_text)
        await message.answer("✅ Authenticated\n\nSend text to add to knowledge base:")

    elif command == "delete":
        await state.set_state(AdminStates.waiting_delete_id)
        await message.answer("✅ Authenticated\n\nSend chunk ID to delete:")

    elif command == "clear":
        await state.clear()
        await clear_chunks(message)

    elif command == "upload":
        await state.set_state(AdminStates.waiting_upload)
        await message.answer("✅ Authenticated\n\nSend your PDF or TXT file:")


# Handle text to add
@router.message(AdminStates.waiting_add_text)
async def handle_add_text(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("⏳ Adding to knowledge base...")
    await ingest_text(message.text, source="admin_manual")
    await message.answer("✅ Text added successfully!")


# Handle delete ID
@router.message(AdminStates.waiting_delete_id)
async def handle_delete_id(message: Message, state: FSMContext):
    await state.clear()
    try:
        chunk_id = int(message.text)
        conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
        await conn.execute("DELETE FROM documents WHERE id = $1", chunk_id)
        await conn.close()
        await message.answer(f"✅ Deleted chunk ID: {chunk_id}")
    except ValueError:
        await message.answer("❌ Invalid ID — send a number")


# Handle file upload
@router.message(AdminStates.waiting_upload, F.document)
async def handle_document(message: Message, state: FSMContext):
    await state.clear()
    doc = message.document
    file = await message.bot.get_file(doc.file_id)
    file_path = f"/tmp/{doc.file_name}"
    await message.bot.download_file(file.file_path, file_path)

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()

        await message.answer("⏳ Ingesting file...")
        await ingest_text(text, source=doc.file_name)
        await message.answer(
            f"✅ File <b>{doc.file_name}</b> added!", parse_mode="HTML"
        )
    except UnicodeDecodeError:
        await message.answer(
            "❌ Could not read file — only UTF-8 TXT supported for now"
        )
    finally:
        os.remove(file_path)


# List all chunks
async def list_chunks(message: Message):
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    rows = await conn.fetch(
        "SELECT id, content FROM documents ORDER BY id"
    )
    await conn.close()

    if not rows:
        await message.answer("📭 Knowledge base is empty")
        return

    for row in rows:
        await message.answer(
            f"<code>ID: {row['id']}</code>\n{row['content']}",
            parse_mode="HTML",
        )


# Clear all chunks
async def clear_chunks(message: Message):
    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
    await conn.execute("DELETE FROM documents")
    await conn.close()
    await message.answer("🗑️ Knowledge base cleared")
