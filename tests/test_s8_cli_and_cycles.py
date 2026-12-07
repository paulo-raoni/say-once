"""S8 item 4c: the parser lives in cli.py, no module imports main, no new import cycle appears, and
no module reaches another module's private name.

The test reads every solution/lib/say_once/*.py with `ast`, never with a regex, so a comment that
names `enforce._SCAN_SKIP` is not a use. It builds the import graph from every form of import:
`import say_once.x`, `from say_once import x`, `from say_once.x import y`, the relative forms, each
at the top of a file or inside a function (a lazy import), and `importlib.import_module("say_once.x")`
with a string literal.

main.py loads the modules it dispatches to by a computed name ("say_once." + name). That is not read
as an edge: main is a source of no cycle once nothing imports it, and loading by name is item 4e's
question.
"""

import ast
import glob
import os
import sys
import unittest

# This module imports say_once without `support`, so it sets the flag itself: run alone and without -B
# it would write solution/lib/say_once/__pycache__.
sys.dont_write_bytecode = True

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "solution", "lib", "say_once")

# The cycles that are kept on purpose. Each is a lazy import or an importlib load. Breaking one would
# change which modules a command loads, and so what secrets.own_text returns (it reads the strings
# of every loaded say_once module): a behaviour change item 4 forbids. A new cycle is not on this
# list, so it fails the test. Each cycle is written as its modules in order, starting at the first
# in alphabetical order.
KEPT_CYCLES = {
    ("backstop", "guard"),                         # guard imports backstop inside two functions
    ("common", "secrets"),                         # common imports secrets inside two functions
    ("common", "store", "secrets"),                # common imports store inside two functions
    ("enforce", "remember"),                       # remember imports enforce inside four functions
    ("enforce", "remember", "written"),            # through written
    ("enforce", "written"),                        # enforce loads written lazily, written loads enforce by name
    ("enforce", "written", "tidy", "remember"),    # written loads tidy by name
    ("remember", "written", "tidy"),
}

# Private names another module may still reach. The splitters: item 4d merges them, and renaming
# them now is churn 4d redoes.
KEPT_PRIVATE = {
    "_split_segments", "_split_redirects",
}


def read_sources():
    out = {}
    for path in sorted(glob.glob(os.path.join(LIB, "*.py"))):
        name = os.path.basename(path)[:-3]
        if name != "__init__":
            with open(path, encoding="utf-8") as f:
                out[name] = f.read()
    return out


def _target(dotted, modules):
    """The module of say_once that a dotted name such as 'say_once.enforce' names, or None."""
    parts = dotted.split(".")
    if parts[0] == "say_once" and len(parts) > 1 and parts[1] in modules:
        return parts[1]
    return None


def analyse(sources):
    """(edges, private) for {module name: source}.

    edges: {(importer, imported): [line, ...]}. private: [(module, imported module, name, line)].
    """
    modules = set(sources)
    edges, private = {}, []

    def edge(src, dst, line):
        if dst != src:
            edges.setdefault((src, dst), []).append(line)

    for name, text in sorted(sources.items()):
        tree = ast.parse(text)
        alias = {}  # a local name -> the say_once module it stands for
        getters = {}  # a function of this file -> the module it returns
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    dst = _target(a.name, modules)
                    if dst:
                        edge(name, dst, node.lineno)
                        alias[a.asname or "say_once"] = dst if a.asname else alias.get("say_once")
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:  # from . import x, from .x import y
                    base = ("say_once." + base) if base else "say_once"
                if base == "say_once":
                    for a in node.names:
                        if a.name in modules:
                            edge(name, a.name, node.lineno)
                            alias[a.asname or a.name] = a.name
                else:
                    dst = _target(base, modules)
                    if dst:
                        edge(name, dst, node.lineno)
                        for a in node.names:
                            if a.name.startswith("_") and not a.name.startswith("__") and dst != name:
                                private.append((name, dst, a.name, node.lineno))
            elif isinstance(node, ast.Call) and _is_import_module(node):
                dst = _target(node.args[0].value, modules)
                if dst:
                    edge(name, dst, node.lineno)
        # A function that returns a module: `def _enforce(): return importlib.import_module(...)`.
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                for sub in ast.walk(node):
                    if (isinstance(sub, ast.Return) and isinstance(sub.value, ast.Call)
                            and _is_import_module(sub.value)):
                        dst = _target(sub.value.args[0].value, modules)
                        if dst:
                            getters[node.name] = dst
                    elif (isinstance(sub, ast.Return) and isinstance(sub.value, ast.Name)
                          and sub.value.id in alias):
                        getters[node.name] = alias[sub.value.id]
        # `x = _enforce()`: x stands for that module. So do `s = secrets` (a plain local alias)
        # and `m = importlib.import_module("say_once.x")`.
        for node in ast.walk(tree):
            if not isinstance(node, ast.Assign):
                continue
            dst = None
            if (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                    and node.value.func.id in getters):
                dst = getters[node.value.func.id]
            elif isinstance(node.value, ast.Call) and _is_import_module(node.value):
                dst = _target(node.value.args[0].value, modules)
            elif isinstance(node.value, ast.Name):
                dst = alias.get(node.value.id)
            if dst:
                for t in node.targets:
                    if isinstance(t, ast.Name):
                        alias[t.id] = dst

        def module_of(expr):
            if isinstance(expr, ast.Name):
                return alias.get(expr.id)
            if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name):
                return getters.get(expr.func.id)
            # `say_once.secrets._x`, after `import say_once.secrets`.
            if (isinstance(expr, ast.Attribute) and isinstance(expr.value, ast.Name)
                    and expr.value.id == "say_once" and expr.attr in modules):
                return expr.attr
            return None

        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                attr = node.attr
                if attr.startswith("_") and not attr.startswith("__"):
                    dst = module_of(node.value)
                    if dst and dst != name:
                        private.append((name, dst, attr, node.lineno))
    return edges, sorted(set(private))


