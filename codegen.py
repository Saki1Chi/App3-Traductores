# =============================================================================
# codegen.py - Generador de Código Intermedio (Código de Tres Direcciones)
#   Formato TAC (Three Address Code):
#     t1 = a op b        (operación binaria)
#     t1 = op a          (operación unaria)
#     t1 = a             (copia)
#     t1 = a[i]          (lectura de arreglo)
#     a[i] = t1          (escritura de arreglo)
#     ifFalse t goto L   (salto condicional falso)
#     if t goto L        (salto condicional verdadero)
#     goto L             (salto incondicional)
#     L:                 (etiqueta)
#     print a            (salida)
#     input a            (entrada)
#     return a           (retorno)
#     alloc T x          (reserva de variable)
#     alloc T x[n]       (reserva de arreglo)
# =============================================================================
from ast_nodes import *

class CodeGen:
    def __init__(self):
        self.code = []
        self._tc = 0   # contador de temporales
        self._lc = 0   # contador de etiquetas

    # ── factory ───────────────────────────────────────────────────────────────
    def _tmp(self):
        self._tc += 1; return f"t{self._tc}"

    def _lbl(self):
        self._lc += 1; return f"L{self._lc}"

    # ── emisores ──────────────────────────────────────────────────────────────
    def _e(self, line):          self.code.append(line)
    def _label(self, L):         self._e(f"{L}:")
    def _goto(self, L):          self._e(f"    goto {L}")
    def _if(self, cond, L):      self._e(f"    if {cond} goto {L}")
    def _ifF(self, cond, L):     self._e(f"    ifFalse {cond} goto {L}")
    def _copy(self, dst, src):   self._e(f"    {dst} = {src}")
    def _bin(self, dst, a, op, b): self._e(f"    {dst} = {a} {op} {b}")
    def _un(self, dst, op, a):   self._e(f"    {dst} = {op}{a}")
    def _arrd(self, dst, arr, i):self._e(f"    {dst} = {arr}[{i}]")
    def _arrw(self, arr, i, v):  self._e(f"    {arr}[{i}] = {v}")
    def _print(self, v):         self._e(f"    print {v}")
    def _input(self, v):         self._e(f"    input {v}")
    def _ret(self, v=None):      self._e(f"    return{(' '+v) if v else ''}")
    def _alloc(self, t, name, sz=None):
        if sz: self._e(f"    alloc {t} {name}[{sz}]")
        else:  self._e(f"    alloc {t} {name}")

    # ── dispatcher ────────────────────────────────────────────────────────────
    def gen(self, node):
        if node is None: return None
        m = getattr(self, f"g_{node.__class__.__name__}", self.g_default)
        return m(node)

    def g_default(self, node):
        for c in node.children(): self.gen(c)
        return None

    # ── nodos ─────────────────────────────────────────────────────────────────
    def g_ProgramNode(self, node):
        self._e(f"# ── Programa: {node.name} ──")
        self._e(f"    begin {node.name}")
        self.gen(node.block)
        self._e(f"    end {node.name}")

    def g_BlockNode(self, node):
        for s in node.stmts: self.gen(s)

    def g_DeclVarNode(self, node):
        for item in node.decls:
            if item.size:
                self._alloc(node.tipo, item.name, item.size.value)
            else:
                self._alloc(node.tipo, item.name)

    def g_AssignNode(self, node):
        val = self.gen(node.expr)
        var = node.var
        if var.index is not None:
            idx = self.gen(var.index)
            self._arrw(var.name, idx, val)
        else:
            self._copy(var.name, val)

    def g_ReturnNode(self, node):
        v = self.gen(node.expr)
        self._ret(v)

    def g_ExprStmtNode(self, node):
        self.gen(node.expr)

    def g_PrintNode(self, node):
        for e in node.exprs:
            v = self.gen(e)
            self._print(v)

    def g_InputNode(self, node):
        for var in node.variables:
            if var.index is not None:
                idx = self.gen(var.index)
                self._e(f"    input {var.name}[{idx}]")
            else:
                self._input(var.name)

    # ── if-else ───────────────────────────────────────────────────────────────
    def g_IfNode(self, node):
        cond = self.gen(node.cond)
        l_else = self._lbl()
        l_end  = self._lbl()
        self._ifF(cond, l_else)
        self.gen(node.then_s)
        if node.else_s:
            self._goto(l_end)
        self._label(l_else)
        if node.else_s:
            self.gen(node.else_s)
            self._label(l_end)

    # ── while ─────────────────────────────────────────────────────────────────
    def g_WhileNode(self, node):
        l_start = self._lbl()
        l_end   = self._lbl()
        self._label(l_start)
        cond = self.gen(node.cond)
        self._ifF(cond, l_end)
        self.gen(node.body)
        self._goto(l_start)
        self._label(l_end)

    # ── do-while ──────────────────────────────────────────────────────────────
    def g_DoWhileNode(self, node):
        l_start = self._lbl()
        self._label(l_start)
        self.gen(node.body)
        cond = self.gen(node.cond)
        self._if(cond, l_start)

    # ── for ───────────────────────────────────────────────────────────────────
    def g_ForNode(self, node):
        init_v = self.gen(node.init_e)
        self._copy(node.init_id, init_v)
        l_start = self._lbl()
        l_end   = self._lbl()
        self._label(l_start)
        cond = self.gen(node.cond)
        self._ifF(cond, l_end)
        self.gen(node.body)
        upd_v = self.gen(node.upd_e)
        self._copy(node.upd_id, upd_v)
        self._goto(l_start)
        self._label(l_end)

    # ── switch ────────────────────────────────────────────────────────────────
    def g_SwitchNode(self, node):
        expr_v = self.gen(node.expr)
        lbls   = [self._lbl() for _ in node.cases]
        l_end  = self._lbl()
        # comparaciones
        for i, case in enumerate(node.cases):
            if case.expr is not None:
                cv = self.gen(case.expr)
                t  = self._tmp()
                self._bin(t, expr_v, '==', cv)
                self._if(t, lbls[i])
            else:
                self._goto(lbls[i])
        self._goto(l_end)
        # cuerpos
        for i, case in enumerate(node.cases):
            self._label(lbls[i])
            self.gen(case.body)
            self._goto(l_end)
        self._label(l_end)

    # ── expresiones ───────────────────────────────────────────────────────────
    def g_BinOpNode(self, node):
        left  = self.gen(node.left)
        right = self.gen(node.right)
        t = self._tmp()
        self._bin(t, left, node.op, right)
        return t

    def g_UnaryOpNode(self, node):
        operand = self.gen(node.operand)
        t = self._tmp()
        self._un(t, node.op, operand)
        return t

    def g_VarNode(self, node):
        if node.index is not None:
            idx = self.gen(node.index)
            t   = self._tmp()
            self._arrd(t, node.name, idx)
            return t
        return node.name

    def g_ConstNode(self, node):
        if node.const_type == 'char':
            return f"'{node.value}'"
        return str(node.value)

    # ── resultado final ───────────────────────────────────────────────────────
    def get_code(self):
        return "\n".join(self.code)
