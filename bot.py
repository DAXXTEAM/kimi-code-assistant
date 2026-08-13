import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters, ContextTypes
)

import config
import agent

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')

# Track users waiting for input
waiting_for = {}

MODELS = ['kimi-k2.7-code', 'kimi-k3', 'claude-sonnet-4-5', 'gpt-5.5', 'deepseek-v4-pro']


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🤖 *Kimi Code Assistant*\n\n"
        "Main hun Kimi - tera AI coding assistant.\n\n"
        "💻 Code generate karo kisi bhi language mein\n"
        "🐛 Bugs debug karo\n"
        "📊 Code review aur optimization\n"
        "🐙 GitHub integration\n"
        "▶️ Code run karo (Python/JS/Bash)\n\n"
        "*Setup:*\n"
        "/setup - OpenCode API key set karo\n"
        "/github - GitHub token connect karo\n\n"
        "Bas apna coding question pucho! 🚀"
    )
    await update.message.reply_text(text, parse_mode='Markdown')


async def setup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    current_key = config.get_user_config(user_id, 'opencode_key', '')
    if current_key:
        masked = current_key[:8] + '...' + current_key[-4:]
        text = (
            f"Current API key: `{masked}`\n\n"
            "Naya key set karne ke liye bas paste karo.\n"
            "OpenCode key yahan se lo: https://opencode.ai"
        )
    else:
        text = (
            "OpenCode API key chahiye.\n\n"
            "1. https://opencode.ai pe jao\n"
            "2. API key generate karo\n"
            "3. Yahan paste karo\n\n"
            "Apni API key bhejo:"
        )
    waiting_for[user_id] = 'opencode_key'
    await update.message.reply_text(text, parse_mode='Markdown')


async def github_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    current_token = config.get_user_config(user_id, 'github_token', '')
    if current_token:
        masked = current_token[:4] + '...' + current_token[-4:]
        text = (
            f"GitHub connected: `{masked}`\n\n"
            "Naya token set karne ke liye paste karo.\n"
            "Token: github.com/settings/tokens (repo + contents scope)"
        )
    else:
        text = (
            "GitHub Personal Access Token do.\n\n"
            "1. github.com/settings/tokens pe jao\n"
            "2. 'Generate new token (classic)' click karo\n"
            "3. Scope: `repo` select karo\n"
            "4. Token generate karke yahan paste karo\n\n"
            "Apna token bhejo:"
        )
    waiting_for[user_id] = 'github_token'
    await update.message.reply_text(text, parse_mode='Markdown')


async def model_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    current = config.get_user_config(user_id, 'model', 'kimi-k2.7-code')

    lines = ["*Available Models:*\n"]
    for m in MODELS:
        marker = " ✅" if m == current else ""
        lines.append(f"• `{m}`{marker}")
    lines.append(f"\nCurrent: `{current}`")
    lines.append("\nModel switch karne ke liye naam bhejo:")

    waiting_for[user_id] = 'model'
    await update.message.reply_text("\n".join(lines), parse_mode='Markdown')


async def repos_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    token = config.get_user_config(user_id, 'github_token', '')
    if not token:
        await update.message.reply_text("⚠️ GitHub not connected. Use /github to set token.")
        return

    await update.message.reply_text("⏳ Repos fetch ho rahe hai...")
    import github_tools
    result = github_tools.list_repos(user_id=user_id)
    await update.message.reply_text(f"*Your Repos:*\n\n{result}", parse_mode='Markdown')


async def clear_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    agent.clear_history(user_id)
    await update.message.reply_text("✅ Chat history cleared.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text.strip()

    # Handle waiting states
    if user_id in waiting_for:
        state = waiting_for.pop(user_id)

        if state == 'opencode_key':
            if len(text) < 10:
                await update.message.reply_text("❌ Invalid key. Try /setup again.")
                return
            config.set_user_config(user_id, 'opencode_key', text)
            await update.message.reply_text("✅ OpenCode API key saved! Ab coding questions pucho.")
            return

        elif state == 'github_token':
            if len(text) < 10:
                await update.message.reply_text("❌ Invalid token. Try /github again.")
                return
            config.set_user_config(user_id, 'github_token', text)
            await update.message.reply_text("✅ GitHub connected! Try: /repos")
            return

        elif state == 'model':
            if text in MODELS:
                config.set_user_config(user_id, 'model', text)
                await update.message.reply_text(f"✅ Model switched to: `{text}`", parse_mode='Markdown')
            else:
                await update.message.reply_text(
                    f"❌ Invalid model. Choose from:\n" +
                    "\n".join(f"• `{m}`" for m in MODELS),
                    parse_mode='Markdown'
                )
            return

    # Check if API key is set
    api_key = config.get_user_config(user_id, 'opencode_key', '')
    if not api_key:
        await update.message.reply_text(
            "⚠️ Pehle API key set karo: /setup\n"
            "OpenCode key yahan se lo: https://opencode.ai"
        )
        return

    # Send typing action
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')

    # Get AI response
    response = agent.chat(user_id, text)

    # Split long messages (Telegram limit ~4096)
    if len(response) <= 4096:
        try:
            await update.message.reply_text(response, parse_mode='Markdown')
        except Exception:
            await update.message.reply_text(response)
    else:
        chunks = [response[i:i+4000] for i in range(0, len(response), 4000)]
        for chunk in chunks:
            try:
                await update.message.reply_text(chunk, parse_mode='Markdown')
            except Exception:
                await update.message.reply_text(chunk)


def main():
    if not BOT_TOKEN:
        print("ERROR: TELEGRAM_BOT_TOKEN not set in .env")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setup", setup))
    app.add_handler(CommandHandler("github", github_cmd))
    app.add_handler(CommandHandler("model", model_cmd))
    app.add_handler(CommandHandler("repos", repos_cmd))
    app.add_handler(CommandHandler("clear", clear_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("🤖 Kimi Code Assistant Bot started!")
    app.run_polling(drop_pending_updates=True)


if __name__ == '__main__':
    main()
