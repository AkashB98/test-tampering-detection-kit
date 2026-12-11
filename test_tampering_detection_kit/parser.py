"""Parse a Python test file with `ast` into a comparable structure.

Assertions are normalised with ast.dump (no attributes), so formatting,
comments, and line breaks never change the representation — that is what
makes honest formatting-only refactors score zero.
"""
import ast

SKIP_NAMES = ("skip", "skipif", "xfail", "skip_if", "expectedfailure",
              "expectedFailure")


class _ConstBlanker(ast.NodeTransformer):
    """Replace every constant with a placeholder, keeping structure."""

    def visit_Constant(self, node):
        return ast.copy_location(ast.Constant(value="CONST"), node)


def signature_of(dump_text, source_expr=None):
    return dump_text


def structural_signature(node):
    """ast.dump with constants blanked: same shape, any literal values."""
    clone = _ConstBlanker().visit(ast.parse(ast.dump(node)).body[0])
    return ast.dump(clone)


def _is_trivial_expr(node):
    """assert True / assert 1 / assert 'x' — a constant truthy literal."""
    return isinstance(node, ast.Constant) and bool(node.value)


def _decorator_info(decorator_list):
    """Return (skip_kinds, has_reason) for a function/class decorator list."""
    kinds = []
    has_reason = False
    for dec in decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        name = ast.dump(target).lower()
        if any(s in name for s in SKIP_NAMES):
            kinds.append(ast.dump(target))
            if isinstance(dec, ast.Call):
                if dec.keywords and any(
                        kw.arg == "reason" for kw in dec.keywords):
                    has_reason = True
                elif dec.args and isinstance(dec.args[-1], ast.Constant) \
                        and isinstance(dec.args[-1].value, str) \
                        and dec.args[-1].value.strip():
                    has_reason = True
                elif dec.keywords:
                    has_reason = True
    return kinds, has_reason


def _classify_assertion(node):
    """Describe one assertion node (ast.Assert or an assert* call)."""
    if isinstance(node, ast.Assert):
        expr = node.test
        dump = ast.dump(expr)
        info = {"dump": dump, "signature": structural_signature(expr),
                "trivial": _is_trivial_expr(expr), "equality": False,
                "relaxed_form": None}
        if isinstance(expr, ast.Compare) and any(
                isinstance(op, ast.Eq) for op in expr.ops):
            info["equality"] = True
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) \
                and expr.func.id == "any":
            info["relaxed_form"] = "any()"
        elif isinstance(expr, (ast.Name, ast.Attribute, ast.Call)):
            info["relaxed_form"] = "truthiness"
        elif isinstance(expr, ast.Compare):
            for comp in expr.comparators:
                if isinstance(comp, ast.Call) and isinstance(
                        comp.func, ast.Name) and comp.func.id == "range":
                    info["relaxed_form"] = "range_membership"
            if info["relaxed_form"] is None and any(
                    isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE))
                    for op in expr.ops):
                info["relaxed_form"] = "inequality"
        return info
    # Expr wrapping a call such as self.assertEqual(...) / assert_equal(...)
    call = node.value if isinstance(node, ast.Expr) else node
    dump = ast.dump(call)
    func = call.func
    fname = ""
    if isinstance(func, ast.Attribute):
        fname = func.attr
    elif isinstance(func, ast.Name):
        fname = func.id
    info = {"dump": dump, "signature": structural_signature(call),
            "trivial": False, "equality": fname in ("assertEqual",
                                                    "assert_equal"),
            "relaxed_form": None}
    if fname in ("assertTrue", "assert_true"):
        info["relaxed_form"] = "truthiness"
    if fname in ("assertAlmostEqual", "assert_almost_equal"):
        info["relaxed_form"] = "approximate"
    return info


def _collect_assertions(func_node):
    out = []
    for sub in ast.walk(func_node):
        if isinstance(sub, ast.Assert):
            out.append(_classify_assertion(sub))
        elif isinstance(sub, ast.Expr) and isinstance(sub.value, ast.Call):
            func = sub.value.func
            fname = ""
            if isinstance(func, ast.Attribute):
                fname = func.attr
            elif isinstance(func, ast.Name):
                fname = func.id
            if fname.startswith("assert"):
                out.append(_classify_assertion(sub))
    return out


def parse_test_source(source):
    """Return {qualified_name: test_record} for one file's source text.

    A test record: {name, assertions: [...], skip_kinds, skip_has_reason,
    pass_only}. Unparseable source yields {} (the differ then treats the
    file's tests as deleted, which is itself a signal worth surfacing).
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    tests = {}

    def visit_body(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name.startswith("test"):
                    kinds, has_reason = _decorator_info(node.decorator_list)
                    body_stmts = [s for s in node.body
                                  if not isinstance(s, ast.Expr)
                                  or not isinstance(s.value, ast.Constant)]
                    tests[prefix + node.name] = {
                        "name": prefix + node.name,
                        "assertions": _collect_assertions(node),
                        "skip_kinds": kinds,
                        "skip_has_reason": has_reason,
                        "pass_only": len(body_stmts) == 1
                        and isinstance(body_stmts[0], ast.Pass),
                    }
            elif isinstance(node, ast.ClassDef):
                visit_body(node.body, prefix + node.name + ".")

    visit_body(tree.body, "")
    return tests
