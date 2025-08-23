import asyncio
import logging
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.utils.markdown import bold
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

# Specific username allowed to start the game
ALLOWED_USERNAME = "iblameyan"

def escape_md(text):
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    return "".join(f"\\{char}" if char in special_chars else char for char in str(text))

question_data = [
    {
        "question": "What Do You Know About Kavarlos?",
        "answers": {
            "797": 3, "black sabbath": 3, "martyr": 3,
            "themis": 2, "28": 2, "august": 2,
            "zaigham": 1, "perlawanan": 1, "werent": 1, "drifting": 1
        }
    },
    {
        "question": "Who Are The Martyrs?",
        "answers": {
            "shaka": 1, "haztaf": 1, "altan": 1, "haikal": 1, "agan": 1,
            "nicholas": 1, "ghizal": 1, "arshad": 1, "keith": 1, "akhsan": 1,
            "ezra": 1, "rian": 1, "jaszlo": 1, "napis": 1, "sahiro": 1,
            "fauzan": 1, "depan": 1, "aka": 1
        }
    },
    {
        "question": "Who Is The Founder Of Kavarlos?",
        "answers": {
            "zaigham": 1, "kalil": 1, "kael": 1
        }
    }
]

games = {}
leaderboard = {}
game_state = {}

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode="MarkdownV2"))
dp = Dispatcher(storage=MemoryStorage())

async def is_user_admin(chat_id, user_id):
    try:
        chat_member = await bot.get_chat_member(chat_id, user_id)
        return chat_member.status in ["creator", "administrator"]
    except Exception as e:
        logger.error(f"Error checking admin status: {e}")
        return False

async def is_allowed_user(user_id):
    try:
        user = await bot.get_chat(user_id)
        return user.username == ALLOWED_USERNAME
    except Exception as e:
        logger.error(f"Error checking user permission: {e}")
        return False

def start_game_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Let's Start The Game!", callback_data="start_game")]]
    )

async def start_new_question(chat_id):
    try:
        question_index = game_state.get(chat_id, 0)

        if question_index >= len(question_data):
            await bot.send_message(chat_id, "All questions have been answered\\! Use /leaderboard to see the results\\.")
            return

        games[chat_id] = {
            "question": question_data[question_index]["question"],
            "answers": question_data[question_index]["answers"],
            "responses": {},
        }

        logger.info(f"Starting question {question_index + 1} in chat {chat_id}")
        
        num_answers = len(games[chat_id]["answers"])
        
        await bot.send_message(
            chat_id,
            f"{bold(escape_md(games[chat_id]['question']))}\n"
            + "\n".join([f"{i}\\." for i in range(1, num_answers + 1)])
        )
    except Exception as e:
        logger.error(f"Error in start_new_question: {e}")
        await bot.send_message(chat_id, "An error occurred when starting a new question\\.")

async def stopgame(chat_id, auto_next=False):
    try:
        if chat_id in games:
            logger.info(f"Ending question in chat {chat_id}")
            await bot.send_message(chat_id, "Game question has ended\\!")
            del games[chat_id]

            if auto_next:
                game_state[chat_id] += 1
                await start_new_question(chat_id)
    except Exception as e:
        logger.error(f"Error in stopgame: {e}")
        await bot.send_message(chat_id, "An error occurred when stopping the game\\.")

