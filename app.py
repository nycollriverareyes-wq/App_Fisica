
# app.py - Análisis Dimensional (Diseño personalizado para Nycoll)
import streamlit as st
from sympy import sympify, Symbol, Integer, Float
from dataclasses import dataclass
from typing import Tuple, Dict
import pandas as pd

# ------- Página -------
st.set_page_config(page_title="Análisis Dimensional — Física", layout="wide")

# Paleta (nombres referenciales)
COLORS = {
    "royal": "#334EAC",    # Royal
    "moon":  "#F7F2EB",    # Moon (fondo claro)
    "china": "#7096D1",    # China
    "asian": "#F2F0DE",    # Asian Pear
    "midnight": "#081F5C", # Midnight (oscuro)
    "dawn": "#D0E3FF",     # Dawn (claro)
    "accent": "#BAD6EB"    # Sky-like accent
}

# Estilos CSS (para acercarnos al estilo visual pedido)
st.markdown(f"""
<style>
/* Fuente y espaciado */
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Inter:wght@300;400;600&display=swap');
html, body, [class*="css"]  {{ font-family: 'Inter', sans-serif; background: {COLORS['moon']}; }}
h1, h2, h3, .stMarkdown h1 {{ font-family: 'Playfair Display', serif; }}
/* Contenedor principal */
.main-card {{ background: linear-gradient(180deg, rgba(255,255,255,0.9), rgba(255,255,255,0.95)); 
              border-radius: 18px; padding: 28px; box-shadow: 0 6px 30px rgba(8,31,92,0.08); }}
.section-title {{ color: {COLORS['midnight']}; margin-bottom:6px; }}
.muted {{ color: #6b6b6b; font-size:14px; }}
.input-box {{ background: #fff; padding:12px; border-radius:10px; border:1px solid rgba(0,0,0,0.06) }}
.footer {{ text-align:center; color: #4a4a4a; padding:18px; font-size:14px; }}
.explain-box {{ background: linear-gradient(90deg, {COLORS['dawn']}, {COLORS['asian']}); padding:12px; border-radius:10px; }}
.result-ok {{ background: rgba(106,190,255,0.12); padding:12px; border-radius:8px; }}
.result-bad {{ background: rgba(255,150,150,0.12); padding:12px; border-radius:8px; }}
</style>
""", unsafe_allow_html=True)

# ------- Dimensional vector and evaluator -------
BASES = ("L", "M", "T", "I", "Θ", "N", "J")

@dataclass(frozen=True)
class DimVec:
    exps: Tuple[float, float, float, float, float, float, float]
    def __add__(self, other: 'DimVec') -> 'DimVec':
        return DimVec(tuple(a + b for a, b in zip(self.exps, other.exps)))
    def __sub__(self, other: 'DimVec') -> 'DimVec':
        return DimVec(tuple(a - b for a, b in zip(self.exps, other.exps)))
    def pow(self, p: float) -> 'DimVec':
        return DimVec(tuple(a * p for a in self.exps))
    def is_dimensionless(self) -> bool:
        return all(abs(e) < 1e-12 for e in self.exps)
    def pretty(self) -> str:
        parts = []
        for base, e in zip(BASES, self.exps):
            if abs(e) > 1e-12:
                if abs(e - int(e)) < 1e-12:
                    e = int(round(e))
                parts.append(f"{base}^{e}")
        return "1 (adimensional)" if not parts else " · ".join(parts)

ZERO = DimVec((0,0,0,0,0,0,0))
L = DimVec((1,0,0,0,0,0,0))
M = DimVec((0,1,0,0,0,0,0))
T = DimVec((0,0,1,0,0,0,0))

PREDEF = {
    "x": (L, "m"),
    "y": (L, "m"),
    "z": (L, "m"),
    "m": (M, "kg"),
    "t": (T, "s"),
    "v": (DimVec((1,0,-1,0,0,0,0)), "m/s"),
    "a": (DimVec((1,0,-2,0,0,0,0)), "m/s^2"),
    "F": (DimVec((1,1,-2,0,0,0,0)), "N"),
    "E": (DimVec((2,1,-2,0,0,0,0)), "J"),
    "rho": (DimVec((-3,1,0,0,0,0,0)), "kg/m^3"),
    "g": (DimVec((1,0,-2,0,0,0,0)), "m/s^2"),
    "pi": (ZERO, "1")
}

