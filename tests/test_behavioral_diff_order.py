import os
from pathlib import Path
import subprocess
import sys

from ast_nodes import (
    DnaNode, FieldDeclNode, GeneNode, MemoryNode, NervousSystemNode,
    NousProgram, RouteNode, SoulNode,
)
from behavioral_diff import behavioral_diff

ROOT = Path(__file__).resolve().parents[1]


def example():
    names = ("Zulu", "Beta", "Oscar", "Alpha")
    old = NousProgram(souls=[SoulNode(name=name) for name in names])
    new = NousProgram(
        souls=[SoulNode(name=name, senses=["sample"]) for name in names],
        nervous_system=NervousSystemNode(routes=[
            RouteNode(source=a, target=b)
            for a, b in zip(names, ["Beta", "Zulu", "Alpha", "Oscar"])
        ]),
    )
    return behavioral_diff(old, new)


def test_same_input_across_hash_seeds():
    script = (
        "import json, runpy; "
        "case = runpy.run_path('tests/test_behavioral_diff_order.py')['example']; "
        "print(json.dumps(case().to_dict(), sort_keys=True))"
    )
    outputs = [subprocess.check_output(
        [sys.executable, "-B", "-c", script], cwd=ROOT,
        env=dict(os.environ, PYTHONHASHSEED=seed), timeout=30,
    ) for seed in ("0", "1", "42")]
    assert outputs[0] == outputs[1] == outputs[2]
    result = example()
    assert result.souls_modified == ["Alpha", "Beta", "Oscar", "Zulu"]
    assert sum(i.category == "deadlock" for i in result.items) == 2


def test_memory_and_gene_names():
    def version(*names):
        return NousProgram(souls=[SoulNode(
            name="Watcher",
            memory=MemoryNode(fields=[FieldDeclNode(name=n, type_expr="int") for n in names]),
            dna=DnaNode(genes=[GeneNode(name=n, value=1) for n in names]),
        )])
    result = behavioral_diff(version("x", "keep"), version("z", "keep", "a"))
    assert [i.message for i in result.items if i.category == "memory"] == [
        "Soul Watcher: memory field added: a: int",
        "Soul Watcher: memory field added: z: int",
        "Soul Watcher: memory field removed: x",
    ]
    assert [i.message for i in result.items if i.category == "evolution"] == [
        "Soul Watcher: DNA gene added: a",
        "Soul Watcher: DNA gene added: z",
        "Soul Watcher: DNA gene removed: x",
    ]


def test_changed_memory_is_reported_without_default_values():
    def version(kind, value):
        field = FieldDeclNode(name="state", type_expr=kind, default=value)
        return NousProgram(souls=[SoulNode(name="Worker", memory=MemoryNode(fields=[field]))])

    old = version("string", "previous")
    assert not behavioral_diff(old, old).souls_modified
    for new in [version("string", "replacement"), version("int", 0)]:
        result = behavioral_diff(old, new)
        assert result.souls_modified == ["Worker"]
        assert [i.message for i in result.items if i.category == "memory"] == [
            "Soul Worker: memory field changed: state"
        ]
