# infraforge/utils/output.py

import sys

USE_COLOR = sys.stdout.isatty()

def _c(code: str) -> str:
    return code if USE_COLOR else ""

RESET = _c("\033[0m")
BOLD  = _c("\033[1m")
DIM   = _c("\033[2m")

GREEN  = _c("\033[32m")
YELLOW = _c("\033[33m")
RED    = _c("\033[31m")
CYAN   = _c("\033[36m")


# --------------------------------------------------
# Básico
# --------------------------------------------------
def header(title: str):
    title = title.upper()
    print(f"\n{BOLD}INFRAFORGE — {title}{RESET}")
    print(f"{DIM}{'-' * (len(title) + 13)}{RESET}")

def ok(msg: str):
    print(f"{GREEN}✔ {msg}{RESET}")

def warn(msg: str):
    print(f"{YELLOW}⚠ {msg}{RESET}")

def err(msg: str, exit_code: int = 1):
    print(f"{RED}✖ {msg}{RESET}", file=sys.stderr)
    sys.exit(exit_code)

def info(msg: str):
    print(f"{CYAN}• {msg}{RESET}")

def kv(key: str, value):
    print(f"{DIM}{key}:{RESET} {value}")

def section(title: str):
    print(f"\n{BOLD}{title}{RESET}")


# --------------------------------------------------
# Tabela (para comandos LIST)
# --------------------------------------------------
def table(headers: list[str], rows: list[list[str]]):
    """
    Renderiza uma tabela alinhada para saída em CLI.
    Uso exclusivo para comandos de listagem.
    """
    if not rows:
        return

    # calcular largura das colunas
    col_sizes = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            col_sizes[i] = max(col_sizes[i], len(str(cell)))

    # formato
    fmt = "  ".join(f"{{:<{w}}}" for w in col_sizes)

    # header
    print(fmt.format(*headers))
    print("-" * (sum(col_sizes) + (2 * (len(col_sizes) - 1))))

    # rows
    for row in rows:
        print(fmt.format(*row))


# --------------------------------------------------
# Utilitário simples
# --------------------------------------------------
def blank():
    print()
