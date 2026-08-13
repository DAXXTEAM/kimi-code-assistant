import requests
import base64
import os
import config


def get_headers(user_id=None):
    token = ''
    if user_id:
        token = config.get_user_config(user_id, 'github_token', '')
    if not token:
        token = os.getenv('GITHUB_TOKEN', '')
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"token {token}"
    return headers


def list_repos(user_id=None, username=None):
    headers = get_headers(user_id)
    try:
        if username:
            r = requests.get(
                f"https://api.github.com/users/{username}/repos?sort=updated&per_page=20",
                headers=headers, timeout=10
            )
        else:
            r = requests.get(
                "https://api.github.com/user/repos?sort=updated&per_page=20",
                headers=headers, timeout=10
            )
        repos = r.json()
        if isinstance(repos, list):
            lines = []
            for rp in repos[:15]:
                vis = 'private' if rp.get('private') else 'public'
                desc = rp.get('description', '') or ''
                lines.append(f"- {rp['full_name']} ({vis}) - {desc}")
            return "\n".join(lines) if lines else "No repos found."
        return str(repos)
    except Exception as e:
        return f"Error: {e}"


def get_file(repo, path, ref="main", user_id=None):
    headers = get_headers(user_id)
    try:
        r = requests.get(
            f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}",
            headers=headers, timeout=10
        )
        if r.status_code == 200:
            data = r.json()
            content = base64.b64decode(data['content']).decode('utf-8', errors='ignore')
            return f"File: {path}\n\n{content[:3000]}"
        return f"Error: {r.status_code} - {r.text[:100]}"
    except Exception as e:
        return f"Error: {e}"


def list_files(repo, path="", ref="main", user_id=None):
    headers = get_headers(user_id)
    try:
        url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            items = r.json()
            if isinstance(items, list):
                lines = []
                for i in items:
                    icon = '📁' if i['type'] == 'dir' else '📄'
                    lines.append(f"{icon} {i['name']} ({i.get('size', 0)} bytes)")
                return "\n".join(lines) if lines else "Empty directory."
            return str(items)
        return f"Error: {r.status_code}"
    except Exception as e:
        return f"Error: {e}"


def create_or_update_file(repo, path, content, message="Update via Kimi Bot", branch="main", user_id=None):
    headers = get_headers(user_id)
    try:
        r = requests.get(
            f"https://api.github.com/repos/{repo}/contents/{path}?ref={branch}",
            headers=headers, timeout=10
        )
        sha = r.json().get('sha') if r.status_code == 200 else None

        data = {
            "message": message,
            "content": base64.b64encode(content.encode()).decode(),
            "branch": branch
        }
        if sha:
            data["sha"] = sha

        r = requests.put(
            f"https://api.github.com/repos/{repo}/contents/{path}",
            headers=headers, json=data, timeout=15
        )
        if r.status_code in (200, 201):
            url = r.json()['content']['html_url']
            return f"✅ File {'updated' if sha else 'created'}: {path}\nURL: {url}"
        return f"Error: {r.status_code} - {r.text[:200]}"
    except Exception as e:
        return f"Error: {e}"


def create_issue(repo, title, body="", user_id=None):
    headers = get_headers(user_id)
    try:
        r = requests.post(
            f"https://api.github.com/repos/{repo}/issues",
            headers=headers, json={"title": title, "body": body}, timeout=10
        )
        if r.status_code == 201:
            return f"✅ Issue created: {r.json()['html_url']}"
        return f"Error: {r.status_code}"
    except Exception as e:
        return f"Error: {e}"


def search_code(query, repo=None, user_id=None):
    headers = get_headers(user_id)
    try:
        q = f"{query}+repo:{repo}" if repo else query
        r = requests.get(
            f"https://api.github.com/search/code?q={q}",
            headers=headers, timeout=10
        )
        if r.status_code == 200:
            items = r.json().get('items', [])[:5]
            if items:
                return "\n".join(f"- {i['repository']['full_name']}/{i['path']}" for i in items)
            return "No results found."
        return f"Error: {r.status_code}"
    except Exception as e:
        return f"Error: {e}"
