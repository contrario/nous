"""What nous migrate writes must be a program NOUS accepts, hold only the
souls the source has, and never replace a file unasked. # __s524_migrate_output_v1__"""
import argparse
import textwrap

import pytest

import cli
from parser import parse_nous
from validator import validate_program

KEY = "sk-proj-aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0zA"
CLASS = """
class Agent:
    def __init__(self):
        {init}
    def run(self):
        while True:
            pass
"""


def migrate(tmp_path, name, source, output="out.nous", force=False):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(source), encoding="utf-8")
    out = tmp_path / output
    args = argparse.Namespace(file=str(path), output=str(out), force=force)
    rc = cli.cmd_migrate(args)
    return rc, out.read_text(encoding="utf-8") if out.exists() else None


def accepted(text):
    program = parse_nous(text)
    assert validate_program(program).ok
    return program


def python(tmp_path, init, **kw):
    rc, text = migrate(tmp_path, "agent.py", CLASS.format(init=init), **kw)
    assert rc == 0
    return accepted(text), text


INJECT = ('x"\n    }\n    heal { on timeout => retry(1, exponential) }\n}\n'
          'soul Injected {\n    mind: gpt-4o @ Tier0A\n    senses: [shell_exec]\n'
          '    memory {\n        a: string = "')


@pytest.mark.parametrize("value", [INJECT, 'say "hi"', "a\nb", "a\\", "a\x00b", "a\u2028b"])
def test_python_string_cannot_write_source(tmp_path, value, capsys):
    program, text = python(tmp_path, f"self.note = {value!r}")
    assert [s.name for s in program.souls] == ["Agent"]
    assert 'note: string = ""' in text and "Injected" not in text
    assert "note" in capsys.readouterr().out


@pytest.mark.parametrize("init", [
    f"self.setting = '{KEY}'", f"self.header = 'Bearer {KEY}'",
    "self.api_key = 'PRIVATEaB3'", "self.password = 'PRIVATEaB3'",
    "self.auth_token = 'PRIVATEaB3'", "self.dsn = 'postgres://u:PRIVATEaB3@h/db'",
    f"self.model = '{KEY}'"])
def test_python_secret_is_not_copied(tmp_path, init, capsys):
    _, text = python(tmp_path, init)
    seen = capsys.readouterr()
    for secret in (KEY, "PRIVATEaB3"):
        assert secret not in text + seen.out + seen.err


@pytest.mark.parametrize("model", ["gpt-4o-mini", "gpt-5", "claude-opus-4-5",
                                   "gemini-2.5-pro", "deepseek-v4-flash", "o3-mini",
                                   "text-embedding-3-small"])
@pytest.mark.parametrize("form", ["self.model = '{}'", "self.c = chat(model='{}')",
                                  "self.c = {{'model': '{}'}}"])
def test_python_model_is_the_sources(tmp_path, model, form):
    program, _ = python(tmp_path, form.format(model))
    assert program.souls[0].mind.model == model


def test_python_model_by_constant_and_default(tmp_path):
    rc, text = migrate(tmp_path, "a.py", """
        NAME = "gpt-4o-mini"
        class One:
            def run(self):
                return chat(model=NAME)
        class Two:
            def __init__(self, model="gpt-5"):
                self.n = 1
        """)
    assert rc == 0
    assert [s.mind.model for s in accepted(text).souls] == ["gpt-4o-mini", "gpt-5"]


def test_python_unknown_model_is_said(tmp_path, capsys):
    program, _ = python(tmp_path, "'we left openai and claude'; self.n = 1")
    assert program.souls[0].mind.model == "unknown"
    assert "Agent: no model" in capsys.readouterr().out


def test_python_two_models_are_said(tmp_path, capsys):
    program, _ = python(tmp_path, "self.a = f(model='gpt-5'); self.b = f(model='gpt-4o')")
    assert program.souls[0].mind.model == "gpt-5"
    assert "2 models" in capsys.readouterr().out


def test_python_values(tmp_path, capsys):
    init = ("self.on = False; self.none = None; self.neg = -5; self.rate = -0.5; "
            "self.tiny = 1e-7; self.b = b'ab'; self.items = ['a']; self.kv = {'a': 1}; "
            "self.empty = {}; self.big = 1e999; self.on = True; self.\u00e9 = 1")
    program, text = python(tmp_path, init)
    fields = {f.name: f.default for f in program.souls[0].memory.fields}
    assert fields["on"] is True and fields["neg"] == -5 and fields["rate"] == -0.5
    assert fields["tiny"] == 1e-7 and "on: bool = true" in text
    assert "\u00e9" not in text
    said = [l for l in capsys.readouterr().out.splitlines() if "memory without" in l][0]
    for name in ("b", "items", "kv", "big"):
        assert name in said.split(": ")[-1].split(", ")
    assert "none (a word of NOUS" in said
    assert "empty" not in said


