# App3 — Analizador Semántico y Generador de Código Intermedio

> **Traductores de Lenguaje II** · Actividad 3 — Escritura de Gramáticas  
> Alumno: **Masao (Saki1Chi)**  
> Lenguaje: Python 3.11 · Plataforma: Windows 11

---

## Descripción

Implementación completa de un **analizador semántico** y **generador de código intermedio (TAC)** para un lenguaje de programación de tipo C, definido mediante diagramas de ferrocarril. El sistema ejecuta 7 fases secuenciales sobre un programa fuente `.txt`:

```
Fuente → Léxico → Sintáctico → Semántico → ASA Anotado → Código Intermedio (TAC)
```

---

## Características

- **Análisis léxico** — tokenizador completo con soporte para comentarios `//` y `/* */`
- **Análisis sintáctico** — parser de descenso recursivo (LL(1)) que construye el ASA
- **Reglas semánticas** — anotación de tipos en cada nodo del árbol
- **Tablas de tipo** — aritmética, comparación, lógicos y compatibilidad de asignación
- **Verificación semántica** — expresiones, condiciones, repeticiones, E/S y procedimientos
- **Árbol generado** — visualización ASCII antes y después del análisis semántico
- **Código intermedio** — Three Address Code (TAC) con temporales y etiquetas

---

## Estructura del Proyecto

```
App3/
├── main.py            ← Driver principal (EJECUTAR ESTE)
├── lexer.py           ← Fase 1: Análisis léxico
├── ast_nodes.py       ← Nodos del Árbol Sintáctico Abstracto
├── parser.py          ← Fase 2: Análisis sintáctico (descenso recursivo)
├── symbol_table.py    ← Tabla de símbolos con scoping léxico
├── semantic.py        ← Fase 3: Análisis semántico + tablas de tipo
├── codegen.py         ← Fase 4: Generación de código intermedio TAC
├── test.txt           ← Programa de prueba (cubre todas las construcciones)
├── DOCUMENTACION.html ← Documentación completa (abrir en navegador)
└── README.md          ← Este archivo
```

---

## Instalación y Uso

### Requisitos
- Python **3.9** o superior
- Sin dependencias externas (solo biblioteca estándar)

### Ejecución

```bash
# Clonar el repositorio
git clone https://github.com/Saki1Chi/App3-Traductores.git
cd App3-Traductores

# Ejecutar con el programa de prueba incluido
python main.py

# Ejecutar con un programa propio
python main.py mi_programa.txt

# Guardar la salida en archivo
python main.py > salida.txt
```

---

## Gramática del Lenguaje

```
INICIO    →  'program' ID BLOQUE
BLOQUE    →  '{' ORDEN* '}'
ORDEN     →  DEC_VAR | BLOQUE_IF | BLOQUE_WHILE | BLOQUE_DO
           | BLOQUE_FOR | BLOQUE_SWITCH | OUT | IN | 'return' E ';'
           | variable '=' E ';' | E ';'

TIPO      →  'int' | 'float' | 'char'
DEC_VAR   →  TIPO ID ('[' CONS ']')? (',' ID ('[' CONS ']')?)* ';'

E         →  e1 ('||' e1)*
e1        →  e2 ('&&' e2)*
e2        →  '!' e3 | e3
e3        →  e4 (('=='|'!='|'<'|'>'|'<='|'>=') e4)*
e4        →  e5 (('+'|'-') e5)*
e5        →  e6 (('*'|'/'|'%') e6)*
e6        →  '+'e6 | '-'e6 | OP
OP        →  ID ('[' E ']')? | CONS | '(' E ')'
```

---

## Tablas de Tipo

### Operadores Aritméticos (+, -, \*, /, %)

| op1 \ op2 | int   | float | char  |
|-----------|-------|-------|-------|
| int       | int   | float | int   |
| float     | float | float | float |
| char      | int   | float | int   |

### Operadores de Comparación (==, !=, <, >, <=, >=)

Resultado siempre `bool` si los tipos son compatibles.

### Compatibilidad de Asignación

| source \ target | int  | float | char  |
|-----------------|------|-------|-------|
| int             | OK   | OK    | WARN  |
| float           | WARN | OK    | ERROR |
| char            | OK   | OK    | OK    |

---

## Ejemplo de Entrada y Salida

### Entrada (`test.txt`)

```c
program ejemplo {
    int a, b, c;
    float x;

    a = 10;
    b = 3;
    x = a + 2.5;        // int + float → float

    if (a > b) {
        print(a, b);
    } else {
        print(b);
    }

    for (a = 0; a < 5; a = a + 1) {
        print(a);
    }

    return c;
}
```

### Salida — Árbol Anotado (extracto)

```
PROGRAMA: ejemplo
`-- BLOQUE
    |-- DEC_VAR [tipo=int]
    |   |-- ID: a
    |   |-- ID: b
    |   `-- ID: c
    |-- ASIGN [int]
    |   |-- VAR: a [int]
    |   `-- CONST: 10 [int]
    |-- ASIGN [float]
    |   |-- VAR: x [float]
    |   `-- BINOP: '+' [float]
    |       |-- VAR: a [int]
    |       `-- CONST: 2.5 [float]
    ...
```

### Salida — Código Intermedio TAC (extracto)

```
    begin ejemplo
    alloc int a
    alloc int b
    alloc int c
    alloc float x
    a = 10
    b = 3
    t1 = a + 2.5
    x = t1
    t2 = a > b
    ifFalse t2 goto L1
    print a
    print b
    goto L2
L1:
    print b
L2:
    ...
    return c
    end ejemplo
```

---

## Construcciones del Lenguaje Soportadas

| Construcción         | Sintaxis                                      |
|----------------------|-----------------------------------------------|
| Declaración          | `int x, y; float z; char c; int arr[5];`     |
| Asignación           | `x = expr;` · `arr[i] = expr;`               |
| Aritmética           | `+  -  *  /  %`                              |
| Comparación          | `==  !=  <  >  <=  >=`  → `bool`            |
| Lógicos              | `&&  \|\|  !`  → `bool`                     |
| Condicional          | `if (E) ORDEN else ORDEN`                    |
| Ciclo while          | `while (E) ORDEN`                            |
| Ciclo do-while       | `do ORDEN while (E);`                        |
| Ciclo for            | `for (id=E; E; id=E) ORDEN`                 |
| Switch               | `switch (E) { case E: ... default: ... }`   |
| Entrada              | `input(var1, var2);`                         |
| Salida               | `print(expr1, expr2);`                       |
| Retorno              | `return E;`                                  |

---

## Documentación

Abrir `DOCUMENTACION.html` en cualquier navegador para ver la documentación completa con:
- Diseño del analizador y diagramas
- Manual técnico
- Manual de usuario
- Listado de programas de prueba

---

## Licencia

Proyecto académico — Traductores de Lenguaje II · 2026
