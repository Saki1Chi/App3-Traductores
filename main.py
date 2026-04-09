# =============================================================================
# main.py - Driver principal
#   1. Análisis léxico
#   2. Análisis sintáctico  → ASA
#   3. Reglas semánticas y tablas de tipo (mostradas en pantalla)
#   4. Análisis semántico   → ASA anotado
#   5. Árbol generado (antes y después de la semántica)
#   6. Generación de código intermedio (TAC)
# =============================================================================
import sys, os, io
# Forzar salida UTF-8 en Windows (evita UnicodeEncodeError en cp1252)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from lexer    import Lexer, LexerError
from parser   import Parser, ParseError
from semantic import SemanticAnalyzer, print_type_tables, print_semantic_rules
from codegen  import CodeGen

SEP  = "=" * 60
SEP2 = "-" * 60


def banner(title):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)


def run(source):
    # ─── 1. Léxico ────────────────────────────────────────────────────────────
    banner("1. ANÁLISIS LÉXICO")
    try:
        lexer  = Lexer(source)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(f"  ERROR LÉXICO: {e}"); return

    for tok in tokens[:-1]:   # omitir EOF en la lista
        print(f"  {tok}")

    # ─── 2. Sintáctico → ASA ─────────────────────────────────────────────────
    banner("2. ANÁLISIS SINTÁCTICO → ÁRBOL SINTÁCTICO (sin anotar)")
    try:
        parser = Parser(tokens)
        tree   = parser.parse_program()
    except ParseError as e:
        print(f"  ERROR SINTÁCTICO: {e}"); return

    print(tree.tree_str())

    # ─── 3. Reglas semánticas y tablas de tipo ────────────────────────────────
    banner("3. REGLAS SEMÁNTICAS")
    print_semantic_rules()

    banner("4. TABLAS DE TIPO")
    print_type_tables()

    # ─── 4. Semántico → ASA anotado ──────────────────────────────────────────
    banner("5. ANÁLISIS SEMÁNTICO")
    sa     = SemanticAnalyzer()
    errors = sa.analyze(tree)

    if errors:
        errs = [e for e in errors if e.kind == 'ERROR']
        wrns = [e for e in errors if e.kind == 'WARN']
        if errs:
            print(f"  Errores semánticos ({len(errs)}):")
            for e in errs: print(str(e))
        if wrns:
            print(f"\n  Advertencias ({len(wrns)}):")
            for w in wrns: print(str(w))
        if errs:
            print(f"\n  No se puede continuar con errores semánticos.")
            print("\n" + sa.sym.display())
            return
    else:
        print("  Sin errores ni advertencias semánticas.")

    # tabla de símbolos
    print("\n" + sa.sym.display())

    # ─── 5. Árbol anotado ─────────────────────────────────────────────────────
    banner("6. ÁRBOL SINTÁCTICO ANOTADO (con tipos semánticos)")
    print(tree.tree_str())

    # ─── 6. Código intermedio ────────────────────────────────────────────────
    banner("7. CÓDIGO INTERMEDIO (Three Address Code - TAC)")
    cg = CodeGen()
    cg.gen(tree)
    print(cg.get_code())
    print()


# ── entrada ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        # Por defecto usa test.txt en el mismo directorio
        path = os.path.join(os.path.dirname(__file__), "test.txt")

    if not os.path.exists(path):
        print(f"Archivo no encontrado: {path}")
        sys.exit(1)

    with open(path, encoding='utf-8') as f:
        src = f.read()

    print(f"Archivo fuente: {path}")
    print("-"*60)
    print(src)
    print("-"*60)
    run(src)
