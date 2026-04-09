# =============================================================================
# lexer.py - Análisis Léxico
# Gramática: program id BLOQUE con tipos int, float, char
# =============================================================================
from enum import Enum, auto

class TT(Enum):
    # Palabras reservadas
    PROGRAM = 'program'; INT = 'int'; FLOAT = 'float'; CHAR = 'char'
    IF = 'if'; ELSE = 'else'; WHILE = 'while'; DO = 'do'
    FOR = 'for'; SWITCH = 'switch'; CASE = 'case'; DEFAULT = 'default'
    RETURN = 'return'; PRINT = 'print'; INPUT = 'input'
    # Literales
    INT_LIT = 'INT_LIT'; FLOAT_LIT = 'FLOAT_LIT'; CHAR_LIT = 'CHAR_LIT'
    # Identificador
    ID = 'ID'
    # Operadores aritméticos
    PLUS = '+'; MINUS = '-'; MUL = '*'; DIV = '/'; MOD = '%'
    # Operadores de comparación
    EQ = '=='; NEQ = '!='; LT = '<'; GT = '>'; LE = '<='; GE = '>='
    # Operadores lógicos
    AND = '&&'; OR = '||'; NOT = '!'
    # Asignación
    ASSIGN = '='
    # Delimitadores
    LPAREN = '('; RPAREN = ')'; LBRACE = '{'; RBRACE = '}'
    LBRACKET = '['; RBRACKET = ']'; SEMI = ';'; COMMA = ','; COLON = ':'
    EOF = 'EOF'

KEYWORDS = {
    'program': TT.PROGRAM, 'int': TT.INT, 'float': TT.FLOAT, 'char': TT.CHAR,
    'if': TT.IF, 'else': TT.ELSE, 'while': TT.WHILE, 'do': TT.DO,
    'for': TT.FOR, 'switch': TT.SWITCH, 'case': TT.CASE, 'default': TT.DEFAULT,
    'return': TT.RETURN, 'print': TT.PRINT, 'input': TT.INPUT,
}

class Token:
    def __init__(self, type, value, line):
        self.type = type; self.value = value; self.line = line
    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, L{self.line})"

class LexerError(Exception): pass

class Lexer:
    def __init__(self, source):
        self.src = source; self.pos = 0; self.line = 1

    def _peek(self, offset=0):
        i = self.pos + offset
        return self.src[i] if i < len(self.src) else None

    def _advance(self):
        ch = self.src[self.pos]; self.pos += 1
        if ch == '\n': self.line += 1
        return ch

    def _skip(self):
        while self.pos < len(self.src):
            ch = self._peek()
            if ch in ' \t\n\r':
                self._advance()
            elif ch == '/' and self._peek(1) == '/':
                while self.pos < len(self.src) and self._peek() != '\n':
                    self._advance()
            elif ch == '/' and self._peek(1) == '*':
                self._advance(); self._advance()
                while self.pos < len(self.src):
                    if self._peek() == '*' and self._peek(1) == '/':
                        self._advance(); self._advance(); break
                    self._advance()
            else:
                break

    def _read_num(self):
        start = self.pos; is_f = False
        while self.pos < len(self.src) and self.src[self.pos].isdigit():
            self._advance()
        if self.pos < len(self.src) and self.src[self.pos] == '.':
            is_f = True; self._advance()
            while self.pos < len(self.src) and self.src[self.pos].isdigit():
                self._advance()
        raw = self.src[start:self.pos]
        if is_f:
            return Token(TT.FLOAT_LIT, float(raw), self.line)
        return Token(TT.INT_LIT, int(raw), self.line)

    def _read_char(self):
        ln = self.line; self._advance()  # skip '
        if self._peek() == '\\':
            self._advance()
            esc = {'n':'\n','t':'\t','\\':'\\', "'":"'", '0':'\0'}
            ch = esc.get(self._advance(), '?')
        else:
            ch = self._advance()
        if self._peek() != "'":
            raise LexerError(f"L{ln}: literal char no cerrado")
        self._advance()
        return Token(TT.CHAR_LIT, ch, ln)

    def _read_id(self):
        start = self.pos
        while self.pos < len(self.src) and (self.src[self.pos].isalnum() or self.src[self.pos] == '_'):
            self._advance()
        word = self.src[start:self.pos]
        return Token(KEYWORDS.get(word, TT.ID), word, self.line)

    def tokenize(self):
        tokens = []
        while True:
            self._skip()
            if self.pos >= len(self.src):
                tokens.append(Token(TT.EOF, None, self.line)); break
            ln = self.line; ch = self._peek()
            if ch.isdigit():
                tokens.append(self._read_num())
            elif ch == "'":
                tokens.append(self._read_char())
            elif ch.isalpha() or ch == '_':
                tokens.append(self._read_id())
            else:
                self._advance()
                nxt = self._peek()
                if   ch == '=' and nxt == '=': self._advance(); tokens.append(Token(TT.EQ,  '==', ln))
                elif ch == '!' and nxt == '=': self._advance(); tokens.append(Token(TT.NEQ, '!=', ln))
                elif ch == '<' and nxt == '=': self._advance(); tokens.append(Token(TT.LE,  '<=', ln))
                elif ch == '>' and nxt == '=': self._advance(); tokens.append(Token(TT.GE,  '>=', ln))
                elif ch == '&' and nxt == '&': self._advance(); tokens.append(Token(TT.AND, '&&', ln))
                elif ch == '|' and nxt == '|': self._advance(); tokens.append(Token(TT.OR,  '||', ln))
                elif ch == '=': tokens.append(Token(TT.ASSIGN, '=', ln))
                elif ch == '!': tokens.append(Token(TT.NOT, '!', ln))
                elif ch == '<': tokens.append(Token(TT.LT,  '<', ln))
                elif ch == '>': tokens.append(Token(TT.GT,  '>', ln))
                elif ch == '+': tokens.append(Token(TT.PLUS,'+', ln))
                elif ch == '-': tokens.append(Token(TT.MINUS,'-',ln))
                elif ch == '*': tokens.append(Token(TT.MUL, '*', ln))
                elif ch == '/': tokens.append(Token(TT.DIV, '/', ln))
                elif ch == '%': tokens.append(Token(TT.MOD, '%', ln))
                elif ch == '(': tokens.append(Token(TT.LPAREN, '(', ln))
                elif ch == ')': tokens.append(Token(TT.RPAREN, ')', ln))
                elif ch == '{': tokens.append(Token(TT.LBRACE,  '{', ln))
                elif ch == '}': tokens.append(Token(TT.RBRACE,  '}', ln))
                elif ch == '[': tokens.append(Token(TT.LBRACKET,'[', ln))
                elif ch == ']': tokens.append(Token(TT.RBRACKET,']', ln))
                elif ch == ';': tokens.append(Token(TT.SEMI,   ';', ln))
                elif ch == ',': tokens.append(Token(TT.COMMA,  ',', ln))
                elif ch == ':': tokens.append(Token(TT.COLON,  ':', ln))
                else: raise LexerError(f"L{ln}: carácter inesperado '{ch}'")
        return tokens
