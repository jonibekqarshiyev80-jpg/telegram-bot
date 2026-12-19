import asyncio
import json
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_questions() -> dict[str, list[dict]]:
    questions_path = BASE_DIR / "questions.json"
    with questions_path.open(encoding="utf-8") as file:
        subjects = json.load(file)

    if not isinstance(subjects, dict) or not subjects:
        raise ValueError("questions.json kamida bitta fan ro'yxatini o'z ichiga olishi kerak.")

    for subject, questions in subjects.items():
        if not isinstance(questions, list) or not questions:
            raise ValueError(f"{subject} fanida kamida bitta savol bo'lishi kerak.")
        for question in questions:
            options = question.get("options")
            answer = question.get("answer")
            if (
                not isinstance(question.get("question"), str)
                or not isinstance(options, list)
                or len(options) < 2
                or not all(isinstance(option, str) for option in options)
                or not isinstance(answer, int)
                or isinstance(answer, bool)
                or not 0 <= answer < len(options)
            ):
                raise ValueError(f"{subject} fanidagi savol formati noto'g'ri: {question!r}")
    return subjects


SUBJECTS = load_questions()
dp = Dispatcher()
sessions: dict[int, dict] = {}
SUBJECT_BUTTONS = {
    "📐 Matematika": "Matematika",
    "📜 Tarix": "Tarix",
    "📖 Ona tili": "Ona tili",
}


def subjects_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=button_text)]
            for button_text in SUBJECT_BUTTONS
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Fan tanlang",
    )


def question_view(user_id: int) -> tuple[str, InlineKeyboardMarkup]:
    session = sessions[user_id]
    questions = SUBJECTS[session["subject"]]
    question_index = session["question_index"]
    question = questions[question_index]
    options = [
        [
            InlineKeyboardButton(
                text=option,
                callback_data=f"answer:{question_index}:{option_index}",
            )
        ]
        for option_index, option in enumerate(question["options"])
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=options)
    text = (
        f"📚 {session['subject']} — savol {question_index + 1}/{len(questions)}\n\n"
        f"{question['question']}"
    )
    return text, keyboard


async def show_question(target: Message, user_id: int) -> None:
    text, keyboard = question_view(user_id)
    await target.answer(text, reply_markup=keyboard)


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Assalomu alaykum! Pastdagi menyudan fan tanlang:",
        reply_markup=subjects_keyboard(),
    )


@dp.message(F.text.in_(SUBJECT_BUTTONS))
async def choose_subject(message: Message) -> None:
    subject = SUBJECT_BUTTONS[message.text]
    sessions[message.from_user.id] = {
        "subject": subject,
        "question_index": 0,
        "score": 0,
    }
    await show_question(message, message.from_user.id)


@dp.callback_query(F.data.startswith("answer:"))
async def answer_question(callback: CallbackQuery) -> None:
    session = sessions.get(callback.from_user.id)
    if session is None:
        await callback.answer("Testni boshlash uchun /start bosing.", show_alert=True)
        return

    try:
        _, question_index_text, option_index_text = callback.data.split(":")
        question_index = int(question_index_text)
        option_index = int(option_index_text)
    except ValueError:
        await callback.answer("Javobni aniqlab bo'lmadi.", show_alert=True)
        return

    if question_index != session["question_index"]:
        await callback.answer("Bu savolga javob berilgan yoki test yangilangan.", show_alert=True)
        return

    question = SUBJECTS[session["subject"]][question_index]
    if not 0 <= option_index < len(question["options"]):
        await callback.answer("Bunday javob varianti yo'q.", show_alert=True)
        return

    is_correct = option_index == question["answer"]
    if is_correct:
        session["score"] += 1
        feedback = "✅ To'g'ri javob!"
    else:
        correct_option = question["options"][question["answer"]]
        feedback = f"❌ Noto'g'ri. To'g'ri javob: {correct_option}"

    session["question_index"] += 1
    questions = SUBJECTS[session["subject"]]
    if session["question_index"] == len(questions):
        result = (
            f"{feedback}\n\nTest yakunlandi!\n"
            f"Natija: {session['score']}/{len(questions)}"
        )
        await callback.answer()
        await callback.message.edit_text(result)
        await callback.message.answer(
            "Yangi test boshlash uchun pastdagi menyudan fan tanlang:",
            reply_markup=subjects_keyboard(),
        )
        sessions.pop(callback.from_user.id, None)
    else:
        await callback.answer(feedback)
        next_question, keyboard = question_view(callback.from_user.id)
        await callback.message.edit_text(next_question, reply_markup=keyboard)


async def main() -> None:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN topilmadi. .env fayliga Telegram bot tokenini kiriting.")

    proxy = next(
        (
            os.getenv(name)
            for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy")
            if os.getenv(name)
        ),
        None,
    )
    bot = Bot(token=token, session=AiohttpSession(proxy=proxy))
    retry_delay = 1
    try:
        while True:
            try:
                await dp.start_polling(bot)
                break
            except TelegramNetworkError as error:
                logger.warning(
                    "Telegram ulanishi xatosi (%s). %s soniyadan keyin qayta urinaman.",
                    type(error).__name__,
                    retry_delay,
                )
                await asyncio.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 60)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ValueError, OSError) as error:
        logger.error("Bot ishga tushmadi: %s", error)
        raise
