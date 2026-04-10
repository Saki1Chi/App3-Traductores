# =============================================================================
# codegen.py - Generador de Código Intermedio
#   Genera simultáneamente:
#     • TAC  (Three Address Code) — texto legible
#     • Cuádruplos (op, arg1, arg2, resultado) — tabla
# =============================================================================
from ast_nodes import *

class CodeGen:
    def __init__(self):
        self.code  = []    # líneas TAC
        self.quads = []    # lista de (op, arg1, arg2, resultado)
        self._tc   = 0     # contador de temporales
        self._lc   = 0     # contador de etiquetas

    # ── factory ───────────────────────────────────────────────────────────────
    def _tmp(self): self._tc += 1; return f"t{self._tc}"
    def _lbl(self): self._lc += 1; return f"L{self._lc}"

    # ── emisores duales (TAC + cuádruplo) ────────────────────────────────────
    def _e(self, line): self.code.append(line)

    def _q(self, op, a1='-', a2='-', res='-'):
        self.quads.append((str(op), str(a1), str(a2), str(res)))

    def _begin(self, name):
        self._e(f"    begin {name}")
        self._q('begin', name)

    def _end(self, name):
        self._e(f"    end {name}")
        self._q('end', name)

    def _label(self, L):
        self._e(f"{L}:")
        self._q('label', L)

    def _goto(self, L):
        self._e(f"    goto {L}")
        self._q('goto', res=L)

    def _if(self, cond, L):
        self._e(f"    if {cond} goto {L}")
        self._q('if_true', cond, res=L)

    def _ifF(self, cond, L):
        self._e(f"    ifFalse {cond} goto {L}")
        self._q('if_false', cond, res=L)

    def _copy(self, dst, src):
        self._e(f"    {dst} = {src}")
        self._q(':=', src, res=dst)

    def _bin(self, dst, a, op, b):
        self._e(f"    {dst} = {a} {op} {b}")
        self._q(op, a, b, dst)

    def _un(self, dst, op, a):
        self._e(f"    {dst} = {op}{a}")
        self._q(f'u{op}', a, res=dst)

    def _arrd(self, dst, arr, i):
        self._e(f"    {dst} = {arr}[{i}]")
        self._q('=[]', arr, i, dst)

    def _arrw(self, arr, i, v):
        self._e(f"    {arr}[{i}] = {v}")
        self._q('[]=', v, i, arr)

    def _print(self, v):
        self._e(f"    print {v}")
        self._q('print', v)

    def _input(self, v):
        self._e(f"    input {v}")
        self._q('input', res=v)

    def _ret(self, v=None):
        self._e(f"    return{(' ' + str(v)) if v else ''}")
        self._q('return', v if v else '-')

    def _alloc(self, t, name, sz=None):
        if sz:
            self._e(f"    alloc {t} {name}[{sz}]")
            self._q('alloc', t, str(sz), f'{name}[]')
        else:
            self._e(f"    alloc {t} {name}")
            self._q('alloc', t, res=name)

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
        self._begin(node.name)
        self.gen(node.block)
        self._end(node.name)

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
                self._q('input', res=f'{var.name}[{idx}]')
            else:
                self._input(var.name)

    # ── if-else ───────────────────────────────────────────────────────────────
    def g_IfNode(self, node):
        cond   = self.gen(node.cond)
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
        init_v  = self.gen(node.init_e)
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
        for i, case in enumerate(node.cases):
            if case.expr is not None:
                cv = self.gen(case.expr)
                t  = self._tmp()
                self._bin(t, expr_v, '==', cv)
                self._if(t, lbls[i])
            else:
                self._goto(lbls[i])
        self._goto(l_end)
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
        if node.const_type == 'str':
            return f'"{node.value}"'
        return str(node.value)

    # ── salida ────────────────────────────────────────────────────────────────
    def get_code(self):
        return "\n".join(self.code)

    def get_quadruples(self):
        """Devuelve los cuádruplos formateados como tabla."""
        W = 12
        header = f"  {'No.':>4}  {'Operador':<{W}}  {'Arg 1':<{W}}  {'Arg 2':<{W}}  {'Resultado':<{W}}"
        sep    = "  " + "-" * (len(header) - 2)
        lines  = [header, sep]
        for i, (op, a1, a2, res) in enumerate(self.quads, 1):
            lines.append(f"  {i:>4}  {op:<{W}}  {a1:<{W}}  {a2:<{W}}  {res:<{W}}")
        return "\n".join(lines)
