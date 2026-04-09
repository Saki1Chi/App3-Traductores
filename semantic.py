# =============================================================================
# semantic.py - Analizador Semántico
#   • Reglas semánticas para cada nodo del ASA
#   • Tablas de tipo para cada operación
#   • Verificación semántica de expresiones, condiciones, repeticiones, proc.
#   • Anotación del árbol con tipos inferidos
# =============================================================================
from ast_nodes import *
from symbol_table import SymbolTable

# ─────────────────────────────────────────────────────────────────────────────
# TABLAS DE TIPO
# ─────────────────────────────────────────────────────────────────────────────

# Operadores aritméticos: (+, -, *, /, %)
#   int   op int   -> int
#   int   op float -> float
#   float op int   -> float
#   float op float -> float
#   char  op int   -> int
#   char  op float -> float
#   char  op char  -> int
ARITH_TABLE = {
    ('int',   'int'):   'int',
    ('int',   'float'): 'float',
    ('int',   'char'):  'int',
    ('float', 'int'):   'float',
    ('float', 'float'): 'float',
    ('float', 'char'):  'float',
    ('char',  'int'):   'int',
    ('char',  'float'): 'float',
    ('char',  'char'):  'int',
    ('bool',  'int'):   'int',
    ('int',   'bool'):  'int',
    ('bool',  'bool'):  'int',
}

# Operadores de comparación: (==, !=, <, >, <=, >=)
#   resultado siempre es bool, siempre que los tipos sean compatibles
COMPARE_VALID = {
    ('int',   'int'), ('int',   'float'), ('int',   'char'),  ('int',  'bool'),
    ('float', 'int'), ('float', 'float'), ('float', 'char'),
    ('char',  'int'), ('char',  'char'),
    ('bool',  'bool'),('bool',  'int'),
}

# Operadores lógicos: (&&, ||) -> siempre bool
LOGICAL_VALID = {'int', 'float', 'char', 'bool'}

# Compatibilidad de asignación  target <- source
#   'OK'     -> tipos iguales o ampliación implícita
#   'NARROW' -> posible pérdida de precisión (advertencia)
#   'ERROR'  -> incompatible
def assign_compat(target, source):
    t = target.replace('[]','')
    s = source.replace('[]','')
    if t == s:                              return 'OK'
    if t == 'float' and s in ('int','char','bool'): return 'OK'
    if t == 'int'   and s in ('char','bool'):       return 'OK'
    if t == 'int'   and s == 'float':      return 'NARROW'
    if t == 'char'  and s in ('int','bool'): return 'NARROW'
    if t == 'char'  and s == 'float':      return 'ERROR'
    return 'ERROR'


def print_type_tables():
    """Imprime las tablas de tipo en pantalla (parte del output requerido)"""
    sep = "─" * 56
    print(f"\n{'='*56}")
    print("  TABLAS DE TIPO")
    print(f"{'='*56}")

    print(f"\n  Operadores aritméticos (+, -, *, /, %)")
    print(f"  {sep}")
    h1 = "op1 \\ op2"
    header = f"  {h1:<10} | {'int':<8} | {'float':<8} | {'char':<8}"
    print(header)
    print(f"  {sep}")
    for t1 in ('int','float','char'):
        row = f"  {t1:<10} |"
        for t2 in ('int','float','char'):
            res = ARITH_TABLE.get((t1,t2), '  -  ')
            row += f" {res:<8} |"
        print(row)
    print(f"  {sep}")

    print(f"\n  Operadores de comparación (==, !=, <, >, <=, >=)")
    print(f"  Resultado: bool (si los tipos son compatibles)")
    print(f"  {sep}")
    header2 = f"  {h1:<10} | {'int':<8} | {'float':<8} | {'char':<8}"
    print(header2)
    print(f"  {sep}")
    for t1 in ('int','float','char'):
        row = f"  {t1:<10} |"
        for t2 in ('int','float','char'):
            ok = 'bool' if (t1,t2) in COMPARE_VALID else '  -  '
            row += f" {ok:<8} |"
        print(row)
    print(f"  {sep}")

    print(f"\n  Operadores lógicos (&&, ||)")
    print(f"  Operandos válidos: int, float, char, bool  -->  resultado: bool")

    print(f"\n  Operador NOT (!)")
    print(f"  Operando: cualquier tipo  -->  resultado: bool")

    print(f"\n  Operadores unarios (+, -)")
    print(f"  int  --> int   |  float --> float  |  char --> char")

    h2 = "source \\ target"
    print(f"\n  Compatibilidad de asignacion (target <- source)")
    print(f"  {sep}")
    header3 = f"  {h2:<14} | {'int':<8} | {'float':<8} | {'char':<8}"
    print(header3)
    print(f"  {sep}")
    labels = {'OK':'OK','NARROW':'WARN','ERROR':'ERROR'}
    for s in ('int','float','char','bool'):
        row = f"  {s:<14} |"
        for t in ('int','float','char'):
            r = labels[assign_compat(t,s)]
            row += f" {r:<8} |"
        print(row)
    print(f"  {sep}")
    print()