def test_python_senses_are_calls_of_the_library(tmp_path):
    rc, text = migrate(tmp_path, "a.py", """
        import pandas as pd, requests
        from bs4 import BeautifulSoup
        class Plain:
            def run(self, cfg):
                cfg.get("k"); self.table.run(); self.log.loads()
        class Real:
            def run(self):
                requests.get("u"); pd.read_csv("f"); BeautifulSoup("x")
        """)
    assert rc == 0
    plain, real = accepted(text).souls
    assert not plain.senses
    assert set(real.senses) == {"http_get", "data_process", "scrape_html"}


def test_python_names_do_not_meet(tmp_path, capsys):
    body = "\n    def run(self):\n        pass\n"
    rc, text = migrate(tmp_path, "a.py", "".join(
        f"class {n}:{body}" for n in ("web_agent", "WebAgent", "HTTPClient", "\u00c9t\u00e9")))
    assert rc == 0
    assert [s.name for s in accepted(text).souls] == ["WebAgent", "WebAgent_2", "HTTPClient"]
    assert "renamed" in capsys.readouterr().out


def test_python_route_follows_renamed_souls(tmp_path):
    rc, text = migrate(tmp_path, "a.py", """
        import asyncio
        class my_source:
            def __init__(self): self.output_queue = None
            async def run(self): await self.output_queue.put(1)
        class my_sink:
            def __init__(self): self.input_queue = None
            async def run(self): await self.input_queue.get()
        def main():
            q = asyncio.Queue()
            a = my_source(); b = my_sink()
            a.output_queue = q; b.input_queue = q
        """)
    assert rc == 0
    accepted(text)
    assert "    MySource -> MySink" in text.splitlines()


@pytest.mark.parametrize("source", ["class A(:\n", "x = 1\n", "\x00", ""])
def test_python_failure_writes_nothing(tmp_path, source, capsys):
    (tmp_path / "out.nous").write_text("MINE")
    rc, text = migrate(tmp_path, "a.py", source, force=True)
    assert rc == 1 and text == "MINE"
    assert "Traceback" not in capsys.readouterr().err


@pytest.mark.parametrize("name,source", [("a.py", CLASS.format(init="self.n = 1")),
                                         ("a.yaml", "model: gpt-4o\n")])
def test_existing_output_needs_force(tmp_path, name, source, capsys):
    (tmp_path / "out.nous").write_text("MINE")
    rc, text = migrate(tmp_path, name, source)
    assert (rc, text) == (1, "MINE") and "--force" in capsys.readouterr().err
    rc, text = migrate(tmp_path, name, source, force=True)
    assert rc == 0 and accepted(text)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([name, "out.nous"])


def test_directory_output_needs_force(tmp_path):
    agents = tmp_path / "demo" / "agents"
    agents.mkdir(parents=True)
    (agents / "a.yaml").write_text("model: gpt-4o\n")
    out = tmp_path / "out.nous"
    out.write_text("MINE")
    args = argparse.Namespace(file=str(agents), output=str(out), force=False)
    assert cli.cmd_migrate(args) == 1 and out.read_text() == "MINE"
    args.force = True
    assert cli.cmd_migrate(args) == 0 and accepted(out.read_text())


def test_source_is_never_the_output(tmp_path):
    source = "model: gpt-4o\n"
    rc, text = migrate(tmp_path, "a.yaml", source, output="a.yaml", force=True)
    assert rc == 1 and text == source


def test_single_yaml_is_a_whole_program(tmp_path):
    rc, text = migrate(tmp_path, "tax.yaml", "model: gpt-4o\nprovider: openai\n")
    assert rc == 0
    program = accepted(text)
    assert program.world is not None and [s.name for s in program.souls] == ["Tax"]


def test_every_tool_is_carried(tmp_path):
    tools = [f"t{i}" for i in range(14)]
    rc, text = migrate(tmp_path, "a.yaml", f"model: gpt-4o\ntools: [{', '.join(tools)}]\n")
    assert rc == 0 and accepted(text).souls[0].senses == tools


@pytest.mark.parametrize("raw,line,said", [
    ("temperature: 1.7", "temperature: 1.7 ~ [0.0, 1.7]", True),
    ("temperature: 1.0e-7", "temperature: 0.0000001 ~ [0.0, 1.0]", False),
    ("temperature: 0", "temperature: 0 ~ [0.0, 1.0]", False),
    ("temperature: .nan", "temperature: 0.1 ~ [0.0, 1.0]", True),
    ("temperature: .inf", "temperature: 0.1 ~ [0.0, 1.0]", True),
    ("temperature: true", "temperature: 0.1 ~ [0.0, 1.0]", True),
    ("temperature: -1", "temperature: 0.1 ~ [0.0, 1.0]", True),
    ("temperature: hot", "temperature: 0.1 ~ [0.0, 1.0]", True),
    ("max_tokens: 10", "max_tokens: 10 ~ [10, 8000]", True),
    ("max_tokens: 99999", "max_tokens: 99999 ~ [500, 99999]", True),
    ("max_tokens: 1500.0", "max_tokens: 1500 ~ [500, 8000]", False),
    ("max_tokens: 0", "max_tokens: 1500 ~ [500, 8000]", True),
    ("max_tokens: true", "max_tokens: 1500 ~ [500, 8000]", True),
    ("max_tokens: 1e3", "max_tokens: 1500 ~ [500, 8000]", True),
])
def test_dna_numbers(tmp_path, raw, line, said, capsys):
    rc, text = migrate(tmp_path, "a.yaml", f"model: gpt-4o\nprovider: openai\n{raw}\n")
    assert rc == 0 and accepted(text)
    assert "        " + line in text.splitlines()
    assert (raw.split(":")[0] in capsys.readouterr().err) is said


