"""The ``learnstat`` command-line tool, run offline."""

from __future__ import annotations

import subprocess
import sys

import pytest

from learnstat import __version__, cli


@pytest.fixture
def env(tmp_path, monkeypatch, df):
    monkeypatch.setenv("LEARNSTAT_CONFIG", str(tmp_path / "config.json"))
    for var in ("LEARNSTAT_API_KEY", "LEARNSTAT_BASE_URL", "LEARNSTAT_MODEL"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(tmp_path)
    df.to_csv(tmp_path / "survey.csv", index=False)
    return tmp_path


def run(*argv: str) -> int:
    return cli.main(["--no-ai", "--memory-dir", ".mem", *argv])


def test_version(capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["--version"])
    assert e.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_python_dash_m_runs_the_cli():
    out = subprocess.run([sys.executable, "-m", "learnstat", "--version"], capture_output=True, text=True, check=True)
    assert __version__ in out.stdout


def test_profile_writes_and_prints_the_memory(env, capsys):
    assert run("profile", "survey.csv") == 0
    out = capsys.readouterr().out
    assert "income" in out and "score" in out
    assert (env / ".mem" / "survey.md").exists()


def test_check_reports_suggestions_without_running(env, capsys):
    script = env / "analysis.py"
    script.write_text("import pandas as pd\ndf = pd.read_csv('survey.csv')\ndf['income'].mean()\n"
                      "open('should_not_exist.txt', 'w')\n", encoding="utf-8")
    assert run("check", str(script)) == 0
    assert "skewed" in capsys.readouterr().out
    assert not (env / "should_not_exist.txt").exists()


def test_check_clean_script(env, capsys):
    script = env / "clean.py"
    script.write_text("x = 1 + 1\n", encoding="utf-8")
    assert run("check", str(script)) == 0
    assert "No suggestions" in capsys.readouterr().out


def test_run_with_no_fix_diagnoses_but_does_not_repair(env, capsys):
    script = env / "slip.py"
    script.write_text("import pandas as pd\ndf = pd.read_csv('survey.csv')\nm = df['Score'].mean()\n", encoding="utf-8")
    assert run("run", str(script), "--no-fix") == 1
    out = capsys.readouterr().out
    assert "KeyError" in out and "Fix (applied)" not in out


def test_run_failure_exit_code_and_no_fixed_copy(env):
    script = env / "bad.py"
    script.write_text("x = undefined_name_xyz\n", encoding="utf-8")
    assert run("run", str(script), "--write-fixed") == 1
    assert not (env / "bad.fixed.py").exists()


def test_config_set_show_masks_key_and_unset(env, capsys):
    assert run("config", "set", "api_key", "sk-test-1234567890") == 0
    assert run("config", "set", "model", "my-model") == 0
    capsys.readouterr()
    assert run("config", "show") == 0
    out = capsys.readouterr().out
    assert "my-model" in out and "sk-test-1234567890" not in out
    assert run("config", "unset", "model") == 0
    assert run("config", "path") == 0
    assert "config.json" in capsys.readouterr().out


def test_config_usage_errors(env, capsys):
    assert run("config", "set", "api_key") == 2
    assert run("config", "use") == 2
    assert run("config", "set", "colour", "blue") == 2


def test_config_list_and_test_without_ai(env, capsys):
    assert run("config", "list") == 0
    assert "No saved AI accounts" in capsys.readouterr().out
    assert run("config", "test") == 1
    assert "AI not ready" in capsys.readouterr().out