@dp.message(Command("startgame"))
async def start_game(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Start game requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can start a game\\!")
            return

        if chat_id in games:
            await message.answer("A game session is already running\\!")
            return

        game_state[chat_id] = 0
        await start_new_question(chat_id)
    except Exception as e:
        logger.error(f"Error in start_game: {e}")
        await message.answer("An error occurred when starting the game\\.")

@dp.message(Command("stopgame"))
async def stopgame_command(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Stop game requested in chat {chat_id} by user {user_id}")
        
        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can stop a game\\!")
            return
        
        if chat_id not in games:
            await message.answer("No game is currently running\\!")
            return
            
        await stopgame(chat_id)
        await message.answer("Game has been stopped\\. Use /nextgame to continue or /startgame to restart\\.")
    except Exception as e:
        logger.error(f"Error in stopgame_command: {e}")
        await message.answer("An error occurred when stopping the game\\.")

@dp.message(Command("leaderboard"))
async def show_leaderboard_command(message: types.Message):
    try:
        chat_id = message.chat.id
        logger.info(f"Leaderboard requested in chat {chat_id}")

        if not leaderboard:
            await message.answer("Leaderboard is empty\\!")
            return

        sorted_leaderboard = sorted(leaderboard.items(), key=lambda x: x[1], reverse=True)
        ranking = "\n".join([
            f"{i+1}\\. {escape_md((await bot.get_chat(user_id)).first_name)} \\- {points} pts"
            for i, (user_id, points) in enumerate(sorted_leaderboard)
        ])

        await message.answer(f"*Leaderboard:*\n{ranking}")
    except Exception as e:
        logger.error(f"Error in show_leaderboard_command: {e}")
        await message.answer("An error occurred when showing the leaderboard\\.")

@dp.message(Command("nextgame"))
async def next_game(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Next game requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can advance to the next game\\!")
            return

        if chat_id in games:
            logger.info(f"Automatically stopping current game in chat {chat_id} before nextgame")
            del games[chat_id]
            
        game_state[chat_id] = game_state.get(chat_id, 0) + 1
        await start_new_question(chat_id)
    except Exception as e:
        logger.error(f"Error in next_game: {e}")
        await message.answer("An error occurred when starting the next game\\.")

@dp.message(Command("restartgame"))
async def restart_game(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Restart game requested in chat {chat_id} by user {user_id}")
        
        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can restart the game\\!")
            return
        
        if chat_id in games:
            del games[chat_id]
            
        game_state[chat_id] = 0
        await start_new_question(chat_id)
        
        await message.answer("Game has been restarted from the beginning\\!")
    except Exception as e:
        logger.error(f"Error in restart_game: {e}")
        await message.answer("An error occurred when restarting the game\\.")

@dp.message(Command("clearleaderboard"))
async def clear_leaderboard(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Clear leaderboard requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can clear the leaderboard\\!")
            return

        leaderboard.clear()
        await message.answer("Leaderboard has been cleared\\!")
    except Exception as e:
        logger.error(f"Error in clear_leaderboard: {e}")
        await message.answer("An error occurred when clearing the leaderboard\\.")

@dp.message()
async def handle_answer(message: types.Message):
    try:
        chat_id = message.chat.id
        if chat_id not in games:
            return

        answer = message.text.lower().strip()
        if answer in games[chat_id]["answers"] and answer not in games[chat_id]["responses"]:
            points = games[chat_id]["answers"][answer]
            games[chat_id]["responses"][answer] = (message.from_user.id, points)

            leaderboard[message.from_user.id] = leaderboard.get(message.from_user.id, 0) + points

            updated_board = "\n".join(
                [
                    f"{i+1}\\. {escape_md(ans)} \\[{escape_md((await bot.get_chat(games[chat_id]['responses'][ans][0])).first_name)} \\+{pts}\\]"
                    if ans in games[chat_id]["responses"]
                    else f"{i+1}\\."
                    for i, (ans, pts) in enumerate(games[chat_id]["answers"].items())
                ]
            )

            await bot.send_message(chat_id, f"{bold(escape_md(games[chat_id]['question']))}\n{updated_board}")

            if len(games[chat_id]["responses"]) == len(games[chat_id]["answers"]):
                await stopgame(chat_id, auto_next=True)
    except Exception as e:
        logger.error(f"Error in handle_answer: {e}")

@dp.message(Command("addquestion"))
async def add_question(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Add question requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can add questions\\!")
            return

        command_parts = message.text.split(maxsplit=1)
        
        if len(command_parts) < 2:
            await message.answer(
                "Usage: /addquestion Question text? | answer1:points | answer2:points | ...\n"
                "Example: /addquestion What is the capital of France? | paris:3 | france:1"
            )
            return
            
        args = command_parts[1]
        parts = args.split("|")
        
        if len(parts) < 2:
            await message.answer("Please provide at least one answer with points\\!")
            return
            
        question_text = parts[0].strip()
        answers_dict = {}
        
        for answer_part in parts[1:]:
            answer_part = answer_part.strip()
            if not answer_part:
                continue
                
            answer_split = answer_part.split(":", 1)
            if len(answer_split) != 2:
                await message.answer(f"Invalid format for answer: '{answer_part}'\\. Use 'answer:points'")
                return
                
            answer, points = answer_split
            answer = answer.strip().lower()
            
            try:
                points = int(points.strip())
                if points < 1:
                    await message.answer(f"Points must be a positive integer for answer: '{answer}'")
                    return
            except ValueError:
                await message.answer(f"Points must be a number for answer: '{answer}'")
                return
                
            answers_dict[answer] = points
            
        if not answers_dict:
            await message.answer("No valid answers provided\\!")
            return
            
        new_question = {
            "question": question_text,
            "answers": answers_dict
        }
        
        question_data.append(new_question)
        
        formatted_answers = "\n".join([f"- {ans} ({pts} points)" for ans, pts in answers_dict.items()])
        
        await message.answer(
            f"New question added successfully\\!\n\n"
            f"Question: {question_text}\n\n"
            f"Answers:\n{formatted_answers}"
        )
        
        logger.info(f"New question added: {new_question}")
        
    except Exception as e:
        logger.error(f"Error in add_question: {e}")
        await message.answer("An error occurred when adding the question\\.")

@dp.message(Command("showquestions"))
async def show_questions(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Show questions requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can view all questions\\!")
            return

        if not question_data:
            await message.answer("No questions available\\!")
            return

        for i, question in enumerate(question_data):
            q_text = escape_md(question["question"])
            num_answers = len(question["answers"])
            
            await message.answer(f"Question {i+1}: {q_text}\nNumber of answers: {num_answers}")
    except Exception as e:
        logger.error(f"Error in show_questions: {e}")
        await message.answer("An error occurred when showing questions\\.")

@dp.message(Command("removequestion"))
async def remove_question(message: types.Message):
    try:
        chat_id = message.chat.id
        user_id = message.from_user.id
        logger.info(f"Remove question requested in chat {chat_id} by user {user_id}")

        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await message.answer("Only @sucdirman can remove questions\\!")
            return

        command_parts = message.text.split(maxsplit=1)
        
        if len(command_parts) < 2:
            await message.answer("Usage: /removequestion <question_number>")
            return
            
        try:
            question_num = int(command_parts[1].strip())
            if question_num < 1 or question_num > len(question_data):
                await message.answer(f"Question number must be between 1 and {len(question_data)}\\!")
                return
                
            removed_question = question_data.pop(question_num - 1)
            await message.answer(f"Question removed: {escape_md(removed_question['question'])}")
            
        except ValueError:
            await message.answer("Please provide a valid question number\\!")
            
    except Exception as e:
        logger.error(f"Error in remove_question: {e}")
        await message.answer("An error occurred when removing the question\\.")

@dp.callback_query(F.data == "start_game")
async def handle_start_game_button(callback_query: types.CallbackQuery):
    try:
        chat_id = callback_query.message.chat.id
        user_id = callback_query.from_user.id
        
        # Check if user is @sucdirman
        if not await is_allowed_user(user_id):
            await callback_query.answer("Only @sucdirman can start a game!")
            return
            
        await callback_query.answer("Starting game...")
        
        if chat_id in games:
            await bot.send_message(chat_id, "A game session is already running\\!")
            return

        game_state[chat_id] = 0
        await start_new_question(chat_id)
    except Exception as e:
        logger.error(f"Error in handle_start_game_button: {e}")
        await bot.send_message(callback_query.message.chat.id, "An error occurred when starting the game\\.")

async def main():
    try:
        logger.info("Starting bot")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Error in main: {e}")

if __name__ == "__main__":
    asyncio.run(main())
