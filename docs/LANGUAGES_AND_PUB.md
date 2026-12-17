# Stanford LISP 1.6, SAIL Language (LEAP) & `PUB` Guide

Beyond the monitor and CCRMA music tools, SAIL was famous for **Stanford LISP 1.6**, the **SAIL** programming language (with **LEAP** associative triples), and Larry Tesler's **PUB** document compiler.

---

## 1. Stanford LISP 1.6 (`waits/lisp16.py`)

Invoke `LISP` for the interactive `*` REPL, or `LISP <file.lsp>` to execute a file directly.

### Language Features

- **Reader syntax:** S-expressions, `'expr` shorthand for `(QUOTE expr)`, dotted pairs `(A . B)`, `;` line comments, integers, floats, strings, and uppercase-interned symbols.
- **Special forms:** `QUOTE`, `COND`, `IF`, `AND`, `OR`, `NOT`, `LAMBDA`, `NLAMBDA`, `LABEL`, `DE`, `DEFUN`, `DF` (FEXPR), `SETQ`, `SET`, `LET`, `PROGN`, `PROG` (with `GO` and `RETURN`), `DSKIN`, and `EXIT`/`QUIT`.
- **List & symbol primitives:** `CAR`, `CDR`, `CAAR`..`CDDDR`, `CONS`, `LIST`, `APPEND`, `REVERSE`, `LENGTH`, `MEMBER`, `ASSOC`, `NTH`, `ATOM`, `NULL`, `NUMBERP`, `LISTP`, `SYMBOLP`, `EQ`, `EQUAL`, `PUTPROP`, `GET`.
- **Higher-order & I/O:** `MAPCAR`, `APPLY`, `FUNCALL`, `EVAL`, `PRINT`, `PRIN1`, `TERPRI`, `READ`.
- **Arithmetic & predicates:** `+` / `PLUS`, `-` / `DIFFERENCE`, `*` / `TIMES`, `/` / `QUOTIENT`, `REMAINDER`, `ADD1`, `SUB1`, `ABS`, `EXPT`, `SQRT`, `ZEROP`, `MINUSP`, `>` / `GREATERP`, `<` / `LESSP`, `=`.

### Loading Files with `DSKIN` & Pre-seeded Demos

From the `*` prompt, load files from your PPN, `[1,JMC]`, or `[1,3]`:

```lisp
* (DSKIN DIFF.LSP[1,JMC])
(DERIV-OF-X*X+3X = (PLUS (PLUS (TIMES X 1) (TIMES 1 X)) (PLUS (TIMES 3 1) (TIMES 0 X))))
(DERIV-OF-X^4 = (TIMES 4 (EXPT X 3)))
* (DSKIN MC91.LSP[1,JMC])
(MC91-87 = 91)
(MC91-99 = 91)
(MC91-105 = 95)
* (EXIT)
```

Included LISP 1.6 programs:
- `DIFF.LSP[1,JMC]` — Symbolic differentiation
- `MC91.LSP[1,JMC]` — McCarthy 91 function
- `EVAL.LSP[1,JMC]` — Meta-circular evaluator (`MY-EVAL` / `MY-ASSOC`)
- `HANOI.LSP[1,3]` — Towers of Hanoi

---

## 2. SAIL Language & LEAP Associative Triples (`waits/sail_lang.py`)

Invoke `SAIL <file.sai>` (or `EXECUTE <file.sai>`) to run a program, or `SAIL` for the interactive `SAIL>` executor.

### Supported Constructs

- **Structure & comments:** `COMMENT ...;`, nested `BEGIN ... END` blocks.
- **Types & arrays:** `INTEGER`, `REAL`, `STRING`, `BOOLEAN`, `ITEM`, and `ARRAY` (`INTEGER ARRAY PRIME[1:60];`).
- **Procedures:** `PROCEDURE` and `RECURSIVE PROCEDURE` with `RETURN`.
- **Control flow:**
  - `IF <cond> THEN <stmt> [ELSE <stmt>]`
  - `FOR <var> ← <start> STEP <step> UNTIL <limit> DO <stmt>`
  - `WHILE <cond> DO <stmt>` and `DO <stmt> UNTIL <cond>`
  - `CASE <expr> OF BEGIN ... END`
- **SAIL Unicode & ASCII operators:**
  - Assignment: `←` or `:=`
  - Relational: `=`, `≠` / `!=`, `<`, `≤` / `<=`, `>`, `≥` / `>=`
  - Logical: `∧` / `AND`, `∨` / `OR`, `¬` / `NOT`
  - Arithmetic & strings: `+`, `-`, `*`, `/`, `DIV`, `MOD`, `^`, `&` (string concatenation)
- **Built-ins:** `PRINT`, `OUTSTR`, `CVS`, `CVD`, `CVF`, `LENGTH`, `EQU`, `SIN`, `COS`, `SQRT`, `EXP`, `LOG`, `ABS`, `DATUM`, `CRLF`, `PI`.

### LEAP Associative Triple Store

SAIL integrated Feldman & Rovner's **LEAP** associative memory directly into the language:

```sail
ITEM JOHN, LISP_LANG, INVENTED, X;
MAKE JOHN ⊗ INVENTED ≡ LISP_LANG;       COMMENT ASCII: MAKE JOHN ^ INVENTED == LISP_LANG;
FOREACH X | JOHN ⊗ INVENTED ≡ X DO
  PRINT("MCCARTHY INVENTED: ", X, CRLF);
ERASE JOHN ⊗ INVENTED ≡ LISP_LANG;
```

Run the included demos:
- `SAIL LEAP.SAI[1,JMC]` — Queries McCarthy, Chowning, SAIL, and CCRMA triples
- `SAIL SIEVE.SAI[1,3]` — Sieve of Eratosthenes (`TOTAL PRIMES: 17`)
- `SAIL FMPLOT.SAI[MUS,JC]` — Prints Chowning FM instantaneous-phase samples

---

## 3. `PUB` — Larry Tesler's Document Compiler (`waits/pub.py`)

Run `PUB <source.pub> [<output.doc>]` to compile `.PUB` markup into paginated text (and optionally write a `.DOC` file to your PPN).

### Supported Dot Commands & Macros

| Directive | Purpose |
|---|---|
| `.DEVICE <dev>` | Target output device (e.g. `LPT`) |
| `.PAGE FRAME <h> HIGH <w> WIDE` | Configure page width and height |
| `.TITLE <text>` | Running page header (left-aligned title + `PAGE n` right-aligned) |
| `.CENTER` | Center the following line |
| `.FLUSH RIGHT` | Right-align the following line |
| `.FILL` / `.NOFILL` | Toggle automatic paragraph wrapping |
| `.INDENT <n>` | First-line paragraph indentation |
| `.SKIP [n]` | Insert blank lines |
| `.SECTION <heading>` | Emit a numbered section header and register it for `.TOC` |
| `.TOC` | Insert generated Table of Contents with dotted leaders |
| `.NEXT PAGE` | Force a page break |
| `.FOOTNOTE <text>` | Append a footnote at the end of the document |
| `{PAGE}` / `{DATE}` | Macro expansion for page number and ISO date |

Try:
```text
.PUB STANM1.PUB[DOC,MUS]
.PUB AIM205.PUB[AIM,DOC]
.PUB MEMO.PUB[1,STU] MEMO.DOC
```
