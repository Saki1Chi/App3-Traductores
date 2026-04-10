# =============================================================================
# main.py - Compilador interactivo para subconjunto de C
#   Fases: léxico → sintáctico → semántico → código intermedio
#   Menú: 12 opciones de visualización + ejecución
# =============================================================================
import sys, os, io

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from lexer        import Lexer, LexerError, TT
from parser       import Parser, ParseError
from semantic     import SemanticAnalyzer
from codegen      import CodeGen
from interpreter  import Interpreter

# ── conjuntos de tipos de tokens por categoría ────────────────────────────────
_ARITH     = {TT.PLUS, TT.MINUS, TT.MUL, TT.DIV, TT.MOD}
_LOGICAL   = {TT.AND, TT.OR, TT.NOT}
_RELOP     = {TT.EQ, TT.NEQ, TT.LT, TT.GT, TT.LE, TT.GE}
_DELIMS    = {TT.LPAREN, TT.RPAREN, TT.LBRACE, TT.RBRACE,
              TT.LBRACKET, TT.RBRACKET, TT.SEMI, TT.COMMA}
_KEYWORDS  = {TT.PROGRAM, TT.INT, TT.FLOAT, TT.CHAR,
              TT.IF, TT.ELSE, TT.WHILE, TT.DO, TT.FOR,
              TT.SWITCH, TT.CASE, TT.DEFAULT, TT.RETURN,
              TT.PRINT, TT.INPUT}

SEP  = "=" * 64
SEP2 = "-" * 64


# ── helpers de visualización ──────────────────────────────────────────────────
def _hdr(title):
    print(f"\n{SEP}")
    print(f"  {title}")
    print(SEP)

def _show_list(title, items):
    _hdr(title)
    if not items:
        print("  (ninguno encontrado)")
    else:
        for i, item in enumerate(items, 1):
            print(f"  {i:>4}.  {item}")
    print()

def _unique_vals(tokens, types):
    """Valores únicos de los tokens con los tipos indicados."""
    seen = {}
    for t in tokens:
        if t.type in types and t.lexeme not in seen:
            seen[t.lexeme] = t
    return list(seen.keys())

def _all_tokens(tokens, types=None):
    """Todos los tokens (excepto EOF), filtrados por tipo si se indica."""
    return [t for t in tokens
            if t.type != TT.EOF and (types is None or t.type in types)]


# ── menú ──────────────────────────────────────────────────────────────────────
def _print_menu(ok_lex, ok_syn, ok_cg):
    lx = "" if ok_lex else "  ✗ sin análisis léxico"
    sy = "" if ok_syn else "  ✗ sin árbol sintáctico"
    cg = "" if ok_cg  else "  ✗ con errores semánticos"

    print(f"\n{SEP}")
    print(f"  MENÚ PRINCIPAL")
    print(SEP)
    print(f"   1.  Lista de Identificadores{lx}")
    print(f"   2.  Lista de Constantes Enteras{lx}")
    print(f"   3.  Lista de Constantes Reales{lx}")
    print(f"   4.  Lista de Cadenas (strings){lx}")
    print(f"   5.  Lista de Operadores Aritméticos{lx}")
    print(f"   6.  Lista de Operadores Lógicos{lx}")
    print(f"   7.  Lista de Palabras Reservadas{lx}")
    print(f"   8.  Lista de Delimitadores{lx}")
    print(f"   9.  Lista de Todos los Componentes Léxicos{lx}")
    print(f"  10.  Mostrar Código Intermedio (Cuádruplos){cg}")
    print(f"  11.  Ejecutar el Programa{sy}")
    print(f"  12.  Salir")
    print(SEP)


# ── pipeline de análisis ──────────────────────────────────────────────────────
def _analyze(source):
    """Ejecuta las 4 fases. Devuelve (tokens, tree, sem_errors, cg)."""
    tokens = tree = cg = None
    sem_errors = []

    # Fase 1 – léxico
    print(f"  Fase 1 · Análisis léxico ............ ", end='', flush=True)
    try:
        tokens = Lexer(source).tokenize()
        print(f"OK  ({len(tokens)-1} tokens)")
    except LexerError as e:
        print(f"ERROR\n  {e}")
        return tokens, tree, sem_errors, cg

    # Fase 2 – sintáctico
    print(f"  Fase 2 · Análisis sintáctico ........ ", end='', flush=True)
    try:
        tree = Parser(tokens).parse_program()
        print("OK")
    except ParseError as e:
        print(f"ERROR\n  {e}")
        return tokens, tree, sem_errors, cg

    # Fase 3 – semántico
    print(f"  Fase 3 · Análisis semántico ......... ", end='', flush=True)
    sa = SemanticAnalyzer()
    sem_errors = sa.analyze(tree)
    errs = [e for e in sem_errors if e.kind == 'ERROR']
    wrns = [e for e in sem_errors if e.kind == 'WARN']
    if errs:
        print(f"ERROR  ({len(errs)} error(es), {len(wrns)} advertencia(s))")
        for e in errs: print(str(e))
        for w in wrns: print(str(w))
    elif wrns:
        print(f"OK  ({len(wrns)} advertencia(s))")
        for w in wrns: print(str(w))
    else:
        print("OK")

    # Fase 4 – generación de código
    if not errs:
        print(f"  Fase 4 · Generación de código ....... ", end='', flush=True)
        cg = CodeGen()
        cg.gen(tree)
        print(f"OK  ({len(cg.quads)} cuádruplos)")

    return tokens, tree, sem_errors, cg


