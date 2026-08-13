#!/bin/bash
echo "🤖 Installing Kimi Code Assistant Bot..."
pip install -r requirements.txt
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ .env created from .env.example"
fi
echo "✅ Installation complete!"
echo ""
echo "Next steps:"
echo "1. python3 bot.py"
echo "2. In Telegram: /setup to set OpenCode API key"
echo "3. In Telegram: /github to connect GitHub"