def make_sym_dim_dict(custom: Dict[str, DimVec]):
    base = {k: v[0] for k,v in PREDEF.items()}
    base.update(custom)
    return base

class DimensionalEvaluator:
    def __init__(self, symbols_dim: Dict[str, DimVec]):
        self.symbols_dim = symbols_dim
    def eval(self, expr):
        from sympy import Integer, Float
        if isinstance(expr, (Integer, Float)):
            return ZERO
        tname = type(expr).__name__
        if tname == 'Symbol':
            name = str(expr)
            if name not in self.symbols_dim:
                raise ValueError(f"No se definió la dimensión de '{name}'.")
            return self.symbols_dim[name]
        if tname == 'Pow':
            base = self.eval(expr.base)
            exp = expr.exp
            if exp.is_Number:
                if not exp.is_integer() and not base.is_dimensionless():
                    raise ValueError("Exponentes no enteros solo si la base es adimensional.")
                return base.pow(float(exp))
            else:
                ed = self.eval(exp)
                if not ed.is_dimensionless():
                    raise ValueError("El exponente debe ser adimensional.")
                return base
        if tname == 'Mul':
            dim = ZERO
            for a in expr.args:
                dim = dim + self.eval(a)
            return dim
        if tname == 'Add':
            dims = [self.eval(a) for a in expr.args]
            first = dims[0]
            for d in dims[1:]:
                if d.exps != first.exps:
                    raise ValueError("En una suma/resta, todos los términos deben tener la misma dimensión.")
            return first
        if hasattr(expr, 'func'):
            name = expr.func.__name__.lower()
            args = [self.eval(a) for a in expr.args]
            if name in ('sin','cos','tan','exp','log','ln'):
                if not all(a.is_dimensionless() for a in args):
                    raise ValueError(f"La función {name} requiere argumentos adimensionales.")
                return ZERO
            if name == 'sqrt':
                return args[0].pow(0.5)
            return args[0]
        raise ValueError(f"No se pudo analizar: {expr}")

# ------- Interfaz -------
st.markdown('<div class="main-card">', unsafe_allow_html=True)

# Header
st.markdown(f"<h1 style='margin-bottom:4px'>{'Análisis Dimensional — Física'}</h1>", unsafe_allow_html=True)
st.markdown(f"<div class='muted'>Aplicación interactiva para verificar la consistencia dimensional de ecuaciones y practicar.</div>", unsafe_allow_html=True)
st.markdown("<hr>", unsafe_allow_html=True)

# Two-column layout: left explanation + right interactive panel
left, right = st.columns([1.2, 1])