# ── bucle de menú ─────────────────────────────────────────────────────────────
def _menu_loop(tokens, tree, sem_errors, cg):
    ok_lex = tokens is not None
    ok_syn = tree   is not None
    ok_cg  = cg     is not None
    has_errs = any(e.kind == 'ERROR' for e in sem_errors)

    while True:
        _print_menu(ok_lex, ok_syn, ok_cg)

        try:
            opt = input("  Seleccione una opción [1-12]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Saliendo...\n"); break

        # ── opciones léxicas ──────────────────────────────────────────────────
        if opt == '1':
            if not ok_lex: print("  No disponible: falló el análisis léxico."); continue
            ids = _unique_vals(tokens, {TT.ID})
            _show_list("IDENTIFICADORES", ids)

        elif opt == '2':
            if not ok_lex: print("  No disponible."); continue
            vals = _unique_vals(tokens, {TT.INT_LIT})
            _show_list("CONSTANTES ENTERAS", vals)

        elif opt == '3':
            if not ok_lex: print("  No disponible."); continue
            vals = _unique_vals(tokens, {TT.FLOAT_LIT})
            _show_list("CONSTANTES REALES", vals)

        elif opt == '4':
            if not ok_lex: print("  No disponible."); continue
            vals = _unique_vals(tokens, {TT.STR_LIT})
            _show_list("CADENAS (strings)", vals)

        elif opt == '5':
            if not ok_lex: print("  No disponible."); continue
            ops = _unique_vals(tokens, _ARITH)
            _show_list("OPERADORES ARITMÉTICOS", ops)

        elif opt == '6':
            if not ok_lex: print("  No disponible."); continue
            ops = _unique_vals(tokens, _LOGICAL | _RELOP)
            _show_list("OPERADORES LÓGICOS Y RELACIONALES", ops)

        elif opt == '7':
            if not ok_lex: print("  No disponible."); continue
            kws = _unique_vals(tokens, _KEYWORDS)
            _show_list("PALABRAS RESERVADAS", kws)

        elif opt == '8':
            if not ok_lex: print("  No disponible."); continue
            dels = _unique_vals(tokens, _DELIMS)
            _show_list("DELIMITADORES", dels)

        elif opt == '9':
            if not ok_lex: print("  No disponible."); continue
            all_toks = _all_tokens(tokens)
            _hdr("TODOS LOS COMPONENTES LÉXICOS")
            print(f"  {'No.':>4}  {'Categoría':<18}  {'Lexema':<24}  Línea")
            print(f"  {'-'*4}  {'-'*18}  {'-'*24}  -----")
            for i, t in enumerate(all_toks, 1):
                print(f"  {i:>4}  {t.type.name:<18}  {t.lexeme:<24}  L{t.line}")
            print(f"\n  Total: {len(all_toks)} componentes léxicos\n")

        # ── código intermedio ─────────────────────────────────────────────────
        elif opt == '10':
            if not ok_cg:
                print("  No disponible: hay errores semánticos que impiden la generación.")
                continue
            _hdr("CÓDIGO INTERMEDIO — CUÁDRUPLOS")
            print(cg.get_quadruples())
            print(f"\n  TAC (Three Address Code):")
            print(f"  {SEP2}")
            print(cg.get_code())
            print()

        # ── ejecución ─────────────────────────────────────────────────────────
        elif opt == '11':
            if not ok_syn:
                print("  No disponible: el programa no pudo ser analizado sintácticamente.")
                continue
            if has_errs:
                print(f"\n  Advertencia: el análisis semántico reportó {sum(1 for e in sem_errors if e.kind=='ERROR')} error(es).")
                try:
                    yn = input("  ¿Desea ejecutar de todas formas? (s/n): ").strip().lower()
                except (EOFError, KeyboardInterrupt):
                    continue
                if yn != 's':
                    continue
            _hdr("EJECUCIÓN DEL PROGRAMA")
            Interpreter().run(tree)
            print()

        # ── salir ─────────────────────────────────────────────────────────────
        elif opt == '12':
            print("  Saliendo...\n"); break

        else:
            print(f"  Opción no válida: '{opt}'. Ingrese un número del 1 al 12.")


# ── entrada principal ─────────────────────────────────────────────────────────
def main():
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = os.path.join(os.path.dirname(__file__), "test.txt")

    if not os.path.exists(path):
        print(f"  Archivo no encontrado: {path}")
        sys.exit(1)

    with open(path, encoding='utf-8') as f:
        source = f.read()

    print(f"\n{SEP}")
    print(f"  COMPILADOR — SUBCONJUNTO DE C")
    print(f"  Archivo: {os.path.abspath(path)}")
    print(SEP)
    print(source)
    print(SEP)
    print()

    tokens, tree, sem_errors, cg = _analyze(source)
    _menu_loop(tokens, tree, sem_errors, cg)


if __name__ == "__main__":
    main()
