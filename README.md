# 🤖 Kimi Code Assistant Bot

AI Coding Assistant Telegram Bot powered by [Kimi](https://kimi.ai) (kimi-k2.7-code) via OpenCode AI.

## Features
- 💻 Code generation in any language
- 🐛 Debug and fix errors
- 📊 Code review and optimization
- 🐙 GitHub integration (read/write repos)
- ▶️ Run Python/JS/Bash code
- 🔍 Search web for docs

## Setup
1. `pip install -r requirements.txt`
2. Set `TELEGRAM_BOT_TOKEN` in `.env`
3. `python3 bot.py`
4. In bot: `/setup` for OpenCode API key
5. In bot: `/github` for GitHub token

## Commands
- `/start` - Welcome
- `/setup` - Set OpenCode API key
- `/github` - Connect GitHub
- `/repos` - List your repos
- `/model` - Switch AI model
- `/clear` - Clear history

## Models Available
- `kimi-k2.7-code` (default, best for coding)
- `kimi-k3`
- `claude-sonnet-4-5`
- `gpt-5.5`
- `deepseek-v4-pro`

## Deploy
```bash
pm2 start bot.py --name kimi-bot --interpreter python3
```

## License
MIT © DAXXTEAM
