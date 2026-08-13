import json
import subprocess
import tempfile
import os
import requests

import config
import github_tools

SYSTEM_PROMPT = """You are Kimi, an expert AI coding assistant. You specialize in:
- Writing clean, efficient code in any language
- Debugging and fixing errors
- Code review and optimization
- Explaining complex code
- GitHub operations (view/edit repos, files)
- Running and testing code

Always provide working, production-ready code.
Format code in proper markdown code blocks with language specified.
Reply in user's language."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_code",
            "description": "Execute code and return output. Supports python, bash, javascript (node)",
            "parameters": {
                "type": "object",
                "properties": {
                    "language": {"type": "string", "enum": ["python", "bash", "javascript"]},
                    "code": {"type": "string"}
                },
                "required": ["language", "code"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_list_repos",
            "description": "List GitHub repositories. Optionally specify a username to list their public repos.",
            "parameters": {
                "type": "object",
                "properties": {
                    "username": {"type": "string", "description": "GitHub username (optional, lists authenticated user's repos if empty)"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_get_file",
            "description": "Read a file from a GitHub repository",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "Repository in format owner/repo"},
                    "path": {"type": "string", "description": "File path in the repository"},
                    "ref": {"type": "string", "description": "Branch or commit ref (default: main)"}
                },
                "required": ["repo", "path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_list_files",
            "description": "List files and directories in a GitHub repository path",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "Repository in format owner/repo"},
                    "path": {"type": "string", "description": "Directory path (empty for root)"},
                    "ref": {"type": "string", "description": "Branch or commit ref (default: main)"}
                },
                "required": ["repo"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_create_file",
            "description": "Create or update a file in a GitHub repository",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "Repository in format owner/repo"},
                    "path": {"type": "string", "description": "File path to create/update"},
                    "content": {"type": "string", "description": "File content"},
                    "message": {"type": "string", "description": "Commit message"},
                    "branch": {"type": "string", "description": "Branch (default: main)"}
                },
                "required": ["repo", "path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_create_issue",
            "description": "Create an issue in a GitHub repository",
            "parameters": {
                "type": "object",
                "properties": {
                    "repo": {"type": "string", "description": "Repository in format owner/repo"},
                    "title": {"type": "string", "description": "Issue title"},
                    "body": {"type": "string", "description": "Issue body/description"}
                },
                "required": ["repo", "title"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "github_search_code",
            "description": "Search code across GitHub repositories",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "repo": {"type": "string", "description": "Limit search to specific repo (optional)"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for documentation, code solutions, or technical info",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": "Fetch content from a URL (documentation, API reference, etc)",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {"type": "string", "description": "URL to fetch"}
                },
                "required": ["url"]
            }
        }
    }
]


def run_code(language, code):
    try:
        if language == "python":
            with tempfile.NamedTemporaryFile(suffix='.py', mode='w', delete=False) as f:
                f.write(code)
                fname = f.name
            r = subprocess.run(['python3', fname], capture_output=True, text=True, timeout=15)
            os.unlink(fname)
            output = (r.stdout + r.stderr).strip()
            return output[:2000] or "No output"
        elif language == "bash":
            r = subprocess.run(code, shell=True, capture_output=True, text=True, timeout=15)
            output = (r.stdout + r.stderr).strip()
            return output[:2000] or "No output"
        elif language == "javascript":
            with tempfile.NamedTemporaryFile(suffix='.js', mode='w', delete=False) as f:
                f.write(code)
                fname = f.name
            r = subprocess.run(['node', fname], capture_output=True, text=True, timeout=15)
            os.unlink(fname)
            output = (r.stdout + r.stderr).strip()
            return output[:2000] or "No output"
        else:
            return f"Unsupported language: {language}"
    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out (15s limit)"
    except Exception as e:
        return f"Error: {e}"


def web_search(query):
    try:
        r = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1},
            timeout=10
        )
        data = r.json()
        results = []
        if data.get('Abstract'):
            results.append(f"{data['Abstract']}\nSource: {data.get('AbstractURL', '')}")
        for topic in data.get('RelatedTopics', [])[:5]:
            if 'Text' in topic:
                results.append(f"- {topic['Text']}")
        return "\n".join(results) if results else f"Search results for: {query}\n(Use fetch_url on specific documentation pages for detailed info)"
    except Exception as e:
        return f"Search error: {e}"


def fetch_url(url):
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "KimiBot/1.0"})
        text = r.text[:3000]
        return text
    except Exception as e:
        return f"Fetch error: {e}"


def execute_tool(name, args, user_id=None):
    if name == "run_code":
        return run_code(args['language'], args['code'])
    elif name == "github_list_repos":
        return github_tools.list_repos(user_id=user_id, username=args.get('username'))
    elif name == "github_get_file":
        return github_tools.get_file(args['repo'], args['path'], args.get('ref', 'main'), user_id=user_id)
    elif name == "github_list_files":
        return github_tools.list_files(args['repo'], args.get('path', ''), args.get('ref', 'main'), user_id=user_id)
    elif name == "github_create_file":
        return github_tools.create_or_update_file(
            args['repo'], args['path'], args['content'],
            args.get('message', 'Update via Kimi Bot'),
            args.get('branch', 'main'), user_id=user_id
        )
    elif name == "github_create_issue":
        return github_tools.create_issue(args['repo'], args['title'], args.get('body', ''), user_id=user_id)
    elif name == "github_search_code":
        return github_tools.search_code(args['query'], args.get('repo'), user_id=user_id)
    elif name == "web_search":
        return web_search(args['query'])
    elif name == "fetch_url":
        return fetch_url(args['url'])
    else:
        return f"Unknown tool: {name}"


# Conversation history per user
conversations = {}


def get_history(user_id):
    if user_id not in conversations:
        conversations[user_id] = []
    return conversations[user_id]


def clear_history(user_id):
    conversations[user_id] = []


def chat(user_id, message):
    api_key = config.get_user_config(user_id, 'opencode_key', '')
    if not api_key:
        return "⚠️ OpenCode API key not set. Use /setup to configure."

    model = config.get_user_config(user_id, 'model', 'kimi-k2.7-code')
    history = get_history(user_id)
    history.append({"role": "user", "content": message})

    # Keep last 20 messages to avoid token overflow
    if len(history) > 20:
        history = history[-20:]
        conversations[user_id] = history

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    api_base = "https://opencode.ai/zen/v1"

    try:
        response = requests.post(
            f"{api_base}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": messages,
                "tools": TOOLS,
                "tool_choice": "auto",
                "max_tokens": 4096
            },
            timeout=60
        )

        if response.status_code != 200:
            error_text = response.text[:200]
            return f"API Error ({response.status_code}): {error_text}"

        data = response.json()
        choice = data['choices'][0]
        msg = choice['message']

        # Handle tool calls
        max_iterations = 5
        iteration = 0
        while msg.get('tool_calls') and iteration < max_iterations:
            iteration += 1
            history.append(msg)

            for tool_call in msg['tool_calls']:
                fn_name = tool_call['function']['name']
                try:
                    fn_args = json.loads(tool_call['function']['arguments'])
                except json.JSONDecodeError:
                    fn_args = {}

                result = execute_tool(fn_name, fn_args, user_id=user_id)
                history.append({
                    "role": "tool",
                    "tool_call_id": tool_call['id'],
                    "content": str(result)
                })

            messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
            response = requests.post(
                f"{api_base}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": messages,
                    "tools": TOOLS,
                    "tool_choice": "auto",
                    "max_tokens": 4096
                },
                timeout=60
            )

            if response.status_code != 200:
                return f"API Error ({response.status_code}): {response.text[:200]}"

            data = response.json()
            choice = data['choices'][0]
            msg = choice['message']

        assistant_content = msg.get('content', '')
        if assistant_content:
            history.append({"role": "assistant", "content": assistant_content})
        conversations[user_id] = history

        return assistant_content or "Done ✅"

    except requests.exceptions.Timeout:
        return "⚠️ Request timed out. Try again."
    except Exception as e:
        return f"Error: {e}"