def print_semantic_rules():
    """Imprime las reglas semánticas aplicadas a cada nodo del ASA."""
    print(f"\n{'='*56}")
    print("  REGLAS SEMÁNTICAS")
    print(f"{'='*56}")
    rules = [
        ("DEC_VAR",     "Agrega cada ID a la tabla de símbolos con su tipo.\n"
                        "               Error si ya está declarado en el mismo alcance."),
        ("ASIGN",       "Verifica que variable esté declarada.\n"
                        "               Verifica compatibilidad de tipo: E.type -> var.type.\n"
                        "               Error si son incompatibles; Advertencia si hay posible\n"
                        "               pérdida de precisión (NARROW)."),
        ("BLOQUE_IF",   "Condición E debe ser de tipo int, char o bool.\n"
                        "               Analiza rama then y (si existe) rama else."),
        ("BLOQUE_WHILE","Condición E debe ser de tipo int, char o bool."),
        ("BLOQUE_DO",   "Analiza cuerpo primero; luego verifica condición E."),
        ("BLOQUE_FOR",  "init_id y upd_id deben estar declarados.\n"
                        "               Verifica tipos de init_E y upd_E contra sus IDs.\n"
                        "               Condición E debe ser int, char o bool."),
        ("BLOQUE_SWITCH","Expresión E debe ser int o char.\n"
                        "               Cada case E debe ser int o char."),
        ("BINOP (+,-,*,/,%)",
                        "Resultado = ARITH_TABLE[(E1.type, E2.type)].\n"
                        "               Error si la combinación es inválida."),
        ("BINOP (==,!=,<,>,<=,>=)",
                        "Resultado = bool si los tipos son comparables.\n"
                        "               Error si la combinación no está en COMPARE_VALID."),
        ("BINOP (&&,||)","Resultado = bool. Los operandos deben ser int/char/float/bool."),
        ("UNOP (!)",    "Resultado = bool. Operando cualquier tipo."),
        ("UNOP (+,-)",  "Resultado = tipo del operando (int/float/char)."),
        ("VAR",         "Busca ID en la tabla de símbolos.\n"
                        "               Error si no está declarada.\n"
                        "               Si tiene índice [E], verifica que sea arreglo."),
        ("CONST",       "El tipo se infiere del literal: INT_LIT->int, FLOAT_LIT->float,\n"
                        "               CHAR_LIT->char."),
        ("OUT (print)", "Cada expresión E puede ser cualquier tipo."),
        ("IN (input)",  "Cada variable debe estar declarada."),
        ("RETURN",      "Expresión E es de cualquier tipo (gramática sin tipos de retorno)."),
    ]
    for node, rule in rules:
        print(f"  {node}:")
        print(f"               {rule}")
    print()


# ─────────────────────────────────────────────────────────────────────────────
# ANALIZADOR SEMÁNTICO
# ─────────────────────────────────────────────────────────────────────────────
class SemanticError:
    def __init__(self, msg, line, kind='ERROR'):
        self.msg = msg; self.line = line; self.kind = kind
    def __str__(self):
        return f"  [{self.kind}] L{self.line}: {self.msg}"