with left:
    st.markdown("<h3 class='section-title'>¿Qué es el análisis dimensional?</h3>", unsafe_allow_html=True)
    st.markdown("<div class='muted'>El análisis dimensional consiste en comprobar que ambos lados de una ecuación física tengan la misma combinación de dimensiones básicas (L, M, T, I, Θ, N, J). Si las dimensiones no coinciden, la ecuación no es físicamente consistente.</div>", unsafe_allow_html=True)
    st.markdown("### Instrucciones generales", unsafe_allow_html=True)
    st.markdown("<div class='explain-box'><ol><li>En el panel derecho, escribe la ecuación que quieres verificar (por ejemplo, <code>F = m * a</code>).</li><li>Si usas símbolos no definidos, añádelos en 'Símbolos personalizados' indicando sus exponentes en L, M, T, I, Θ, N, J.</li><li>Presiona el botón 'Analizar ecuación'.</li><li>La app mostrará las dimensiones calculadas para cada lado y si la ecuación es consistente.</li></ol></div>", unsafe_allow_html=True)
    st.markdown("### Ejemplos de entrada", unsafe_allow_html=True)
    st.markdown("<div class='muted'>Ejemplos válidos: <code>F = m * a</code>, <code>E = 1/2 * m * v**2</code>, <code>v = d / t</code>, <code>T = 2*pi*sqrt(L/g)</code></div>", unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("<h4 class='section-title'>Biblioteca rápida de símbolos</h4>", unsafe_allow_html=True)
    df = pd.DataFrame([{'símbolo':k, 'unidad': PREDEF[k][1], 'dimensión': PREDEF[k][0].pretty()} for k in PREDEF])
    st.dataframe(df, use_container_width=True, height=220)

with right:
    st.markdown("<h3 class='section-title'>Analizador</h3>", unsafe_allow_html=True)
    st.markdown("<div class='muted'>Escribe una ecuación y presiona el botón. Puedes también calcular la dimensión de una expresión (sin '=') usando la pestaña correspondiente.</div>", unsafe_allow_html=True)
    # custom symbols
    st.markdown("**Símbolos personalizados**", unsafe_allow_html=True)
    if "custom" not in st.session_state:
        st.session_state.custom = {}
    cs1, cs2 = st.columns([1,1])
    with cs1:
        sym_name = st.text_input("Símbolo (ej.: k, c, d)", value="")
    with cs2:
        add_sym = st.button("Añadir/Actualizar símbolo")
    cols = st.columns(len(BASES))
    tmp = {}
    for i,b in enumerate(BASES):
        with cols[i]:
            tmp[b] = st.number_input(b, value=0.0, format="%.2f", key=f"tmp_{b}")
    if add_sym and sym_name.strip():
        st.session_state.custom[sym_name.strip()] = DimVec(tuple(tmp[b] for b in BASES))
        st.success(f"Símbolo '{sym_name.strip()}' agregado/actualizado.")

    # Tabs for equation / expression
    tab1, tab2 = st.tabs(["Verificar ecuación", "Calculadora expresiones"])
    SYMS = make_sym_dim_dict(st.session_state.custom)

    with tab1:
        eq = st.text_input("Ecuación (usa * para multiplicar y ** para potencias):", value="F = m * a")
        if st.button("Analizar ecuación"):
            if not eq or '=' not in eq:
                st.error("La ecuación debe contener '=' (ej. F = m * a).")
            else:
                left_s, right_s = [s.strip() for s in eq.split('=',1)]
                try:
                    left = sympify(left_s)
                    right = sympify(right_s)
                    ev = DimensionalEvaluator(SYMS)
                    dl = ev.eval(left)
                    dr = ev.eval(right)
                    ok = dl.exps == dr.exps
                    st.markdown("<hr>", unsafe_allow_html=True)
                    if ok:
                        st.markdown('<div class="result-ok"><strong>La ecuación es dimensionalmente consistente.</strong></div>', unsafe_allow_html=True)
                    else:
                        st.markdown('<div class="result-bad"><strong>La ecuación NO es dimensionalmente consistente.</strong></div>', unsafe_allow_html=True)
                    st.markdown("<br>", unsafe_allow_html=True)
                    st.markdown("**Lado izquierdo:**")
                    st.code(left_s)
                    st.write(dl.pretty())
                    st.markdown("**Lado derecho:**")
                    st.code(right_s)
                    st.write(dr.pretty())
                except Exception as e:
                    st.error(f"Error al analizar la ecuación: {e}")

    with tab2:
        expr = st.text_input("Expresión (sin '='), ej.: m * v**2", value="m * v**2")
        if st.button("Calcular dimensión de la expresión"):
            try:
                e = sympify(expr)
                ev = DimensionalEvaluator(SYMS)
                d = ev.eval(e)
                st.success("Dimensión calculada:")
                st.code(d.pretty())
            except Exception as e:
                st.error(f"No se pudo calcular la dimensión: {e}")

# Footer with signature and instructions per section
st.markdown("<hr>", unsafe_allow_html=True)
st.markdown("<div><h4 class='section-title'>Notas y guía rápida</h4></div>", unsafe_allow_html=True)
st.markdown("<ul><li>Usa <code>*</code> para multiplicar, <code>**</code> para potencias.</li><li>Funciones como <code>sin()</code>, <code>cos()</code>, <code>sqrt()</code> están permitidas; las trigonométricas y logaritmos requieren argumentos adimensionales.</li><li>En sumas/restas, todos los términos deben tener la misma dimensión.</li></ul>", unsafe_allow_html=True)
st.markdown(f"<div class='footer'>Nycoll Dayana Rivera Reyes — Código: 202512011</div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
