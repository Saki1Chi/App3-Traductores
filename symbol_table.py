# =============================================================================
# symbol_table.py - Tabla de Símbolos con manejo de alcance (scope)
# =============================================================================

class Symbol:
    def __init__(self, name, tipo, is_array=False, array_size=None):
        self.name = name
        self.tipo = tipo          # 'int' | 'float' | 'char'
        self.is_array = is_array
        self.array_size = array_size   # int si es arreglo

    def __repr__(self):
        sz = f"[{self.array_size}]" if self.is_array else ""
        return f"{self.tipo} {self.name}{sz}"


class SymbolTable:
    def __init__(self):
        self.scopes  = [{}]   # pila de diccionarios {nombre → Symbol}
        self.catalog = {}     # catálogo global acumulativo (no se borra)

    # ── alcance ───────────────────────────────────────────────────────────────
    def push_scope(self):
        self.scopes.append({})

    def pop_scope(self):
        if len(self.scopes) > 1:
            self.scopes.pop()

    # ── operaciones ───────────────────────────────────────────────────────────
    def declare(self, name, tipo, is_array=False, array_size=None):
        """Declara en el alcance actual. Retorna False si ya existe."""
        current = self.scopes[-1]
        if name in current:
            return False
        sym = Symbol(name, tipo, is_array, array_size)
        current[name] = sym
        self.catalog[name] = sym   # registro permanente
        return True

    def lookup(self, name):
        """Busca desde el alcance más interno hacia afuera."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def lookup_current(self, name):
        """Busca solo en el alcance actual."""
        return self.scopes[-1].get(name)

    # ── visualización ─────────────────────────────────────────────────────────
    def display(self):
        lines = ["=" * 50, "  TABLA DE SIMBOLOS (catalogo completo)", "=" * 50]
        if not self.catalog:
            lines.append("  (sin declaraciones)")
        for sym in self.catalog.values():
            sz   = f"  size={sym.array_size}" if sym.is_array else ""
            kind = "array" if sym.is_array else "var  "
            lines.append(f"  {sym.tipo:<8} {sym.name:<12}  [{kind}{sz}]")
        lines.append("=" * 50)
        return "\n".join(lines)
