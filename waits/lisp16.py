"""Stanford LISP 1.6 Interpreter for WAITS.

Supports S-expression reader (quotes, dotted pairs, ; comments, numbers,
strings), closures/LAMBDA/LABEL, DE/DEFUN/DF, COND, IF, PROG (GO/RETURN),
PROGN, LET, SETQ, CAR..CDDDR, MAPCAR, APPLY, EVAL, PUTPROP/GET, arithmetic
(PLUS/DIFFERENCE/TIMES/QUOTIENT/REMAINDER/ADD1/SUB1/GREATERP/LESSP), and
(DSKIN file.lsp[PRJ,PRG]) to load files directly from the WAITS filesystem.
"""

from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from waits.fs import PPN, WAITSFileSystem
from waits.tty import Terminal, WAITSInterrupt


class LispError(Exception):
    """Raised on LISP 1.6 syntax or runtime error."""


class Symbol(str):
    """Interned uppercase LISP symbol."""


NIL = Symbol("NIL")
T_SYM = Symbol("T")


def sym(name: str) -> Symbol:
    return Symbol(name.upper())


@dataclass
class Cons:
    car: Any
    cdr: Any


@dataclass
class Closure:
    params: List[Symbol]
    body: List[Any]
    env: "LispEnv"
    fexpr: bool = False


