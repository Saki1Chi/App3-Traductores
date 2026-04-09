# =============================================================================
# ast_nodes.py - Nodos del Árbol Sintáctico Abstracto (ASA)
# =============================================================================

class Node:
    """Nodo base del ASA"""
    def __init__(self, kind, line=0):
        self.kind = kind
        self.line = line
        self.sem_type = None  # anotado por el analizador semántico

    def children(self):
        return []

    def label(self):
        t = f" [{self.sem_type}]" if self.sem_type else ""
        return f"{self.kind}{t}"

    # ── árbol visual ──────────────────────────────────────────────────────────
    def _lines(self, prefix, is_last):
        connector = "`-- " if is_last else "|-- "
        ext       = "    " if is_last else "|   "
        result = [prefix + connector + self.label()]
        kids = [c for c in self.children() if c is not None]
        for i, child in enumerate(kids):
            result += child._lines(prefix + ext, i == len(kids) - 1)
        return result

    def tree_str(self):
        lines = [self.label()]
        kids = [c for c in self.children() if c is not None]
        for i, child in enumerate(kids):
            lines += child._lines("", i == len(kids) - 1)
        return "\n".join(lines)


# ── Programa ──────────────────────────────────────────────────────────────────
class ProgramNode(Node):
    def __init__(self, name, block, line=0):
        super().__init__('PROGRAMA', line)
        self.name = name; self.block = block
    def label(self): return f"PROGRAMA: {self.name}"
    def children(self): return [self.block]


# ── Bloque ────────────────────────────────────────────────────────────────────
class BlockNode(Node):
    def __init__(self, stmts, line=0):
        super().__init__('BLOQUE', line)
        self.stmts = stmts
    def children(self): return self.stmts


# ── Declaración de variables ──────────────────────────────────────────────────
class DeclVarNode(Node):
    def __init__(self, tipo, decls, line=0):
        super().__init__('DEC_VAR', line)
        self.tipo = tipo    # 'int' | 'float' | 'char'
        self.decls = decls  # List[VarDeclItem]
    def label(self): return f"DEC_VAR [tipo={self.tipo}]"
    def children(self): return self.decls

class VarDeclItem(Node):
    """Un ítem dentro de DEC_VAR: nombre y tamaño opcional de arreglo"""
    def __init__(self, name, size=None, line=0):
        super().__init__('DECL_ITEM', line)
        self.name = name; self.size = size   # ConstNode | None
    def label(self):
        sz = f"[{self.size.value}]" if self.size else ""
        return f"ID: {self.name}{sz}"
    def children(self): return []


# ── Sentencias ────────────────────────────────────────────────────────────────
class AssignNode(Node):
    def __init__(self, var, expr, line=0):
        super().__init__('ASIGN', line)
        self.var = var; self.expr = expr
    def children(self): return [self.var, self.expr]

class ReturnNode(Node):
    def __init__(self, expr, line=0):
        super().__init__('RETURN', line)
        self.expr = expr
    def children(self): return [self.expr]

class ExprStmtNode(Node):
    def __init__(self, expr, line=0):
        super().__init__('EXPR_STMT', line)
        self.expr = expr
    def children(self): return [self.expr]

class PrintNode(Node):
    def __init__(self, exprs, line=0):
        super().__init__('OUT (print)', line)
        self.exprs = exprs
    def children(self): return self.exprs

class InputNode(Node):
    def __init__(self, variables, line=0):
        super().__init__('IN (input)', line)
        self.variables = variables
    def children(self): return self.variables


# ── Estructuras de control ────────────────────────────────────────────────────
class IfNode(Node):
    def __init__(self, cond, then_s, else_s=None, line=0):
        super().__init__('BLOQUE_IF', line)
        self.cond = cond; self.then_s = then_s; self.else_s = else_s
    def children(self):
        kids = [self.cond, self.then_s]
        if self.else_s: kids.append(self.else_s)
        return kids

class WhileNode(Node):
    def __init__(self, cond, body, line=0):
        super().__init__('BLOQUE_WHILE', line)
        self.cond = cond; self.body = body
    def children(self): return [self.cond, self.body]

class DoWhileNode(Node):
    def __init__(self, body, cond, line=0):
        super().__init__('BLOQUE_DO', line)
        self.body = body; self.cond = cond
    def children(self): return [self.body, self.cond]

class ForNode(Node):
    def __init__(self, init_id, init_e, cond, upd_id, upd_e, body, line=0):
        super().__init__('BLOQUE_FOR', line)
        self.init_id = init_id; self.init_e = init_e
        self.cond = cond
        self.upd_id = upd_id;  self.upd_e = upd_e
        self.body = body
    def label(self): return f"BLOQUE_FOR (init={self.init_id}, upd={self.upd_id})"
    def children(self): return [self.init_e, self.cond, self.upd_e, self.body]

class SwitchNode(Node):
    def __init__(self, expr, cases, line=0):
        super().__init__('BLOQUE_SWITCH', line)
        self.expr = expr; self.cases = cases
    def children(self): return [self.expr] + self.cases

class CaseNode(Node):
    def __init__(self, expr, body, line=0):
        # expr=None → default
        super().__init__('DEFAULT' if expr is None else 'CASE', line)
        self.expr = expr; self.body = body
    def children(self):
        return ([self.expr] if self.expr else []) + [self.body]


# ── Expresiones ───────────────────────────────────────────────────────────────
class BinOpNode(Node):
    def __init__(self, op, left, right, line=0):
        super().__init__('BINOP', line)
        self.op = op; self.left = left; self.right = right
    def label(self):
        t = f" [{self.sem_type}]" if self.sem_type else ""
        return f"BINOP: '{self.op}'{t}"
    def children(self): return [self.left, self.right]

class UnaryOpNode(Node):
    def __init__(self, op, operand, line=0):
        super().__init__('UNOP', line)
        self.op = op; self.operand = operand
    def label(self):
        t = f" [{self.sem_type}]" if self.sem_type else ""
        return f"UNOP: '{self.op}'{t}"
    def children(self): return [self.operand]

class VarNode(Node):
    """Variable: id  ó  id[E]"""
    def __init__(self, name, index=None, line=0):
        super().__init__('VAR', line)
        self.name = name; self.index = index
    def label(self):
        idx = "[...]" if self.index else ""
        t   = f" [{self.sem_type}]" if self.sem_type else ""
        return f"VAR: {self.name}{idx}{t}"
    def children(self): return [self.index] if self.index else []

class ConstNode(Node):
    """Constante literal: int_const | float_const | char_const"""
    def __init__(self, value, const_type, line=0):
        super().__init__('CONST', line)
        self.value = value; self.const_type = const_type
        self.sem_type = const_type  # conocido desde el parse
    def label(self):
        v = f"'{self.value}'" if self.const_type == 'char' else str(self.value)
        return f"CONST: {v} [{self.const_type}]"
    def children(self): return []
