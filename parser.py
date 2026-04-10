# =============================================================================
# parser.py - Analizador Sintáctico (Descenso Recursivo)
# Gramática basada en los diagramas de ferrocarril de la actividad
# =============================================================================
from lexer import TT, Token
from ast_nodes import *

class ParseError(Exception): pass

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ── utilidades ────────────────────────────────────────────────────────────
    def cur(self):
        return self.tokens[self.pos]

    def peek(self, offset=1):
        i = self.pos + offset
        return self.tokens[i] if i < len(self.tokens) else self.tokens[-1]

    def check(self, *types):
        return self.cur().type in types

    def match(self, *types):
        if self.check(*types):
            t = self.cur(); self.pos += 1; return t
        return None

    def expect(self, ttype, msg=None):
        if self.cur().type == ttype:
            t = self.cur(); self.pos += 1; return t
        raise ParseError(
            msg or f"L{self.cur().line}: se esperaba '{ttype.value}', "
                   f"encontrado '{self.cur().value}' ({self.cur().type.name})"
        )

    def is_tipo(self):
        return self.check(TT.INT, TT.FLOAT, TT.CHAR)

    # ── regla: INICIO ─────────────────────────────────────────────────────────
    # INICIO → program id BLOQUE
    def parse_program(self):
        ln = self.cur().line
        self.expect(TT.PROGRAM)
        name = self.expect(TT.ID).value
        block = self.parse_bloque()
        self.expect(TT.EOF)
        return ProgramNode(name, block, ln)

    # ── regla: BLOQUE ─────────────────────────────────────────────────────────
    # BLOQUE → { ORDEN* }
    def parse_bloque(self):
        ln = self.cur().line
        self.expect(TT.LBRACE)
        stmts = []
        while not self.check(TT.RBRACE, TT.EOF):
            stmts.append(self.parse_orden())
        self.expect(TT.RBRACE)
        return BlockNode(stmts, ln)

    # ── regla: ORDEN ──────────────────────────────────────────────────────────
    def parse_orden(self):
        tok = self.cur()
        if self.is_tipo():             return self.parse_dec_var()
        if tok.type == TT.IF:          return self.parse_bloque_if()
        if tok.type == TT.DO:          return self.parse_bloque_do()
        if tok.type == TT.WHILE:       return self.parse_bloque_while()
        if tok.type == TT.FOR:         return self.parse_bloque_for()
        if tok.type == TT.SWITCH:      return self.parse_bloque_switch()
        if tok.type == TT.LBRACE:      return self.parse_bloque()
        if tok.type == TT.PRINT:       return self.parse_out()
        if tok.type == TT.INPUT:       return self.parse_in()
        if tok.type == TT.RETURN:      return self.parse_return()
        if tok.type == TT.ID:          return self.parse_assign_or_expr()
        raise ParseError(f"L{tok.line}: token inesperado '{tok.value}' en ORDEN")

    # ── regla: DEC_VAR ────────────────────────────────────────────────────────
    # DEC_VAR → TIPO id ('[' CONS ']')? (',' id ('[' CONS ']')?)* ';'
    def parse_dec_var(self):
        ln = self.cur().line
        tipo = self.cur().value; self.pos += 1   # consume int/float/char
        decls = [self._parse_one_decl()]
        while self.match(TT.COMMA):
            decls.append(self._parse_one_decl())
        self.expect(TT.SEMI)
        return DeclVarNode(tipo, decls, ln)

    def _parse_one_decl(self):
        ln = self.cur().line
        name = self.expect(TT.ID).value
        size = None
        if self.match(TT.LBRACKET):
            size = self._parse_cons()
            self.expect(TT.RBRACKET)
        return VarDeclItem(name, size, ln)

    # ── regla: variable (lado izquierdo de asignación) ────────────────────────
    # variable → id | id '[' E ']'
    def _parse_variable(self):
        ln = self.cur().line
        name = self.expect(TT.ID).value
        index = None
        if self.match(TT.LBRACKET):
            index = self.parse_E()
            self.expect(TT.RBRACKET)
        return VarNode(name, index, ln)

    # ── detectar asignación vs expresión ──────────────────────────────────────
    def _peek_is_assign(self):
        """True si los tokens actuales parecen  variable = …"""
        if self.cur().type != TT.ID: return False
        nxt = self.peek(1)
        if nxt.type == TT.ASSIGN: return True
        if nxt.type == TT.LBRACKET:
            # escanear hasta ] y ver si sigue =
            depth = 0; i = self.pos + 1
            while i < len(self.tokens):
                if   self.tokens[i].type == TT.LBRACKET: depth += 1
                elif self.tokens[i].type == TT.RBRACKET:
                    depth -= 1
                    if depth == 0:
                        if i+1 < len(self.tokens) and self.tokens[i+1].type == TT.ASSIGN:
                            return True
                        break
                i += 1
        return False

    def parse_assign_or_expr(self):
        ln = self.cur().line
        if self._peek_is_assign():
            var = self._parse_variable()
            self.expect(TT.ASSIGN)
            expr = self.parse_E()
            self.expect(TT.SEMI)
            return AssignNode(var, expr, ln)
        # expresión
        expr = self.parse_E()
        self.expect(TT.SEMI)
        return ExprStmtNode(expr, ln)

    # ── return E ; ────────────────────────────────────────────────────────────
    def parse_return(self):
        ln = self.cur().line
        self.expect(TT.RETURN)
        expr = self.parse_E()
        self.expect(TT.SEMI)
        return ReturnNode(expr, ln)

    # ── OUT: print ( E (, E)* ) ; ────────────────────────────────────────────
    def parse_out(self):
        ln = self.cur().line
        self.expect(TT.PRINT); self.expect(TT.LPAREN)
        exprs = [self.parse_E()]
        while self.match(TT.COMMA):
            exprs.append(self.parse_E())
        self.expect(TT.RPAREN); self.expect(TT.SEMI)
        return PrintNode(exprs, ln)

    # ── IN: input ( variable (, variable)* ) ; ───────────────────────────────
    def parse_in(self):
        ln = self.cur().line
        self.expect(TT.INPUT); self.expect(TT.LPAREN)
        variables = [self._parse_variable()]
        while self.match(TT.COMMA):
            variables.append(self._parse_variable())
        self.expect(TT.RPAREN); self.expect(TT.SEMI)
        return InputNode(variables, ln)

    # ── BLOQUE_IF: if ( E ) ORDEN (else ORDEN)? ──────────────────────────────
    def parse_bloque_if(self):
        ln = self.cur().line
        self.expect(TT.IF); self.expect(TT.LPAREN)
        cond = self.parse_E()
        self.expect(TT.RPAREN)
        then_s = self.parse_orden()
        else_s = None
        if self.match(TT.ELSE):
            else_s = self.parse_orden()
        return IfNode(cond, then_s, else_s, ln)

    # ── BLOQUE_WHILE: while ( E ) ORDEN ──────────────────────────────────────
    def parse_bloque_while(self):
        ln = self.cur().line
        self.expect(TT.WHILE); self.expect(TT.LPAREN)
        cond = self.parse_E()
        self.expect(TT.RPAREN)
        body = self.parse_orden()
        return WhileNode(cond, body, ln)

    # ── BLOQUE_DO: do ORDEN while ( E ) ; ────────────────────────────────────
    def parse_bloque_do(self):
        ln = self.cur().line
        self.expect(TT.DO)
        body = self.parse_orden()
        self.expect(TT.WHILE); self.expect(TT.LPAREN)
        cond = self.parse_E()
        self.expect(TT.RPAREN); self.expect(TT.SEMI)
        return DoWhileNode(body, cond, ln)

    # ── BLOQUE_FOR: for ( id = E ; E ; id = E ) ORDEN ────────────────────────
    def parse_bloque_for(self):
        ln = self.cur().line
        self.expect(TT.FOR); self.expect(TT.LPAREN)
        init_id = self.expect(TT.ID).value
        self.expect(TT.ASSIGN)
        init_e = self.parse_E()
        self.expect(TT.SEMI)
        cond = self.parse_E()
        self.expect(TT.SEMI)
        upd_id = self.expect(TT.ID).value
        self.expect(TT.ASSIGN)
        upd_e = self.parse_E()
        self.expect(TT.RPAREN)
        body = self.parse_orden()
        return ForNode(init_id, init_e, cond, upd_id, upd_e, body, ln)

    # ── BLOQUE_SWITCH ─────────────────────────────────────────────────────────
    # switch ( E ) { (case E : | default :) ORDEN }
    def parse_bloque_switch(self):
        ln = self.cur().line
        self.expect(TT.SWITCH); self.expect(TT.LPAREN)
        expr = self.parse_E()
        self.expect(TT.RPAREN); self.expect(TT.LBRACE)
        cases = []
        while not self.check(TT.RBRACE, TT.EOF):
            cln = self.cur().line
            if self.match(TT.DEFAULT):
                self.expect(TT.COLON)
                body = self._parse_case_body()
                cases.append(CaseNode(None, body, cln))
            elif self.match(TT.CASE):
                ce = self.parse_E()
                self.expect(TT.COLON)
                body = self._parse_case_body()
                cases.append(CaseNode(ce, body, cln))
            else:
                break
        self.expect(TT.RBRACE)
        return SwitchNode(expr, cases, ln)

    def _parse_case_body(self):
        """Cuerpo de un case: ORDEN* (hasta case/default/})"""
        stmts = []
        while not self.check(TT.CASE, TT.DEFAULT, TT.RBRACE, TT.EOF):
            stmts.append(self.parse_orden())
        return BlockNode(stmts)

    # ── Expresiones (jerarquía de precedencia) ────────────────────────────────
    # E  → e1 ('||' e1)*
    def parse_E(self):
        ln = self.cur().line
        node = self._parse_e1()
        while self.match(TT.OR):
            right = self._parse_e1()
            node = BinOpNode('||', node, right, ln)
        return node

    # e1 → e2 ('&&' e2)*
    def _parse_e1(self):
        ln = self.cur().line
        node = self._parse_e2()
        while self.match(TT.AND):
            right = self._parse_e2()
            node = BinOpNode('&&', node, right, ln)
        return node

    # e2 → '!' e3  |  e3
    def _parse_e2(self):
        ln = self.cur().line
        if self.match(TT.NOT):
            operand = self._parse_e3()
            return UnaryOpNode('!', operand, ln)
        return self._parse_e3()

    # e3 → e4 ((== | != | < | > | <= | >=) e4)*
    def _parse_e3(self):
        ln = self.cur().line
        node = self._parse_e4()
        CMP = {TT.EQ, TT.NEQ, TT.LT, TT.GT, TT.LE, TT.GE}
        while self.check(*CMP):
            op = self.cur().value; self.pos += 1
            right = self._parse_e4()
            node = BinOpNode(op, node, right, ln)
        return node

    # e4 → e5 (('+' | '-') e5)*
    def _parse_e4(self):
        ln = self.cur().line
        node = self._parse_e5()
        while self.check(TT.PLUS, TT.MINUS):
            op = self.cur().value; self.pos += 1
            right = self._parse_e5()
            node = BinOpNode(op, node, right, ln)
        return node

    # e5 → e6 (('*' | '/' | '%') e6)*
    def _parse_e5(self):
        ln = self.cur().line
        node = self._parse_e6()
        while self.check(TT.MUL, TT.DIV, TT.MOD):
            op = self.cur().value; self.pos += 1
            right = self._parse_e6()
            node = BinOpNode(op, node, right, ln)
        return node

    # e6 → '+' e6  |  '-' e6  |  OP
    def _parse_e6(self):
        ln = self.cur().line
        if self.match(TT.PLUS):
            return UnaryOpNode('+', self._parse_e6(), ln)
        if self.match(TT.MINUS):
            return UnaryOpNode('-', self._parse_e6(), ln)
        return self._parse_op()

    # OP → id ('[' E ']')?  |  CONS  |  '(' E ')'
    def _parse_op(self):
        ln = self.cur().line
        if self.check(TT.ID):
            name = self.cur().value; self.pos += 1
            if self.match(TT.LBRACKET):
                idx = self.parse_E()
                self.expect(TT.RBRACKET)
                return VarNode(name, idx, ln)
            return VarNode(name, None, ln)
        if self.check(TT.INT_LIT, TT.FLOAT_LIT, TT.CHAR_LIT, TT.STR_LIT):
            return self._parse_cons()
        if self.match(TT.LPAREN):
            expr = self.parse_E()
            self.expect(TT.RPAREN)
            return expr
        raise ParseError(f"L{ln}: operando inesperado '{self.cur().value}'")

    # CONS → INT_LIT | FLOAT_LIT | CHAR_LIT | STR_LIT
    def _parse_cons(self):
        tok = self.cur(); self.pos += 1
        if tok.type == TT.INT_LIT:   return ConstNode(tok.value, 'int',   tok.line, tok.lexeme)
        if tok.type == TT.FLOAT_LIT: return ConstNode(tok.value, 'float', tok.line, tok.lexeme)
        if tok.type == TT.CHAR_LIT:  return ConstNode(tok.value, 'char',  tok.line, tok.lexeme)
        if tok.type == TT.STR_LIT:   return ConstNode(tok.value, 'str',   tok.line, tok.lexeme)
        raise ParseError(f"L{tok.line}: se esperaba constante, encontrado '{tok.value}'")