class SemanticAnalyzer:
    def __init__(self):
        self.sym = SymbolTable()
        self.errors = []

    # ── helpers ───────────────────────────────────────────────────────────────
    def _err(self, msg, line):
        self.errors.append(SemanticError(msg, line, 'ERROR'))

    def _warn(self, msg, line):
        self.errors.append(SemanticError(msg, line, 'WARN'))

    def _arith(self, t1, t2, line):
        res = ARITH_TABLE.get((t1, t2))
        if res is None:
            self._err(f"Tipos incompatibles para operación aritmética: {t1} y {t2}", line)
            return 'error'
        return res

    def _compare(self, t1, t2, op, line):
        if (t1, t2) not in COMPARE_VALID:
            self._err(f"Tipos incompatibles para '{op}': {t1} y {t2}", line)
            return 'error'
        return 'bool'

    def _is_condition(self, t):
        return t in ('int', 'char', 'bool', 'float')

    # ── dispatcher ────────────────────────────────────────────────────────────
    def visit(self, node):
        if node is None: return
        m = getattr(self, f"v_{node.__class__.__name__}", self.v_default)
        m(node)

    def v_default(self, node):
        for c in node.children(): self.visit(c)

    # ── nodos ─────────────────────────────────────────────────────────────────
    def v_ProgramNode(self, node):
        self.visit(node.block)

    def v_BlockNode(self, node):
        self.sym.push_scope()
        for s in node.stmts: self.visit(s)
        self.sym.pop_scope()

    def v_DeclVarNode(self, node):
        for item in node.decls:
            is_arr = item.size is not None
            sz     = item.size.value if is_arr else None
            ok = self.sym.declare(item.name, node.tipo, is_arr, sz)
            if not ok:
                self._err(f"Variable '{item.name}' ya declarada en este alcance", item.line)
            item.sem_type = node.tipo + ('[]' if is_arr else '')

    def v_AssignNode(self, node):
        self.visit(node.var)
        self.visit(node.expr)
        vt = node.var.sem_type
        et = node.expr.sem_type
        if vt and et:
            # desnudar el [] para el tipo base del arreglo al asignar
            base_vt = vt.replace('[]','')
            c = assign_compat(base_vt, et)
            if c == 'ERROR':
                self._err(f"Tipos incompatibles en asignación: {et} -> {vt}", node.line)
            elif c == 'NARROW':
                self._warn(f"Posible pérdida de precisión: {et} -> {vt}", node.line)
        node.sem_type = (vt or 'error').replace('[]','')

    def v_ReturnNode(self, node):
        self.visit(node.expr)
        node.sem_type = node.expr.sem_type if node.expr else 'void'

    def v_ExprStmtNode(self, node):
        self.visit(node.expr)
        node.sem_type = node.expr.sem_type

    def v_PrintNode(self, node):
        for e in node.exprs: self.visit(e)

    def v_InputNode(self, node):
        for v in node.variables: self.visit(v)

    def v_IfNode(self, node):
        self.visit(node.cond)
        ct = node.cond.sem_type
        if ct and not self._is_condition(ct):
            self._err(f"Condición de if debe ser int/char/bool, no '{ct}'", node.line)
        self.visit(node.then_s)
        if node.else_s: self.visit(node.else_s)

    def v_WhileNode(self, node):
        self.visit(node.cond)
        ct = node.cond.sem_type
        if ct and not self._is_condition(ct):
            self._err(f"Condición de while debe ser int/char/bool, no '{ct}'", node.line)
        self.visit(node.body)

    def v_DoWhileNode(self, node):
        self.visit(node.body)
        self.visit(node.cond)
        ct = node.cond.sem_type
        if ct and not self._is_condition(ct):
            self._err(f"Condición de do-while debe ser int/char/bool, no '{ct}'", node.line)

    def v_ForNode(self, node):
        # init
        sym_init = self.sym.lookup(node.init_id)
        if not sym_init:
            self._err(f"Variable '{node.init_id}' no declarada (for init)", node.line)
        self.visit(node.init_e)
        if sym_init and node.init_e.sem_type:
            c = assign_compat(sym_init.tipo, node.init_e.sem_type)
            if c == 'ERROR':
                self._err(f"Tipo incompatible en init del for: {node.init_e.sem_type} -> {sym_init.tipo}", node.line)
        # cond
        self.visit(node.cond)
        ct = node.cond.sem_type
        if ct and not self._is_condition(ct):
            self._err(f"Condición del for debe ser int/char/bool, no '{ct}'", node.line)
        # update
        sym_upd = self.sym.lookup(node.upd_id)
        if not sym_upd:
            self._err(f"Variable '{node.upd_id}' no declarada (for update)", node.line)
        self.visit(node.upd_e)
        if sym_upd and node.upd_e.sem_type:
            c = assign_compat(sym_upd.tipo, node.upd_e.sem_type)
            if c == 'ERROR':
                self._err(f"Tipo incompatible en update del for: {node.upd_e.sem_type} -> {sym_upd.tipo}", node.line)
        self.visit(node.body)

    def v_SwitchNode(self, node):
        self.visit(node.expr)
        et = node.expr.sem_type
        if et and et not in ('int', 'char'):
            self._err(f"switch requiere int o char, no '{et}'", node.line)
        for case in node.cases:
            if case.expr:
                self.visit(case.expr)
                ct = case.expr.sem_type
                if ct and ct not in ('int','char'):
                    self._err(f"case requiere int o char, no '{ct}'", case.line)
            self.visit(case.body)

    # ── expresiones ───────────────────────────────────────────────────────────
    def v_ConstNode(self, node):
        node.sem_type = node.const_type   # ya asignado en el parser

    def v_VarNode(self, node):
        sym = self.sym.lookup(node.name)
        if not sym:
            self._err(f"Variable '{node.name}' no declarada", node.line)
            node.sem_type = 'error'; return
        if node.index is not None:
            if not sym.is_array:
                self._err(f"'{node.name}' no es un arreglo", node.line)
            self.visit(node.index)
            node.sem_type = sym.tipo          # tipo base del arreglo
        else:
            node.sem_type = sym.tipo + ('[]' if sym.is_array else '')

    def v_BinOpNode(self, node):
        self.visit(node.left)
        self.visit(node.right)
        t1 = (node.left.sem_type  or 'error').replace('[]','')
        t2 = (node.right.sem_type or 'error').replace('[]','')
        op = node.op
        if op in ('+', '-', '*', '/', '%'):
            node.sem_type = self._arith(t1, t2, node.line)
        elif op in ('==','!=','<','>','<=','>='):
            node.sem_type = self._compare(t1, t2, op, node.line)
        elif op in ('&&','||'):
            if t1 not in LOGICAL_VALID:
                self._err(f"Operando izquierdo de '{op}' no es válido: {t1}", node.line)
            if t2 not in LOGICAL_VALID:
                self._err(f"Operando derecho de '{op}' no es válido: {t2}", node.line)
            node.sem_type = 'bool'
        else:
            self._err(f"Operador binario desconocido: '{op}'", node.line)
            node.sem_type = 'error'

    def v_UnaryOpNode(self, node):
        self.visit(node.operand)
        t = (node.operand.sem_type or 'error').replace('[]','')
        if node.op == '!':
            node.sem_type = 'bool'
        elif node.op in ('+', '-'):
            if t not in ('int','float','char'):
                self._err(f"Operador unario '{node.op}' no aplica a tipo '{t}'", node.line)
                node.sem_type = 'error'
            else:
                node.sem_type = t
        else:
            self._err(f"Operador unario desconocido: '{node.op}'", node.line)
            node.sem_type = 'error'

    # ── entrada pública ───────────────────────────────────────────────────────
    def analyze(self, tree):
        self.visit(tree)
        return self.errors