def _is_import_module(call):
    f = call.func
    return (isinstance(f, ast.Attribute) and f.attr == "import_module" and call.args
            and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str))


def cycles(edges):
    """Every simple cycle of the import graph, as a tuple of modules that starts at the first by name."""
    graph = {}
    for src, dst in edges:
        graph.setdefault(src, set()).add(dst)
    found = set()

    def walk(start, cur, path):
        for nxt in sorted(graph.get(cur, ())):
            if nxt == start:
                found.add(tuple(path))
            elif nxt not in path and nxt > start:
                walk(start, nxt, path + [nxt])

    for start in sorted(graph):
        walk(start, start, [start])
    return found


def problems(sources):
    """The lines that tell what is wrong, empty when nothing is."""
    edges, private = analyse(sources)
    lines = []
    for (src, dst), where in sorted(edges.items()):
        if dst == "main":
            lines.append("%s imports main (line %s)" % (src, ", ".join(map(str, where))))
    found = cycles(edges)
    for c in sorted(found - KEPT_CYCLES):
        lines.append("new import cycle: " + " -> ".join(c + (c[0],)))
    for c in sorted(KEPT_CYCLES - found):
        lines.append("a kept cycle is gone, take it off KEPT_CYCLES: " + " -> ".join(c + (c[0],)))
    for src, dst, attr, line in private:
        if attr not in KEPT_PRIVATE:
            lines.append("%s reaches %s.%s (line %d)" % (src, dst, attr, line))
    return lines


class CliAndCyclesTest(unittest.TestCase):
    def test_the_tree_is_clean(self):
        found = problems(read_sources())
        self.assertEqual(found, [], "\n" + "\n".join(found))

    def test_the_parser_lives_in_cli(self):
        sources = read_sources()
        self.assertIn("class Parser(", sources["cli"])
        self.assertNotIn("class Parser(", sources["main"])
        sys.path.insert(0, os.path.join(LIB, ".."))
        try:
            from say_once import cli
            self.assertTrue(hasattr(cli, "Parser"))
        finally:
            sys.path.pop(0)

    def test_the_kept_private_names_are_not_reached_from_lib(self):
        # The kept names are exempt, not used: if a module starts to use one, it should say so here.
        _, private = analyse(read_sources())
        used = sorted({attr for _, _, attr, _ in private if attr in KEPT_PRIVATE})
        self.assertEqual(used, ["_split_redirects", "_split_segments"])

    # Planted violations: each kind must make the check fail, on the real sources plus one line.
    def planted(self, module, extra):
        sources = read_sources()
        sources[module] = sources[module] + "\n" + extra + "\n"
        return problems(sources)

    def test_an_import_of_main_fails(self):
        found = self.planted("store", "from say_once.main import Parser")
        self.assertTrue(any(l.startswith("store imports main") for l in found), found)

    def test_a_new_cycle_fails(self):
        found = self.planted("state", "def _x():\n    from say_once import usage")
        self.assertTrue(any("new import cycle: state -> usage -> state" in l for l in found), found)

    def test_a_lazy_import_by_name_counts_as_an_edge(self):
        found = self.planted("state", "import importlib\ndef _x():\n    return importlib.import_module('say_once.usage')")
        self.assertTrue(any("new import cycle: state -> usage -> state" in l for l in found), found)

    def test_a_private_reference_fails(self):
        found = self.planted("store", "from say_once import secrets\ndef _x():\n    return secrets._read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_private_import_fails(self):
        found = self.planted("store", "from say_once.secrets import _read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_private_reference_through_a_local_module_name_fails(self):
        found = self.planted("store", "def _g():\n    import importlib\n    return importlib.import_module('say_once.secrets')\n"
                                      "def _x():\n    s = _g()\n    return s._read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_private_reference_through_a_plain_local_alias_fails(self):
        found = self.planted("store", "from say_once import secrets\ndef _x():\n    s = secrets\n    return s._read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_dotted_private_reference_after_import_fails(self):
        found = self.planted("store", "import say_once.secrets\ndef _x():\n    return say_once.secrets._read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_private_reference_through_an_import_module_assignment_fails(self):
        found = self.planted("store", "import importlib\ndef _x():\n    m = importlib.import_module('say_once.secrets')\n    return m._read_env_values")
        self.assertTrue(any(l.startswith("store reaches secrets._read_env_values") for l in found), found)

    def test_a_comment_and_an_object_attribute_are_not_references(self):
        found = self.planted("store", "# secrets._read_env_values is not used\ndef _x(ctx):\n    return ctx._cache, ctx.__class__")
        self.assertEqual(found, problems(read_sources()))


if __name__ == "__main__":
    unittest.main()