class _ProgReturn(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class _ProgGo(Exception):
    def __init__(self, label: Symbol) -> None:
        self.label = label


class LispEnv:
    def __init__(self, parent: Optional["LispEnv"] = None) -> None:
        self.parent = parent
        self.bindings: Dict[Symbol, Any] = {}

    def get(self, name: Symbol) -> Any:
        if name in self.bindings:
            return self.bindings[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise LispError(f"UNBOUND VARIABLE: {name}")

    def set_local(self, name: Symbol, val: Any) -> Any:
        self.bindings[name] = val
        return val

    def set_var(self, name: Symbol, val: Any) -> Any:
        cur: Optional[LispEnv] = self
        while cur is not None:
            if name in cur.bindings:
                cur.bindings[name] = val
                return val
            cur = cur.parent
        self.bindings[name] = val
        return val


def is_nil(x: Any) -> bool:
    return x is None or x is NIL or (isinstance(x, Symbol) and x == "NIL")


def is_truthy(x: Any) -> bool:
    return not is_nil(x)


def py_list_to_cons(items: List[Any]) -> Any:
    res: Any = NIL
    for item in reversed(items):
        res = Cons(item, res)
    return res


def cons_to_py_list(expr: Any) -> List[Any]:
    out: List[Any] = []
    cur = expr
    while isinstance(cur, Cons):
        out.append(cur.car)
        cur = cur.cdr
    if not is_nil(cur):
        raise LispError("Expected proper list, got dotted pair")
    return out


def format_sexpr(expr: Any) -> str:
    if expr is None or is_nil(expr):
        return "NIL"
    if expr is True:
        return "T"
    if isinstance(expr, Symbol):
        return str(expr)
    if isinstance(expr, str):
        escaped = expr.replace('"', '\\"')
        return f'"{escaped}"'
    if isinstance(expr, (int, float)):
        if isinstance(expr, float) and expr.is_integer():
            return str(int(expr))
        return str(expr)
    if isinstance(expr, Cons):
        parts: List[str] = []
        cur: Any = expr
        while isinstance(cur, Cons):
            parts.append(format_sexpr(cur.car))
            cur = cur.cdr
        if not is_nil(cur):
            parts.append(".")
            parts.append(format_sexpr(cur))
        return "(" + " ".join(parts) + ")"
    if isinstance(expr, Closure):
        kind = "FEXPR" if expr.fexpr else "EXPR"
        return f"#{kind}({len(expr.params)})"
    if callable(expr):
        return "#SUBR"
    return str(expr)


def tokenize_lisp(text: str) -> List[str]:
    tokens: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch == ";":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if ch in ("(", ")", "'", "."):
            # Distinguish dotted pair '.' vs decimal float '.5' or number '1.5'
            if ch == "." and i + 1 < n and text[i + 1].isdigit():
                pass
            else:
                tokens.append(ch)
                i += 1
                continue
        if ch == '"':
            i += 1
            buf: List[str] = []
            while i < n and text[i] != '"':
                if text[i] == "\\" and i + 1 < n:
                    i += 1
                buf.append(text[i])
                i += 1
            if i >= n:
                raise LispError("Unterminated string literal")
            i += 1
            tokens.append('"' + "".join(buf) + '"')
            continue
        j = i
        while j < n and not text[j].isspace() and text[j] not in ("(", ")", ";", '"'):
            j += 1
        tokens.append(text[i:j])
        i = j
    return tokens


def parse_tokens(tokens: List[str], pos: int = 0) -> Tuple[Any, int]:
    if pos >= len(tokens):
        raise LispError("Unexpected EOF in S-expression")
    tok = tokens[pos]
    if tok == "'":
        val, next_pos = parse_tokens(tokens, pos + 1)
        return Cons(sym("QUOTE"), Cons(val, NIL)), next_pos
    if tok == "(":
        pos += 1
        items: List[Any] = []
        while pos < len(tokens) and tokens[pos] != ")":
            if tokens[pos] == ".":
                if not items:
                    raise LispError("Invalid dotted pair")
                cdr_val, pos = parse_tokens(tokens, pos + 1)
                if pos >= len(tokens) or tokens[pos] != ")":
                    raise LispError("Expected ')' after dotted pair")
                pos += 1
                res: Any = cdr_val
                for item in reversed(items):
                    res = Cons(item, res)
                return res, pos
            item, pos = parse_tokens(tokens, pos)
            items.append(item)
        if pos >= len(tokens):
            raise LispError("Missing ')'")
        return py_list_to_cons(items), pos + 1
    if tok == ")":
        raise LispError("Unexpected ')'")
    if tok.startswith('"') and tok.endswith('"'):
        return tok[1:-1], pos + 1
    try:
        if "." in tok or "e" in tok.lower():
            return float(tok), pos + 1
        return int(tok), pos + 1
    except ValueError:
        return sym(tok), pos + 1


def parse_all_sexprs(text: str) -> List[Any]:
    tokens = tokenize_lisp(text)
    pos = 0
    out: List[Any] = []
    while pos < len(tokens):
        expr, pos = parse_tokens(tokens, pos)
        out.append(expr)
    return out


class Lisp16:
    """Stanford LISP 1.6 evaluator bound to a terminal and WAITS filesystem."""

    def __init__(
        self,
        fs: WAITSFileSystem,
        term: Terminal,
        ppn: PPN,
    ) -> None:
        self.fs = fs
        self.term = term
        self.ppn = ppn
        self.global_env = LispEnv()
        self.props: Dict[Symbol, Dict[Symbol, Any]] = {}
        self._init_builtins()

    def _init_builtins(self) -> None:
        g = self.global_env
        g.set_local(NIL, NIL)
        g.set_local(T_SYM, T_SYM)

        def b_car(x: Any) -> Any:
            if is_nil(x):
                return NIL
            if isinstance(x, Cons):
                return x.car
            raise LispError(f"CAR of non-cons: {format_sexpr(x)}")

        def b_cdr(x: Any) -> Any:
            if is_nil(x):
                return NIL
            if isinstance(x, Cons):
                return x.cdr
            raise LispError(f"CDR of non-cons: {format_sexpr(x)}")

        def make_cxr(ops: str) -> Callable[[Any], Any]:
            def fn(x: Any) -> Any:
                cur = x
                for ch in reversed(ops):
                    cur = b_car(cur) if ch == "A" else b_cdr(cur)
                return cur
            return fn

        g.set_local(sym("CAR"), b_car)
        g.set_local(sym("CDR"), b_cdr)
        for combo in (
            "AA", "AD", "DA", "DD",
            "AAA", "AAD", "ADA", "ADD", "DAA", "DAD", "DDA", "DDD",
        ):
            g.set_local(sym(f"C{combo}R"), make_cxr(combo))

        g.set_local(sym("CONS"), lambda a, b: Cons(a, b))
        g.set_local(sym("LIST"), lambda *args: py_list_to_cons(list(args)))
        g.set_local(sym("ATOM"), lambda x: T_SYM if not isinstance(x, Cons) else NIL)
        g.set_local(sym("NULL"), lambda x: T_SYM if is_nil(x) else NIL)
        g.set_local(sym("NOT"), lambda x: T_SYM if is_nil(x) else NIL)
        g.set_local(sym("NUMBERP"), lambda x: T_SYM if isinstance(x, (int, float)) else NIL)
        g.set_local(sym("LISTP"), lambda x: T_SYM if (isinstance(x, Cons) or is_nil(x)) else NIL)
        g.set_local(sym("SYMBOLP"), lambda x: T_SYM if isinstance(x, Symbol) else NIL)

        def b_eq(a: Any, b: Any) -> Symbol:
            if is_nil(a) and is_nil(b):
                return T_SYM
            if isinstance(a, Symbol) and isinstance(b, Symbol):
                return T_SYM if a == b else NIL
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                return T_SYM if a == b else NIL
            return T_SYM if a is b else NIL

        def b_equal(a: Any, b: Any) -> Symbol:
            if is_nil(a) and is_nil(b):
                return T_SYM
            if isinstance(a, Cons) and isinstance(b, Cons):
                return T_SYM if (b_equal(a.car, b.car) == T_SYM and b_equal(a.cdr, b.cdr) == T_SYM) else NIL
            if type(a) is type(b) and a == b:
                return T_SYM
            if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a == b:
                return T_SYM
            return NIL

        g.set_local(sym("EQ"), b_eq)
        g.set_local(sym("EQUAL"), b_equal)

        def b_append(*lists: Any) -> Any:
            acc: List[Any] = []
            for lst in lists:
                if not is_nil(lst):
                    acc.extend(cons_to_py_list(lst))
            return py_list_to_cons(acc)

        def b_reverse(lst: Any) -> Any:
            if is_nil(lst):
                return NIL
            return py_list_to_cons(list(reversed(cons_to_py_list(lst))))

        def b_length(lst: Any) -> int:
            if is_nil(lst):
                return 0
            if isinstance(lst, str):
                return len(lst)
            return len(cons_to_py_list(lst))

        def b_member(item: Any, lst: Any) -> Any:
            cur = lst
            while isinstance(cur, Cons):
                if b_equal(item, cur.car) == T_SYM:
                    return cur
                cur = cur.cdr
            return NIL

        def b_assoc(key: Any, alist: Any) -> Any:
            cur = alist
            while isinstance(cur, Cons):
                pair = cur.car
                if isinstance(pair, Cons) and b_equal(key, pair.car) == T_SYM:
                    return pair
                cur = cur.cdr
            return NIL

        def b_nth(n: int, lst: Any) -> Any:
            items = cons_to_py_list(lst)
            idx = int(n)
            return items[idx] if 0 <= idx < len(items) else NIL

        g.set_local(sym("APPEND"), b_append)
        g.set_local(sym("REVERSE"), b_reverse)
        g.set_local(sym("LENGTH"), b_length)
        g.set_local(sym("MEMBER"), b_member)
        g.set_local(sym("ASSOC"), b_assoc)
        g.set_local(sym("NTH"), b_nth)

        # Arithmetic
        def num_reduce(op: Callable[[Any, Any], Any], identity: Any = 0) -> Callable[..., Any]:
            def fn(*args: Any) -> Any:
                if not args:
                    return identity
                res = args[0]
                for a in args[1:]:
                    res = op(res, a)
                return res
            return fn

        g.set_local(sym("+"), num_reduce(operator.add, 0))
        g.set_local(sym("PLUS"), num_reduce(operator.add, 0))
        g.set_local(sym("*"), num_reduce(operator.mul, 1))
        g.set_local(sym("TIMES"), num_reduce(operator.mul, 1))

        def b_sub(*args: Any) -> Any:
            if not args:
                return 0
            if len(args) == 1:
                return -args[0]
            res = args[0]
            for a in args[1:]:
                res = res - a
            return res

        def b_div(a: Any, b: Any) -> Any:
            if b == 0:
                raise LispError("DIVISION BY ZERO")
            if isinstance(a, int) and isinstance(b, int):
                return a // b
            return a / b

        g.set_local(sym("-"), b_sub)
        g.set_local(sym("DIFFERENCE"), b_sub)
        g.set_local(sym("/"), b_div)
        g.set_local(sym("QUOTIENT"), b_div)
        g.set_local(sym("REMAINDER"), lambda a, b: a % b)
        g.set_local(sym("ADD1"), lambda a: a + 1)
        g.set_local(sym("SUB1"), lambda a: a - 1)
        g.set_local(sym("ABS"), abs)
        g.set_local(sym("EXPT"), lambda a, b: a ** b)
        g.set_local(sym("SQRT"), math.sqrt)
        g.set_local(sym("ZEROP"), lambda a: T_SYM if a == 0 else NIL)
        g.set_local(sym("MINUSP"), lambda a: T_SYM if a < 0 else NIL)
        g.set_local(sym(">"), lambda a, b: T_SYM if a > b else NIL)
        g.set_local(sym("GREATERP"), lambda a, b: T_SYM if a > b else NIL)
        g.set_local(sym("<"), lambda a, b: T_SYM if a < b else NIL)
        g.set_local(sym("LESSP"), lambda a, b: T_SYM if a < b else NIL)
        g.set_local(sym("="), lambda a, b: T_SYM if a == b else NIL)

        # Higher order & properties
        def b_mapcar(fn: Any, lst: Any) -> Any:
            items = cons_to_py_list(lst) if not is_nil(lst) else []
            return py_list_to_cons([self.apply_fn(fn, [x]) for x in items])

        def b_apply(fn: Any, arglist: Any) -> Any:
            args = cons_to_py_list(arglist) if not is_nil(arglist) else []
            return self.apply_fn(fn, args)

        def b_funcall(fn: Any, *args: Any) -> Any:
            return self.apply_fn(fn, list(args))

        def b_putprop(symbol_name: Any, val: Any, prop: Any) -> Any:
            s_key = sym(str(symbol_name))
            p_key = sym(str(prop))
            self.props.setdefault(s_key, {})[p_key] = val
            return val

        def b_get(symbol_name: Any, prop: Any) -> Any:
            s_key = sym(str(symbol_name))
            p_key = sym(str(prop))
            return self.props.get(s_key, {}).get(p_key, NIL)

        g.set_local(sym("MAPCAR"), b_mapcar)
        g.set_local(sym("APPLY"), b_apply)
        g.set_local(sym("FUNCALL"), b_funcall)
        g.set_local(sym("EVAL"), lambda x: self.eval(x, self.global_env))
        g.set_local(sym("PUTPROP"), b_putprop)
        g.set_local(sym("GET"), b_get)

        # I/O & DSKIN
        def b_print(x: Any) -> Any:
            self.term.writeline(format_sexpr(x))
            return x

        def b_prin1(x: Any) -> Any:
            self.term.write(format_sexpr(x))
            return x

        def b_terpri() -> Symbol:
            self.term.writeline("")
            return NIL

        def b_read() -> Any:
            line = self.term.readline("")
            exprs = parse_all_sexprs(line)
            return exprs[0] if exprs else NIL

        g.set_local(sym("PRINT"), b_print)
        g.set_local(sym("PRIN1"), b_prin1)
        g.set_local(sym("TERPRI"), b_terpri)
        g.set_local(sym("READ"), b_read)

    def _eval_dskin(self, args: List[Any]) -> Any:
        if not args:
            raise LispError("Usage: (DSKIN filename.lsp)")
        spec = str(args[0])
        if spec.startswith('"') and spec.endswith('"'):
            spec = spec[1:-1]
        wf = self.fs.resolve_file(
            spec,
            self.ppn,
            search_exts=("LSP", ""),
            fallback_ppns=(PPN("1", "JMC"), PPN("1", "3")),
        )
        if wf is None:
            raise LispError(f"FILE NOT FOUND: {spec}")
        last = NIL
        for expr in parse_all_sexprs(wf.content):
            last = self.eval(expr, self.global_env)
        return last

    def apply_fn(self, fn: Any, args: List[Any]) -> Any:
        if isinstance(fn, Symbol):
            fn = self.global_env.get(fn)
        if isinstance(fn, Closure):
            call_env = LispEnv(fn.env)
            for idx, p in enumerate(fn.params):
                call_env.set_local(p, args[idx] if idx < len(args) else NIL)
            res: Any = NIL
            for form in fn.body:
                res = self.eval(form, call_env)
            return res
        if callable(fn):
            return fn(*args)
        raise LispError(f"NOT A FUNCTION: {format_sexpr(fn)}")

    def eval(self, expr: Any, env: Optional[LispEnv] = None) -> Any:
        if env is None:
            env = self.global_env
        if isinstance(expr, (int, float, str)) and not isinstance(expr, Symbol):
            return expr
        if isinstance(expr, Symbol):
            if expr == NIL or expr == T_SYM:
                return expr
            return env.get(expr)
        if not isinstance(expr, Cons):
            return expr

        op = expr.car
        args_list = cons_to_py_list(expr.cdr)

        if isinstance(op, Symbol):
            if op == "QUOTE":
                return args_list[0] if args_list else NIL
            if op == "COND":
                for clause in args_list:
                    c_items = cons_to_py_list(clause)
                    if not c_items:
                        continue
                    test_val = self.eval(c_items[0], env)
                    if is_truthy(test_val):
                        if len(c_items) == 1:
                            return test_val
                        res: Any = NIL
                        for body_form in c_items[1:]:
                            res = self.eval(body_form, env)
                        return res
                return NIL
            if op == "IF":
                test_val = self.eval(args_list[0], env)
                if is_truthy(test_val):
                    return self.eval(args_list[1], env)
                return self.eval(args_list[2], env) if len(args_list) > 2 else NIL
            if op == "AND":
                res: Any = T_SYM
                for a in args_list:
                    res = self.eval(a, env)
                    if is_nil(res):
                        return NIL
                return res
            if op == "OR":
                for a in args_list:
                    res = self.eval(a, env)
                    if is_truthy(res):
                        return res
                return NIL
            if op in ("LAMBDA", "NLAMBDA"):
                params = cons_to_py_list(args_list[0]) if not is_nil(args_list[0]) else []
                return Closure(
                    params=[sym(str(p)) for p in params],
                    body=args_list[1:],
                    env=env,
                    fexpr=(op == "NLAMBDA"),
                )
            if op in ("DE", "DEFUN", "DF"):
                fn_name = sym(str(args_list[0]))
                params = cons_to_py_list(args_list[1]) if not is_nil(args_list[1]) else []
                closure = Closure(
                    params=[sym(str(p)) for p in params],
                    body=args_list[2:],
                    env=env,
                    fexpr=(op == "DF"),
                )
                self.global_env.set_local(fn_name, closure)
                return fn_name
            if op == "SETQ":
                res = NIL
                for i in range(0, len(args_list), 2):
                    var_sym = sym(str(args_list[i]))
                    res = self.eval(args_list[i + 1], env)
                    env.set_var(var_sym, res)
                return res
            if op == "SET":
                var_sym = sym(str(self.eval(args_list[0], env)))
                val = self.eval(args_list[1], env)
                return env.set_var(var_sym, val)
            if op == "PROGN":
                res = NIL
                for form in args_list:
                    res = self.eval(form, env)
                return res
            if op == "LET":
                bindings = cons_to_py_list(args_list[0]) if not is_nil(args_list[0]) else []
                let_env = LispEnv(env)
                for b in bindings:
                    if isinstance(b, Cons):
                        b_list = cons_to_py_list(b)
                        let_env.set_local(
                            sym(str(b_list[0])),
                            self.eval(b_list[1], env) if len(b_list) > 1 else NIL,
                        )
                    else:
                        let_env.set_local(sym(str(b)), NIL)
                res = NIL
                for form in args_list[1:]:
                    res = self.eval(form, let_env)
                return res
            if op == "PROG":
                vars_list = cons_to_py_list(args_list[0]) if not is_nil(args_list[0]) else []
                prog_env = LispEnv(env)
                for v in vars_list:
                    prog_env.set_local(sym(str(v)), NIL)
                body_forms = args_list[1:]
                labels: Dict[Symbol, int] = {
                    f: idx for idx, f in enumerate(body_forms) if isinstance(f, Symbol)
                }
                pc = 0
                try:
                    while pc < len(body_forms):
                        form = body_forms[pc]
                        if isinstance(form, Symbol):
                            pc += 1
                            continue
                        try:
                            self.eval(form, prog_env)
                            pc += 1
                        except _ProgGo as g_exc:
                            if g_exc.label not in labels:
                                raise LispError(f"UNKNOWN GO LABEL: {g_exc.label}") from g_exc
                            pc = labels[g_exc.label] + 1
                    return NIL
                except _ProgReturn as r_exc:
                    return r_exc.value
            if op == "GO":
                raise _ProgGo(sym(str(args_list[0])))
            if op == "RETURN":
                val = self.eval(args_list[0], env) if args_list else NIL
                raise _ProgReturn(val)
            if op == "DSKIN":
                return self._eval_dskin(args_list)
            if op in ("EXIT", "QUIT"):
                raise EOFError()

        if isinstance(op, Cons) and op.car == "LABEL":
            l_args = cons_to_py_list(op.cdr)
            lbl_name = sym(str(l_args[0]))
            lbl_env = LispEnv(env)
            fn_obj = self.eval(l_args[1], lbl_env)
            lbl_env.set_local(lbl_name, fn_obj)
            evaled_args = [self.eval(a, env) for a in args_list]
            return self.apply_fn(fn_obj, evaled_args)

        fn_val = self.eval(op, env)
        if isinstance(fn_val, Closure) and fn_val.fexpr:
            return self.apply_fn(fn_val, args_list)
        evaled_args = [self.eval(a, env) for a in args_list]
        return self.apply_fn(fn_val, evaled_args)


def run_lisp_file(
    fs: WAITSFileSystem,
    term: Terminal,
    ppn: PPN,
    file_spec: str,
) -> None:
    interp = Lisp16(fs, term, ppn)
    wf = fs.resolve_file(
        file_spec,
        ppn,
        search_exts=("LSP", ""),
        fallback_ppns=(PPN("1", "JMC"), PPN("1", "3")),
    )
    if wf is None:
        term.writeline(f"?FILE NOT FOUND: {file_spec}")
        return
    try:
        for expr in parse_all_sexprs(wf.content):
            interp.eval(expr)
    except LispError as exc:
        term.writeline(f"?LISP ERROR: {exc}")


def run_lisp_repl(fs: WAITSFileSystem, term: Terminal, ppn: PPN) -> None:
    from waits.complete import make_lisp_completer

    interp = Lisp16(fs, term, ppn)
    lisp_completer = make_lisp_completer(interp, fs, ppn)
    term.writeline(
        "STANFORD LISP 1.6 (SAIL PDP-10)\n"
        "Type S-expressions at '*', (DSKIN DIFF.LSP[1,JMC]) to load demos, or (EXIT)."
    )
    buf: List[str] = []
    while True:
        prompt = "* " if not buf else "  "
        try:
            line = term.readline(prompt, completer=lisp_completer)
        except EOFError:
            break
        except WAITSInterrupt:
            buf.clear()
            term.writeline("^C")
            continue
        if not line.strip() and not buf:
            continue
        if line.strip().upper() in ("EXIT", "QUIT", "BYE"):
            break
        buf.append(line)
        joined = "\n".join(buf)
        # Check balanced parentheses before attempting parse
        depth = 0
        in_str = False
        for ch in joined:
            if ch == '"':
                in_str = not in_str
            elif not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
        if depth > 0:
            continue
        buf.clear()
        try:
            for expr in parse_all_sexprs(joined):
                val = interp.eval(expr)
                term.writeline(format_sexpr(val))
        except EOFError:
            break
        except LispError as exc:
            term.writeline(f"?LISP ERROR: {exc}")
