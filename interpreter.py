# =============================================================================
# interpreter.py - Intérprete de árbol (tree-walker) para el subconjunto de C
# =============================================================================
from ast_nodes import *


class _ReturnSignal(Exception):
    """Señal de flujo para return."""
    def __init__(self, value): self.value = value


class RuntimeError_(Exception):
    """Error en tiempo de ejecución."""
    def __init__(self, msg, line=0):
        self.msg = msg; self.line = line
    def __str__(self):
        return f"  [ERROR DE EJECUCIÓN] L{self.line}: {self.msg}"


class Interpreter:
    def __init__(self):
        self._scopes = [{}]   # pila de ámbitos {nombre: valor}
        self._arrays = {}     # nombre -> lista de valores

    # ── manejo de ámbitos ─────────────────────────────────────────────────────
    def _push(self): self._scopes.append({})
    def _pop(self):
        if len(self._scopes) > 1: self._scopes.pop()

    def _decl(self, name, value=None):
        self._scopes[-1][name] = value

    def _set(self, name, value):
        for scope in reversed(self._scopes):
            if name in scope:
                scope[name] = value; return
        self._scopes[-1][name] = value   # crea en el ámbito actual si no existe

    def _get(self, name):
        for scope in reversed(self._scopes):
            if name in scope:
                return scope[name]
        return 0   # variable no declarada → 0

    # ── helpers de tipo ───────────────────────────────────────────────────────
    @staticmethod
    def _to_num(v):
        """Convierte un valor a número; los chars usan su valor ASCII."""
        if isinstance(v, bool):  return int(v)
        if isinstance(v, (int, float)): return v
        if isinstance(v, str):   return ord(v) if len(v) == 1 else 0
        return 0

    @staticmethod
    def _is_truthy(v):
        if v is None: return False
        if isinstance(v, str): return len(v) > 0
        return bool(v)

    @staticmethod
    def _fmt(v):
        """Formatea un valor para print."""
        if isinstance(v, float):
            return str(int(v)) if v == int(v) else str(v)
        return str(v) if v is not None else ''

    # ── dispatcher ────────────────────────────────────────────────────────────
    def execute(self, node):
        if node is None: return
        m = getattr(self, f'_exec_{node.__class__.__name__}', None)
        if m: m(node)

    def evaluate(self, node):
        if node is None: return 0
        m = getattr(self, f'_eval_{node.__class__.__name__}', None)
        return m(node) if m else 0

    # ── sentencias ────────────────────────────────────────────────────────────
    def _exec_ProgramNode(self, node):
        self.execute(node.block)

    def _exec_BlockNode(self, node):
        self._push()
        for s in node.stmts: self.execute(s)
        self._pop()

    def _exec_DeclVarNode(self, node):
        for item in node.decls:
            if item.size is not None:
                sz = int(self._to_num(item.size.value))
                self._arrays[item.name] = [0] * sz
                self._decl(item.name, None)
            else:
                default = 0.0 if node.tipo == 'float' else 0
                self._decl(item.name, default)

    def _exec_AssignNode(self, node):
        val = self.evaluate(node.expr)
        var = node.var
        if var.index is not None:
            idx = int(self._to_num(self.evaluate(var.index)))
            arr = self._arrays.get(var.name)
            if arr is None:
                raise RuntimeError_(f"'{var.name}' no es un arreglo", var.line)
            if not (0 <= idx < len(arr)):
                raise RuntimeError_(
                    f"Índice {idx} fuera de rango en '{var.name}' [0..{len(arr)-1}]",
                    var.line)
            arr[idx] = val
        else:
            self._set(var.name, val)

    def _exec_ExprStmtNode(self, node):
        self.evaluate(node.expr)

    def _exec_ReturnNode(self, node):
        raise _ReturnSignal(self.evaluate(node.expr))

    def _exec_PrintNode(self, node):
        parts = [self._fmt(self.evaluate(e)) for e in node.exprs]
        print(' '.join(parts))

    def _exec_InputNode(self, node):
        for var in node.variables:
            raw = input(f"  Ingrese {var.name}: ").strip()
            try:
                if raw.startswith("'") and raw.endswith("'") and len(raw) == 3:
                    val = raw[1]
                elif raw.startswith('"') and raw.endswith('"'):
                    val = raw[1:-1]
                elif '.' in raw:
                    val = float(raw)
                else:
                    val = int(raw)
            except ValueError:
                val = raw
            if var.index is not None:
                idx = int(self._to_num(self.evaluate(var.index)))
                arr = self._arrays.get(var.name)
                if arr is not None and 0 <= idx < len(arr):
                    arr[idx] = val
            else:
                self._set(var.name, val)

    def _exec_IfNode(self, node):
        if self._is_truthy(self.evaluate(node.cond)):
            self.execute(node.then_s)
        elif node.else_s:
            self.execute(node.else_s)

    def _exec_WhileNode(self, node):
        while self._is_truthy(self.evaluate(node.cond)):
            self.execute(node.body)

    def _exec_DoWhileNode(self, node):
        self.execute(node.body)
        while self._is_truthy(self.evaluate(node.cond)):
            self.execute(node.body)

    def _exec_ForNode(self, node):
        self._set(node.init_id, self.evaluate(node.init_e))
        while self._is_truthy(self.evaluate(node.cond)):
            self.execute(node.body)
            self._set(node.upd_id, self.evaluate(node.upd_e))

    def _exec_SwitchNode(self, node):
        val = self.evaluate(node.expr)
        default_case = None
        for case in node.cases:
            if case.expr is None:
                default_case = case
            elif self.evaluate(case.expr) == val:
                self.execute(case.body)
                return
        if default_case:
            self.execute(default_case.body)

    # ── expresiones ───────────────────────────────────────────────────────────
    def _eval_ConstNode(self, node):
        return node.value

    def _eval_VarNode(self, node):
        if node.index is not None:
            idx = int(self._to_num(self.evaluate(node.index)))
            arr = self._arrays.get(node.name)
            if arr is not None:
                if 0 <= idx < len(arr):
                    return arr[idx]
                raise RuntimeError_(
                    f"Índice {idx} fuera de rango en '{node.name}' [0..{len(arr)-1}]",
                    node.line)
            return 0
        v = self._get(node.name)
        return v if v is not None else 0

    def _eval_BinOpNode(self, node):
        left  = self.evaluate(node.left)
        right = self.evaluate(node.right)
        op = node.op

        # Concatenación de strings con +
        if op == '+' and isinstance(left, str) and isinstance(right, str):
            return left + right

        l = self._to_num(left)
        r = self._to_num(right)

        if op == '+': return l + r
        if op == '-': return l - r
        if op == '*': return l * r
        if op == '/':
            if r == 0:
                raise RuntimeError_("División por cero", node.line)
            return l / r if isinstance(l, float) or isinstance(r, float) else int(l) // int(r)
        if op == '%':
            if r == 0:
                raise RuntimeError_("Módulo por cero", node.line)
            return int(l) % int(r)
        if op == '==': return int(left == right)
        if op == '!=': return int(left != right)
        if op == '<':  return int(l <  r)
        if op == '>':  return int(l >  r)
        if op == '<=': return int(l <= r)
        if op == '>=': return int(l >= r)
        if op == '&&': return int(self._is_truthy(left) and self._is_truthy(right))
        if op == '||': return int(self._is_truthy(left) or  self._is_truthy(right))
        return 0

    def _eval_UnaryOpNode(self, node):
        val = self.evaluate(node.operand)
        v   = self._to_num(val)
        if node.op == '-': return -v
        if node.op == '+': return +v
        if node.op == '!': return int(not self._is_truthy(val))
        return val

    # ── punto de entrada público ──────────────────────────────────────────────
    def run(self, tree):
        try:
            self.execute(tree)
            print("\n  [Programa finalizado]")
        except _ReturnSignal as r:
            print(f"\n  [Retorno del programa: {self._fmt(r.value)}]")
        except RuntimeError_ as e:
            print(f"\n{e}")
        except KeyboardInterrupt:
            print("\n  [Ejecución interrumpida por el usuario]")
        except RecursionError:
            print("\n  [ERROR DE EJECUCIÓN]: desbordamiento de pila (recursión excesiva)")
        except Exception as e:
            print(f"\n  [ERROR INESPERADO]: {e}")
