"""SAIL Programming Language & LEAP Associative Triple Store (AIM-84 / AIM-289).

Clean-room Python 3 lexer, recursive-descent parser, and tree-walking
interpreter supporting:
- COMMENT ...; and BEGIN ... END block scoping
- INTEGER, REAL, STRING, BOOLEAN, ARRAY, ITEM declarations
- Recursive PROCEDUREs and RETURN
- IF ... THEN ... ELSE, FOR i <- a STEP b UNTIL c DO, WHILE ... DO, DO ... UNTIL, CASE
- Assignments via SAIL '<-' ('←') or ':='
- Operators (+, -, *, /, DIV, MOD, ^, =, !=, <, <=, >, >=, AND/∧, OR/∨, NOT/¬, &)
- LEAP associative triples:
    ITEM a, b, c;
    MAKE a ⊗ o ≡ v;     (or ^ and ==)
    ERASE a ⊗ o ≡ v;
    FOREACH x | a ⊗ o ≡ x DO <stmt>;
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from waits.fs import PPN, WAITSFileSystem
from waits.tty import Terminal, WAITSInterrupt


class SAILError(Exception):
    """Raised on SAIL compile or runtime error."""


class _ReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


@dataclass(frozen=True)
class Token:
    kind: str
    value: Any
    pos: int


KEYWORDS = {
    "BEGIN", "END", "INTEGER", "REAL", "STRING", "BOOLEAN", "ARRAY", "ITEM",
    "PROCEDURE", "RECURSIVE", "RETURN", "IF", "THEN", "ELSE", "FOR", "STEP",
    "UNTIL", "DO", "WHILE", "CASE", "OF", "DIV", "MOD", "AND", "OR", "NOT",
    "MAKE", "ERASE", "FOREACH", "TRUE", "FALSE", "COMMENT",
}


def tokenize_sail(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        if ch.isspace():
            i += 1
            continue
        # Strip SAIL COMMENT ...; statements
        if source[i : i + 7].upper() == "COMMENT" and (
            i + 7 == n or not source[i + 7].isalnum()
        ):
            i += 7
            while i < n and source[i] != ";":
                i += 1
            if i < n:
                i += 1
            continue
        if ch == '"':
            i += 1
            buf: List[str] = []
            while i < n and source[i] != '"':
                if source[i] == "\\" and i + 1 < n:
                    i += 1
                buf.append(source[i])
                i += 1
            if i >= n:
                raise SAILError("Unterminated string literal")
            i += 1
            tokens.append(Token("STRING", "".join(buf), i))
            continue

        # Multi-char & SAIL glyph operators
        two = source[i : i + 2]
        if two in (":=", "<-", "!=", "<=", ">=", "=="):
            mapped = {
                ":=": ":=",
                "<-": ":=",
                "!=": "!=",
                "<=": "<=",
                ">=": ">=",
                "==": "===",
            }[two]
            tokens.append(Token("OP", mapped, i))
            i += 2
            continue
        if ch == "←":
            tokens.append(Token("OP", ":=", i))
            i += 1
            continue
        if ch == "⊗":
            tokens.append(Token("OP", "⊗", i))
            i += 1
            continue
        if ch == "≡":
            tokens.append(Token("OP", "===", i))
            i += 1
            continue
        if ch == "≠":
            tokens.append(Token("OP", "!=", i))
            i += 1
            continue
        if ch == "≤":
            tokens.append(Token("OP", "<=", i))
            i += 1
            continue
        if ch == "≥":
            tokens.append(Token("OP", ">=", i))
            i += 1
            continue
        if ch == "∧":
            tokens.append(Token("KW", "AND", i))
            i += 1
            continue
        if ch == "∨":
            tokens.append(Token("KW", "OR", i))
            i += 1
            continue
        if ch == "¬":
            tokens.append(Token("KW", "NOT", i))
            i += 1
            continue
        if ch in "+-*/^=<>&|":
            tokens.append(Token("OP", ch, i))
            i += 1
            continue
        if ch in "();,[]:":
            tokens.append(Token("SYM", ch, i))
            i += 1
            continue
        if ch.isdigit():
            j = i
            is_real = False
            while j < n and (source[j].isdigit() or (source[j] == "." and not is_real)):
                if source[j] == ".":
                    is_real = True
                j += 1
            num_str = source[i:j]
            tokens.append(Token("NUMBER", float(num_str) if is_real else int(num_str), i))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (source[j].isalnum() or source[j] == "_"):
                j += 1
            ident = source[i:j].upper()
            if ident in KEYWORDS:
                tokens.append(Token("KW", ident, i))
            else:
                tokens.append(Token("IDENT", ident, i))
            i = j
            continue
        raise SAILError(f"Unexpected character {ch!r} at offset {i}")
    tokens.append(Token("EOF", None, n))
    return tokens


@dataclass
class ProcedureDef:
    name: str
    params: List[str]
    body: Any


class SAILParser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def cur(self) -> Token:
        return self.tokens[self.pos]

    def peek(self, offset: int = 1) -> Token:
        idx = min(len(self.tokens) - 1, self.pos + offset)
        return self.tokens[idx]

    def eat(self, kind: Optional[str] = None, value: Any = None) -> Token:
        tok = self.cur()
        if kind and tok.kind != kind:
            raise SAILError(f"Expected {kind}, got {tok.kind} ({tok.value!r})")
        if value is not None and tok.value != value:
            raise SAILError(f"Expected {value!r}, got {tok.value!r}")
        self.pos += 1
        return tok

    def match(self, kind: str, value: Any = None) -> bool:
        tok = self.cur()
        if tok.kind != kind:
            return False
        if value is not None and tok.value != value:
            return False
        self.pos += 1
        return True

    def parse_program(self) -> Any:
        stmts: List[Any] = []
        while self.cur().kind != "EOF":
            if self.match("SYM", ";"):
                continue
            stmts.append(self.parse_stmt())
            self.match("SYM", ";")
        return ("BLOCK", stmts)

    def parse_stmt(self) -> Any:
        tok = self.cur()
        if tok.kind == "KW":
            if tok.value == "BEGIN":
                return self.parse_block()
            if tok.value in ("INTEGER", "REAL", "STRING", "BOOLEAN", "ITEM", "RECURSIVE", "PROCEDURE"):
                return self.parse_decl()
            if tok.value == "IF":
                return self.parse_if()
            if tok.value == "FOR":
                return self.parse_for()
            if tok.value == "WHILE":
                self.eat("KW", "WHILE")
                cond = self.parse_expr()
                self.eat("KW", "DO")
                body = self.parse_stmt()
                return ("WHILE", cond, body)
            if tok.value == "DO":
                self.eat("KW", "DO")
                body = self.parse_stmt()
                self.eat("KW", "UNTIL")
                cond = self.parse_expr()
                return ("DO_UNTIL", body, cond)
            if tok.value == "RETURN":
                self.eat("KW", "RETURN")
                if self.cur().kind == "SYM" and self.cur().value == "(":
                    self.eat("SYM", "(")
                    val = self.parse_expr()
                    self.eat("SYM", ")")
                    return ("RETURN", val)
                if self.cur().kind not in ("SYM", "EOF"):
                    return ("RETURN", self.parse_expr())
                return ("RETURN", None)
            if tok.value == "MAKE":
                return self.parse_leap_stmt("MAKE")
            if tok.value == "ERASE":
                return self.parse_leap_stmt("ERASE")
            if tok.value == "FOREACH":
                return self.parse_foreach()
            if tok.value == "CASE":
                return self.parse_case()

        if tok.kind == "IDENT":
            # Assignment, array assignment, or procedure call
            if self.peek().kind == "OP" and self.peek().value == ":=":
                name = self.eat("IDENT").value
                self.eat("OP", ":=")
                return ("ASSIGN", name, None, self.parse_expr())
            if self.peek().kind == "SYM" and self.peek().value == "[":
                name = self.eat("IDENT").value
                self.eat("SYM", "[")
                idx = self.parse_expr()
                self.eat("SYM", "]")
                self.eat("OP", ":=")
                return ("ASSIGN", name, idx, self.parse_expr())
            return ("EXPR_STMT", self.parse_expr())

        if tok.kind == "SYM" and tok.value == ";":
            return ("NOP",)
        raise SAILError(f"Unexpected token in statement: {tok.kind} {tok.value!r}")

    def parse_block(self) -> Any:
        self.eat("KW", "BEGIN")
        stmts: List[Any] = []
        while not (self.cur().kind == "KW" and self.cur().value == "END"):
            if self.cur().kind == "EOF":
                raise SAILError("Missing END for BEGIN block")
            if self.match("SYM", ";"):
                continue
            stmts.append(self.parse_stmt())
            self.match("SYM", ";")
        self.eat("KW", "END")
        return ("BLOCK", stmts)

    def parse_decl(self) -> Any:
        is_recursive = self.match("KW", "RECURSIVE")
        dtype = "UNTYPED"
        if self.cur().kind == "KW" and self.cur().value in ("INTEGER", "REAL", "STRING", "BOOLEAN", "ITEM"):
            dtype = self.eat("KW").value
        if self.match("KW", "PROCEDURE"):
            name = self.eat("IDENT").value
            params: List[str] = []
            if self.match("SYM", "("):
                while not self.match("SYM", ")"):
                    # Optional inline type keyword before param
                    if self.cur().kind == "KW" and self.cur().value in ("INTEGER", "REAL", "STRING", "BOOLEAN", "ITEM"):
                        self.eat("KW")
                    params.append(self.eat("IDENT").value)
                    self.match("SYM", ",")
            self.match("SYM", ";")
            # Optional SAIL param type declarations before body
            while self.cur().kind == "KW" and self.cur().value in ("INTEGER", "REAL", "STRING", "BOOLEAN", "ITEM"):
                if self.peek().kind == "KW" and self.peek().value == "PROCEDURE":
                    break
                while self.cur().kind != "SYM" or self.cur().value != ";":
                    self.pos += 1
                self.match("SYM", ";")
            body = self.parse_stmt()
            return ("PROC", name, params, body, is_recursive)

        if self.match("KW", "ARRAY"):
            arrs = []
            while True:
                aname = self.eat("IDENT").value
                self.eat("SYM", "[")
                lo = self.parse_expr()
                self.eat("SYM", ":")
                hi = self.parse_expr()
                self.eat("SYM", "]")
                arrs.append((aname, lo, hi))
                if not self.match("SYM", ","):
                    break
            return ("DECL_ARRAY", dtype, arrs)

        names: List[str] = []
        while True:
            names.append(self.eat("IDENT").value)
            if not self.match("SYM", ","):
                break
        return ("DECL_VARS", dtype, names)

    def parse_if(self) -> Any:
        self.eat("KW", "IF")
        cond = self.parse_expr()
        self.eat("KW", "THEN")
        then_s = self.parse_stmt()
        else_s = None
        if self.cur().kind == "KW" and self.cur().value == "ELSE":
            self.eat("KW", "ELSE")
            else_s = self.parse_stmt()
        return ("IF", cond, then_s, else_s)

    def parse_for(self) -> Any:
        self.eat("KW", "FOR")
        var = self.eat("IDENT").value
        self.eat("OP", ":=")
        start = self.parse_expr()
        self.eat("KW", "STEP")
        step = self.parse_expr()
        self.eat("KW", "UNTIL")
        until = self.parse_expr()
        self.eat("KW", "DO")
        body = self.parse_stmt()
        return ("FOR", var, start, step, until, body)

    def parse_case(self) -> Any:
        self.eat("KW", "CASE")
        expr = self.parse_expr()
        self.eat("KW", "OF")
        self.eat("KW", "BEGIN")
        cases: List[Any] = []
        while not (self.cur().kind == "KW" and self.cur().value == "END"):
            if self.match("SYM", ";"):
                continue
            cases.append(self.parse_stmt())
            self.match("SYM", ";")
        self.eat("KW", "END")
        return ("CASE", expr, cases)

    def _eat_leap_op(self) -> None:
        tok = self.cur()
        if tok.kind == "OP" and tok.value in ("⊗", "^"):
            self.pos += 1
            return
        raise SAILError(f"Expected LEAP '⊗' or '^', got {tok.value!r}")

    def _eat_leap_eq(self) -> None:
        tok = self.cur()
        if tok.kind == "OP" and tok.value in ("===", "="):
            self.pos += 1
            return
        raise SAILError(f"Expected LEAP '≡' or '==', got {tok.value!r}")

    def parse_leap_stmt(self, kind: str) -> Any:
        self.eat("KW", kind)
        a = self.eat("IDENT").value
        self._eat_leap_op()
        o = self.eat("IDENT").value
        self._eat_leap_eq()
        v = self.eat("IDENT").value
        return (kind, a, o, v)

    def parse_foreach(self) -> Any:
        self.eat("KW", "FOREACH")
        bind_vars = [self.eat("IDENT").value]
        while self.match("SYM", ","):
            bind_vars.append(self.eat("IDENT").value)
        self.eat("OP", "|")
        a = self.eat("IDENT").value
        self._eat_leap_op()
        o = self.eat("IDENT").value
        self._eat_leap_eq()
        v = self.eat("IDENT").value
        self.eat("KW", "DO")
        body = self.parse_stmt()
        return ("FOREACH", bind_vars, (a, o, v), body)

    def parse_expr(self) -> Any:
        return self.parse_or()

    def parse_or(self) -> Any:
        left = self.parse_and()
        while self.cur().kind == "KW" and self.cur().value == "OR":
            self.eat("KW", "OR")
            left = ("BINOP", "OR", left, self.parse_and())
        return left

    def parse_and(self) -> Any:
        left = self.parse_cmp()
        while self.cur().kind == "KW" and self.cur().value == "AND":
            self.eat("KW", "AND")
            left = ("BINOP", "AND", left, self.parse_cmp())
        return left

    def parse_cmp(self) -> Any:
        left = self.parse_concat()
        if self.cur().kind == "OP" and self.cur().value in ("=", "!=", "<", "<=", ">", ">="):
            op = self.eat("OP").value
            return ("BINOP", op, left, self.parse_concat())
        return left

    def parse_concat(self) -> Any:
        left = self.parse_add()
        while self.cur().kind == "OP" and self.cur().value == "&":
            self.eat("OP", "&")
            left = ("BINOP", "&", left, self.parse_add())
        return left

    def parse_add(self) -> Any:
        left = self.parse_mul()
        while self.cur().kind == "OP" and self.cur().value in ("+", "-"):
            op = self.eat("OP").value
            left = ("BINOP", op, left, self.parse_mul())
        return left

    def parse_mul(self) -> Any:
        left = self.parse_pow()
        while (self.cur().kind == "OP" and self.cur().value in ("*", "/")) or (
            self.cur().kind == "KW" and self.cur().value in ("DIV", "MOD")
        ):
            op = self.cur().value
            self.pos += 1
            left = ("BINOP", op, left, self.parse_pow())
        return left

    def parse_pow(self) -> Any:
        left = self.parse_unary()
        if self.cur().kind == "OP" and self.cur().value == "^":
            self.eat("OP", "^")
            return ("BINOP", "^", left, self.parse_pow())
        return left

    def parse_unary(self) -> Any:
        if self.cur().kind == "OP" and self.cur().value in ("+", "-"):
            op = self.eat("OP").value
            return ("UNARY", op, self.parse_unary())
        if self.cur().kind == "KW" and self.cur().value == "NOT":
            self.eat("KW", "NOT")
            return ("UNARY", "NOT", self.parse_unary())
        return self.parse_primary()

    def parse_primary(self) -> Any:
        tok = self.cur()
        if tok.kind == "NUMBER":
            self.pos += 1
            return ("LIT", tok.value)
        if tok.kind == "STRING":
            self.pos += 1
            return ("LIT", tok.value)
        if tok.kind == "KW" and tok.value in ("TRUE", "FALSE"):
            self.pos += 1
            return ("LIT", tok.value == "TRUE")
        if tok.kind == "SYM" and tok.value == "(":
            self.eat("SYM", "(")
            expr = self.parse_expr()
            self.eat("SYM", ")")
            return expr
        if tok.kind == "IDENT":
            name = self.eat("IDENT").value
            if self.match("SYM", "("):
                args: List[Any] = []
                while not self.match("SYM", ")"):
                    args.append(self.parse_expr())
                    self.match("SYM", ",")
                return ("CALL", name, args)
            if self.match("SYM", "["):
                idx = self.parse_expr()
                self.eat("SYM", "]")
                return ("INDEX", name, idx)
            return ("VAR", name)
        raise SAILError(f"Unexpected token in expression: {tok.kind} {tok.value!r}")


class SAILInterpreter:
    """Executes parsed SAIL + LEAP ASTs."""

    def __init__(self, term: Terminal) -> None:
        self.term = term
        self.scopes: List[Dict[str, Any]] = [
            {
                "CRLF": "\n",
                "PI": math.pi,
            }
        ]
        self.arrays: Dict[str, Tuple[int, List[Any]]] = {}
        self.procs: Dict[str, ProcedureDef] = {}
        self.items: set[str] = set()
        self.triples: List[Tuple[str, str, str]] = []

    def _get_var(self, name: str) -> Any:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        if name in self.items:
            return name
        raise SAILError(f"Undefined SAIL variable: {name}")

    def _set_var(self, name: str, val: Any) -> None:
        for scope in reversed(self.scopes):
            if name in scope:
                scope[name] = val
                return
        self.scopes[-1][name] = val

    def _format_val(self, val: Any) -> str:
        if isinstance(val, bool):
            return "TRUE" if val else "FALSE"
        if isinstance(val, float):
            return f"{val:.6g}"
        return str(val)

    def _call_builtin(self, name: str, args: List[Any]) -> Any:
        if name in ("PRINT", "OUTSTR"):
            out = "".join(self._format_val(a) for a in args)
            self.term.write(out)
            if not out.endswith("\n") and name == "PRINT":
                pass
            return None
        if name == "CVS":
            return str(int(args[0]))
        if name == "CVD":
            return int(args[0])
        if name == "CVF":
            return float(args[0])
        if name == "LENGTH":
            return len(str(args[0]))
        if name == "EQU":
            return str(args[0]) == str(args[1])
        if name == "SIN":
            return math.sin(float(args[0]))
        if name == "COS":
            return math.cos(float(args[0]))
        if name == "SQRT":
            return math.sqrt(float(args[0]))
        if name == "EXP":
            return math.exp(float(args[0]))
        if name == "LOG":
            return math.log(float(args[0]))
        if name == "ABS":
            return abs(args[0])
        if name == "DATUM":
            return args[0]

        if name in self.procs:
            proc = self.procs[name]
            local_scope = {p: (args[i] if i < len(args) else 0) for i, p in enumerate(proc.params)}
            self.scopes.append(local_scope)
            try:
                self.exec_node(proc.body)
            except _ReturnSignal as ret:
                self.scopes.pop()
                return ret.value
            self.scopes.pop()
            return 0
        raise SAILError(f"Unknown SAIL procedure: {name}")

    def eval_expr(self, node: Any) -> Any:
        kind = node[0]
        if kind == "LIT":
            return node[1]
        if kind == "VAR":
            return self._get_var(node[1])
        if kind == "INDEX":
            name, idx_node = node[1], node[2]
            idx = int(self.eval_expr(idx_node))
            lo, arr = self.arrays[name]
            pos = idx - lo
            if not (0 <= pos < len(arr)):
                raise SAILError(f"Array index out of bounds: {name}[{idx}]")
            return arr[pos]
        if kind == "CALL":
            args = [self.eval_expr(a) for a in node[2]]
            return self._call_builtin(node[1], args)
        if kind == "UNARY":
            op, sub = node[1], self.eval_expr(node[2])
            if op == "-":
                return -sub
            if op == "+":
                return +sub
            if op == "NOT":
                return not bool(sub)
        if kind == "BINOP":
            op = node[1]
            if op == "AND":
                return bool(self.eval_expr(node[2])) and bool(self.eval_expr(node[3]))
            if op == "OR":
                return bool(self.eval_expr(node[2])) or bool(self.eval_expr(node[3]))
            a = self.eval_expr(node[2])
            b = self.eval_expr(node[3])
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                return a / b
            if op == "DIV":
                return int(a) // int(b)
            if op == "MOD":
                return int(a) % int(b)
            if op == "^":
                return a ** b
            if op == "&":
                return self._format_val(a) + self._format_val(b)
            if op == "=":
                return a == b
            if op == "!=":
                return a != b
            if op == "<":
                return a < b
            if op == "<=":
                return a <= b
            if op == ">":
                return a > b
            if op == ">=":
                return a >= b
        raise SAILError(f"Unsupported expression AST: {node!r}")

    def exec_node(self, node: Any) -> None:
        kind = node[0]
        if kind == "NOP":
            return
        if kind == "BLOCK":
            self.scopes.append({})
            try:
                for stmt in node[1]:
                    self.exec_node(stmt)
            finally:
                self.scopes.pop()
            return
        if kind == "DECL_VARS":
            dtype, names = node[1], node[2]
            default: Any = "" if dtype == "STRING" else (False if dtype == "BOOLEAN" else 0)
            for n in names:
                if dtype == "ITEM":
                    self.items.add(n)
                    self.scopes[-1][n] = n
                else:
                    self.scopes[-1][n] = default
            return
        if kind == "DECL_ARRAY":
            dtype, arrs = node[1], node[2]
            default: Any = "" if dtype == "STRING" else 0
            for aname, lo_n, hi_n in arrs:
                lo = int(self.eval_expr(lo_n))
                hi = int(self.eval_expr(hi_n))
                self.arrays[aname] = (lo, [default] * max(0, hi - lo + 1))
            return
        if kind == "PROC":
            _, name, params, body, _ = node
            self.procs[name] = ProcedureDef(name, params, body)
            return
        if kind == "ASSIGN":
            _, name, idx_n, val_n = node
            val = self.eval_expr(val_n)
            if idx_n is None:
                self._set_var(name, val)
            else:
                idx = int(self.eval_expr(idx_n))
                lo, arr = self.arrays[name]
                pos = idx - lo
                if not (0 <= pos < len(arr)):
                    raise SAILError(f"Array index out of bounds: {name}[{idx}]")
                arr[pos] = val
            return
        if kind == "EXPR_STMT":
            self.eval_expr(node[1])
            return
        if kind == "IF":
            _, cond, then_s, else_s = node
            if self.eval_expr(cond):
                self.exec_node(then_s)
            elif else_s is not None:
                self.exec_node(else_s)
            return
        if kind == "FOR":
            _, var, start_n, step_n, until_n, body = node
            cur = self.eval_expr(start_n)
            self._set_var(var, cur)
            while True:
                step = self.eval_expr(step_n)
                limit = self.eval_expr(until_n)
                if (step >= 0 and cur > limit) or (step < 0 and cur < limit):
                    break
                self.exec_node(body)
                cur = self._get_var(var) + step
                self._set_var(var, cur)
            return
        if kind == "WHILE":
            _, cond, body = node
            while self.eval_expr(cond):
                self.exec_node(body)
            return
        if kind == "DO_UNTIL":
            _, body, cond = node
            while True:
                self.exec_node(body)
                if self.eval_expr(cond):
                    break
            return
        if kind == "CASE":
            _, expr, cases = node
            idx = int(self.eval_expr(expr))
            if 0 <= idx < len(cases):
                self.exec_node(cases[idx])
            return
        if kind == "RETURN":
            val = self.eval_expr(node[1]) if node[1] is not None else 0
            raise _ReturnSignal(val)
        if kind == "MAKE":
            triple = (node[1], node[2], node[3])
            if triple not in self.triples:
                self.triples.append(triple)
            return
        if kind == "ERASE":
            triple = (node[1], node[2], node[3])
            self.triples = [t for t in self.triples if t != triple]
            return
        if kind == "FOREACH":
            _, bind_vars, pattern, body = node
            bset = set(bind_vars)
            pa, po, pv = pattern
            for ta, to, tv in list(self.triples):
                env_bind: Dict[str, str] = {}
                ok = True
                for p_tok, t_val in ((pa, ta), (po, to), (pv, tv)):
                    if p_tok in bset:
                        if p_tok in env_bind and env_bind[p_tok] != t_val:
                            ok = False
                            break
                        env_bind[p_tok] = t_val
                    elif p_tok != t_val:
                        ok = False
                        break
                if ok:
                    self.scopes.append(dict(env_bind))
                    try:
                        self.exec_node(body)
                    finally:
                        self.scopes.pop()
            return
        raise SAILError(f"Unsupported statement AST: {node!r}")


def execute_sail_source(source: str, term: Terminal) -> None:
    try:
        tokens = tokenize_sail(source)
        ast = SAILParser(tokens).parse_program()
        interp = SAILInterpreter(term)
        interp.exec_node(ast)
    except SAILError as exc:
        term.writeline(f"?SAIL ERROR: {exc}")


def run_sail_file(
    fs: WAITSFileSystem,
    term: Terminal,
    ppn: PPN,
    file_spec: str,
) -> None:
    wf = fs.resolve_file(
        file_spec,
        ppn,
        search_exts=("SAI", ""),
        fallback_ppns=(PPN("1", "JMC"), PPN("1", "3"), PPN("MUS", "JC")),
    )
    if wf is None:
        term.writeline(f"?FILE NOT FOUND: {file_spec}")
        return
    execute_sail_source(wf.content, term)


def run_sail_repl(fs: WAITSFileSystem, term: Terminal, ppn: PPN) -> None:
    from waits.complete import make_sail_completer

    sail_completer = make_sail_completer(fs, ppn)
    term.writeline(
        "SAIL LANGUAGE & LEAP EXECUTOR (AIM-84)\n"
        "Enter a filename (e.g. LEAP.SAI[1,JMC]) or SAIL BEGIN...END; block, or EXIT."
    )
    buf: List[str] = []
    while True:
        prompt = "SAIL> " if not buf else "      "
        try:
            line = term.readline(prompt, completer=sail_completer)
        except EOFError:
            break
        except WAITSInterrupt:
            buf.clear()
            term.writeline("^C")
            continue
        stripped = line.strip()
        if not stripped and not buf:
            continue
        if stripped.upper() in ("EXIT", "QUIT", "BYE"):
            break
        if not buf and (" " not in stripped) and not stripped.upper().startswith(("BEGIN", "COMMENT")):
            run_sail_file(fs, term, ppn, stripped)
            continue
        buf.append(line)
        joined = "\n".join(buf)
        if "END;" in joined.upper() or joined.upper().count("BEGIN") <= joined.upper().count("END"):
            buf.clear()
            execute_sail_source(joined, term)