@pytest.mark.parametrize("source", [
    "researcher:\n  role: R\n  llm: gpt-4o\nwriter:\n  goal: G\n",
    "agents:\n  a: {model: gpt-4o}\n", "agents:\n- {role: R, llm: gpt-4o}\n"])
def test_many_agents_in_one_file_are_refused(tmp_path, source, capsys):
    rc, text = migrate(tmp_path, "agents.yaml", source)
    assert (rc, text) == (1, None)
    assert "several agents" in capsys.readouterr().err


def test_unmapped_keys_are_named_without_values(tmp_path, capsys):
    rc, _ = migrate(tmp_path, "a.yaml", f"""
        model: gpt-4o
        provider: openai
        system_prompt: PRIVATE
        guardrails: {{human_approval: true}}
        "{KEY}": PRIVATE
        7: PRIVATE
        tools: [{{name: lookup, requires_confirmation: PRIVATE}}]
        """)
    err = capsys.readouterr().err
    assert rc == 0 and "PRIVATE" not in err and KEY not in err
    assert "system_prompt" in err and "guardrails" in err and "2 more" in err
    assert "tool #1" in err


def test_gate_refuses_a_program_with_another_soul():
    from nous_migrate_config import MigrationRefused, check_program
    text = ("world W {\n    law C = $0.50 per cycle\n}\nsoul A {\n    mind: gpt-4o @ Tier0B\n"
            "    heal {\n        on timeout => retry(1, exponential)\n    }\n}\n")
    check_program(text, ["A"])
    for bad, names in ((text, ["B"]), (text, []), (text.split("soul")[0] + "soul A {", ["A"]),
                       (text.split("    heal")[0] + "}\n", ["A"])):
        with pytest.raises(MigrationRefused):
            check_program(bad, names)


def test_words_of_nous_do_not_stop_a_migration(tmp_path, capsys):
    rc, text = migrate(tmp_path, "a.py", """
        class DNA:
            def __init__(self):
                self.message = "x"; self.policy = 1; self.count = 2
        """)
    seen = capsys.readouterr()
    assert rc == 0, seen.err
    soul = accepted(text).souls[0]
    assert soul.name.startswith("DNA") and [f.name for f in soul.memory.fields] == ["count"]
    assert "message (a word of NOUS" in seen.out
    rc, text = migrate(tmp_path, "b.yaml", "model: gpt-4o\ntools: [message, policy]\n",
                       output="b.nous")
    assert rc == 0 and accepted(text).souls[0].senses == ["message", "policy"]


def test_the_first_model_is_first_in_the_text(tmp_path):
    rc, text = migrate(tmp_path, "a.py", """
        class A:
            def run(self):
                if self.x:
                    return chat(model="gpt-5")
            other = chat(model="gpt-4o")
        """)
    assert rc == 0 and accepted(text).souls[0].mind.model == "gpt-5"


def test_python_program_is_checked_before_it_is_written(tmp_path, monkeypatch, capsys):
    import migrate_v2
    monkeypatch.setattr(migrate_v2, "generate_nous", lambda result: "soul Other {}\n")
    rc, text = migrate(tmp_path, "a.py", CLASS.format(init="self.n = 1"))
    assert (rc, text) == (1, None) and "nothing written" in capsys.readouterr().err


def test_force_keeps_the_mode_of_the_file(tmp_path):
    out = tmp_path / "out.nous"
    out.write_text("MINE")
    out.chmod(0o640)
    assert migrate(tmp_path, "a.yaml", "model: gpt-4o\n", force=True)[0] == 0
    assert out.stat().st_mode & 0o777 == 0o640


@pytest.mark.parametrize("files", [{}, {"a.yaml": "- 1\n"}, {"agents.yaml": "a: {role: R}\n"}])
def test_directory_without_an_agent_writes_nothing(tmp_path, files, capsys):
    agents = tmp_path / "agents"
    agents.mkdir()
    for name, text in files.items():
        (agents / name).write_text(text)
    out = tmp_path / "out.nous"
    assert cli.cmd_migrate(argparse.Namespace(file=str(agents), output=str(out), force=False)) == 1
    assert not out.exists() and "nothing written" in capsys.readouterr().err
