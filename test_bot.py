import os
import sys
import json
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class TestConfig:
    def setup_method(self):
        import config
        self.config = config
        self.config.CONFIG_FILE = tempfile.mktemp(suffix='.json')

    def teardown_method(self):
        if os.path.exists(self.config.CONFIG_FILE):
            os.unlink(self.config.CONFIG_FILE)

    def test_load_empty(self):
        assert self.config.load() == {}

    def test_save_and_load(self):
        self.config.save({"key": "value"})
        assert self.config.load() == {"key": "value"}

    def test_get_default(self):
        assert self.config.get("missing", "default") == "default"

    def test_get_existing(self):
        self.config.save({"existing": "yes"})
        assert self.config.get("existing") == "yes"

    def test_user_config(self):
        self.config.set_user_config("123", "opencode_key", "sk-test")
        assert self.config.get_user_config("123", "opencode_key") == "sk-test"
        assert self.config.get_user_config("123", "missing", "no") == "no"

    def test_save_merges(self):
        self.config.save({"a": 1})
        self.config.save({"b": 2})
        cfg = self.config.load()
        assert cfg["a"] == 1
        assert cfg["b"] == 2


class TestRunCode:
    def test_python_basic(self):
        from agent import run_code
        result = run_code("python", "print('hello world')")
        assert "hello world" in result

    def test_python_error(self):
        from agent import run_code
        result = run_code("python", "raise ValueError('test error')")
        assert "test error" in result

    def test_bash_basic(self):
        from agent import run_code
        result = run_code("bash", "echo 'bash works'")
        assert "bash works" in result

    def test_unsupported_language(self):
        from agent import run_code
        result = run_code("ruby", "puts 'hi'")
        assert "Unsupported" in result

    def test_timeout(self):
        from agent import run_code
        result = run_code("python", "import time; time.sleep(20)")
        assert "timed out" in result.lower() or "timeout" in result.lower()


class TestAgent:
    def test_clear_history(self):
        import agent
        agent.conversations["test_user"] = [{"role": "user", "content": "hi"}]
        agent.clear_history("test_user")
        assert agent.get_history("test_user") == []

    def test_get_history_new_user(self):
        import agent
        history = agent.get_history("brand_new_user_xyz")
        assert history == []

    def test_chat_no_api_key(self):
        import agent
        import config
        orig = config.CONFIG_FILE
        config.CONFIG_FILE = tempfile.mktemp(suffix='.json')
        result = agent.chat("no_key_user", "hello")
        assert "API key not set" in result or "setup" in result.lower()
        if os.path.exists(config.CONFIG_FILE):
            os.unlink(config.CONFIG_FILE)
        config.CONFIG_FILE = orig


class TestExecuteTool:
    def test_run_code_tool(self):
        from agent import execute_tool
        result = execute_tool("run_code", {"language": "python", "code": "print(2+2)"})
        assert "4" in result

    def test_unknown_tool(self):
        from agent import execute_tool
        result = execute_tool("nonexistent_tool", {})
        assert "Unknown tool" in result


class TestGitHubTools:
    def test_get_headers_no_token(self):
        import github_tools
        headers = github_tools.get_headers()
        assert "Accept" in headers

    def test_list_repos_error_handling(self):
        import github_tools
        result = github_tools.list_repos(user_id="fake_user_no_token")
        # Should not crash, returns some response
        assert isinstance(result, str)
