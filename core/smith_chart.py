"""
Carta de Smith — núcleo matemático (sem interface gráfica).

Este módulo complementa ``core/unidade2_calculos.py`` e reaproveita as funções
já existentes (Γ, ROE, rotação ao longo da linha, propagação de impedância).
Tudo aqui é função pura sobre números complexos/NumPy.

Convenções
----------
* Linha sem perdas e Z0 real positivo.
* ``d`` é medido da carga para o gerador, em comprimentos de onda (λ).
* Γ(d) = Γ_L · e^{-j4πd}  (θ(d) = θ0 − 2βd, giro horário).
* Valores normalizados: z = Z/Z0 = r + jx e y = 1/z = g + jb.
* **Posição de um valor lido na grade**: o valor normalizado ``w`` (seja ``z`` ou
  ``y``) é plotado em ``Γ_plot = (w − 1)/(w + 1)``. Assim, o ponto de uma
  admittância ``y`` fica diametralmente oposto ao de ``z`` (Γ_plot(y) = −Γ(z)) e o
  círculo ``g = 1`` coincide com o círculo ``r = 1`` desenhado (carta usada como
  carta de admitâncias).
* Toco **paralelo** propaga ``y``; toco **série** propaga ``z``. Em ambos o objetivo
  é chegar a ``w(d) = 1 + j·v`` e cancelar ``v`` com o toco.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from typing import NamedTuple, Optional

import numpy as np

from core import unidade2_calculos as u2

_EPS = 1e-12

# Valores usados no desenho da grade (conforme especificação da carta).
R_GRADE: tuple[float, ...] = (0.2, 0.5, 1.0, 2.0, 5.0)
X_GRADE: tuple[float, ...] = (0.2, 0.5, 1.0, 2.0, 5.0)

TOPOLOGIAS = ("paralelo", "serie")
TERMINACOES = ("curto", "aberto")


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _validar_z0(z0: float) -> None:
    if not math.isfinite(z0) or z0 <= 0:
        raise ValueError("Z0 deve ser real, finito e positivo.")


def _finito(z: complex) -> bool:
    return math.isfinite(z.real) and math.isfinite(z.imag)


# ---------------------------------------------------------------------------
# 1. Conversões z ↔ Γ ↔ y
# ---------------------------------------------------------------------------

def normalizar(z: complex, z0: float) -> complex:
    """z = Z/Z0 (aplica-se igualmente a admitâncias: y = Y·Z0 via ``y_normalizada``)."""
    _validar_z0(z0)
    return complex(z) / z0


def desnormalizar(zn: complex, z0: float) -> complex:
    """Z = z·Z0."""
    _validar_z0(z0)
    return complex(zn) * z0


def z_para_gamma(z: complex) -> complex:
    """
    Γ = (z − 1)/(z + 1) para impedância (ou qualquer valor) normalizado.

    ``z`` infinito (circuito aberto) devolve Γ = 1. ``z = −1`` é singular.
    """
    z = complex(z)
    if not _finito(z):
        return 1.0 + 0.0j
    den = z + 1.0
    if abs(den) < _EPS:
        raise ValueError("z = −1 produz Γ infinito (fora da carta).")
    return (z - 1.0) / den


def gamma_para_z(gamma: complex) -> complex:
    """z = (1 + Γ)/(1 − Γ). Γ = 1 (aberto) devolve z = ∞ (parte real infinita)."""
    g = complex(gamma)
    den = 1.0 - g
    if abs(den) < _EPS:
        return complex(math.inf, 0.0)
    return (1.0 + g) / den


def inverter(w: complex) -> complex:
    """Inversão z ↔ y (normalizados). 0 ↔ ∞."""
    w = complex(w)
    if not _finito(w):
        return 0.0 + 0.0j
    if abs(w) < _EPS:
        return complex(math.inf, 0.0)
    return 1.0 / w


def z_para_y(z: complex) -> complex:
    """y = 1/z = g + jb."""
    return inverter(z)


def y_para_z(y: complex) -> complex:
    """z = 1/y."""
    return inverter(y)


def gamma_para_y(gamma: complex) -> complex:
    """y = (1 − Γ)/(1 + Γ). Γ = −1 (curto) devolve y = ∞."""
    return inverter(gamma_para_z(gamma))


def y_para_gamma(y: complex) -> complex:
    """Γ = (1 − y)/(1 + y) = −(y − 1)/(y + 1)."""
    return -z_para_gamma(y)


def gamma_plot(w: complex) -> complex:
    """Posição, no plano Γ, do valor ``w`` lido na grade da carta (ver docstring do módulo)."""
    return z_para_gamma(w)


# ---------------------------------------------------------------------------
# 2. Geometria dos círculos da carta
# ---------------------------------------------------------------------------

class Circulo(NamedTuple):
    """Círculo no plano Γ: centro (cx, cy) e raio."""

    cx: float
    cy: float
    raio: float


def circulo_resistencia(r: float) -> Circulo:
    """Círculo de r constante: centro (r/(r+1), 0), raio 1/(r+1)."""
    if r < 0:
        raise ValueError("A resistência normalizada r deve ser ≥ 0.")
    return Circulo(r / (r + 1.0), 0.0, 1.0 / (r + 1.0))


def circulo_reatancia(x: float) -> Circulo:
    """Círculo de x constante: centro (1, 1/x), raio 1/|x| (só a parte dentro de |Γ| ≤ 1 é a carta)."""
    if abs(x) < _EPS:
        raise ValueError("x = 0 corresponde ao eixo real (reta), não a um círculo.")
    return Circulo(1.0, 1.0 / x, 1.0 / abs(x))


def circulo_roe(roe: float) -> Circulo:
    """Círculo de ROE constante: centro na origem, raio (ROE − 1)/(ROE + 1)."""
    if roe < 1.0:
        raise ValueError("A ROE deve ser ≥ 1.")
    return Circulo(0.0, 0.0, (roe - 1.0) / (roe + 1.0))


def pontos_circulo(c: Circulo, n: int = 361) -> np.ndarray:
    """Amostras complexas (Γr + jΓi) de um círculo completo."""
    theta = np.linspace(0.0, 2.0 * math.pi, n)
    return (c.cx + c.raio * np.cos(theta)) + 1j * (c.cy + c.raio * np.sin(theta))


def pontos_arco_reatancia(x: float, n: int = 401) -> np.ndarray:
    """
    Arco de x constante dentro da carta, de r = 0 (borda) até r → ∞ (Γ = 1).

    Parametrização r = u/(1−u), u ∈ [0, 1], que evita infinitos:
    Γ = (2u − 1 + jx(1−u)) / (1 + jx(1−u)).
    """
    if abs(x) < _EPS:
        raise ValueError("x = 0 é o eixo real.")
    u = np.linspace(0.0, 1.0, n)
    k = 1.0 - u
    return (2.0 * u - 1.0 + 1j * x * k) / (1.0 + 1j * x * k)


def pontos_circulo_roe(roe: float, n: int = 361) -> np.ndarray:
    """Amostras do círculo de ROE constante."""
    return pontos_circulo(circulo_roe(roe), n)


# ---------------------------------------------------------------------------
# 3. Deslocamento ao longo da linha e escalas de comprimento de onda
# ---------------------------------------------------------------------------

def gamma_na_distancia(gamma_carga: complex, d_lambda: float) -> complex:
    """Γ(d) = Γ_L e^{−j4πd} (reutiliza ``unidade2_calculos``)."""
    return u2.gamma_ao_longo_da_linha(gamma_carga, d_lambda)


def arco_rotacao(gamma_inicial: complex, d_lambda: float, pontos_por_lambda: int = 720) -> np.ndarray:
    """Pontos do arco de |Γ| constante, girando ``d`` (λ) em direção ao gerador (sentido horário)."""
    n = max(2, int(math.ceil(abs(d_lambda) * pontos_por_lambda)) + 1)
    s = np.linspace(0.0, d_lambda, n)
    return complex(gamma_inicial) * np.exp(-1j * 4.0 * math.pi * s)


def wtg_lambda(gamma: complex) -> float:
    """
    Leitura da escala WTG (comprimentos de onda em direção ao gerador).

    Zero em Γ = −1 (θ = 180°, curto), cresce no sentido horário: aberto (θ = 0) = 0,25.
    """
    g = complex(gamma)
    if abs(g) < _EPS:
        return math.nan
    return ((math.pi - cmath.phase(g)) / (4.0 * math.pi)) % 0.5


def wtl_lambda(gamma: complex) -> float:
    """Leitura da escala WTL (em direção à carga): cresce no sentido anti-horário."""
    g = complex(gamma)
    if abs(g) < _EPS:
        return math.nan
    return ((cmath.phase(g) - math.pi) / (4.0 * math.pi)) % 0.5


def distancia_desde_carga(gamma_carga: complex, gamma: complex) -> float:
    """
    Distância (λ, em [0; 0,5)) que se deve andar da carga em direção ao gerador
    para que a fase de Γ_L passe à fase de ``gamma`` (mesma direção radial).
    """
    gl, g = complex(gamma_carga), complex(gamma)
    if abs(gl) < _EPS or abs(g) < _EPS:
        return math.nan
    return ((cmath.phase(gl) - cmath.phase(g)) / (4.0 * math.pi)) % 0.5


@dataclass(frozen=True)
class PontoSmith:
    """Todas as leituras de um ponto Γ da carta (usado pelo tooltip)."""

    gamma: complex
    z: complex          # normalizada
    y: complex          # normalizada
    modulo: float
    fase_graus: float
    roe: float
    wtg: float
    wtl: float
    d_desde_carga: Optional[float]


def analisar_ponto(gamma: complex, gamma_carga: Optional[complex] = None) -> PontoSmith:
    """
    Leituras de um ponto da carta: (r + jx), (g + jb), |Γ|∠θ, ROE, escalas de λ e,
    se ``gamma_carga`` for dado, a distância da carga até a fase do ponto.
    """
    g = complex(gamma)
    z = gamma_para_z(g)
    y = inverter(z)
    mod = abs(g)
    fase = math.degrees(cmath.phase(g)) if mod > _EPS else 0.0
    d = None
    if gamma_carga is not None:
        d = distancia_desde_carga(gamma_carga, g)
    return PontoSmith(g, z, y, mod, fase, u2.roe(g), wtg_lambda(g), wtl_lambda(g), d)


@dataclass(frozen=True)
class EstadoCarga:
    """Carga, ROE e ponto de operação a uma distância d da carga."""

    z0: float
    zl: complex
    zl_n: complex
    yl_n: complex
    gamma_l: complex
    roe: float
    perda_retorno_db: float
    d_lambda: float
    gamma_d: complex
    z_d_n: complex
    y_d_n: complex


def estado_carga(zl: complex, z0: float, d_lambda: float = 0.0) -> EstadoCarga:
    """Normaliza a carga e calcula Γ_L, ROE e o ponto z(d), y(d) a ``d`` λ da carga."""
    _validar_z0(z0)
    gl = u2.coeficiente_reflexao(zl, z0)
    gd = gamma_na_distancia(gl, d_lambda)
    zd = gamma_para_z(gd)
    zl_n = normalizar(zl, z0)
    return EstadoCarga(
        z0=z0, zl=complex(zl), zl_n=zl_n, yl_n=inverter(zl_n), gamma_l=gl,
        roe=u2.roe(gl), perda_retorno_db=u2.perda_retorno_db(gl),
        d_lambda=d_lambda, gamma_d=gd, z_d_n=zd, y_d_n=inverter(zd),
    )


# ---------------------------------------------------------------------------
# 4. Casamento por toco simples (série/paralelo; curto/aberto)
# ---------------------------------------------------------------------------

def _normalizar_topologia(topologia: str) -> str:
    t = topologia.strip().lower().replace("é", "e")
    if t.startswith(("par", "shunt")):
        return "paralelo"
    if t.startswith(("ser", "series")):
        return "serie"
    raise ValueError("Topologia deve ser 'paralelo' ou 'serie'.")


def _normalizar_terminacao(terminacao: str) -> str:
    t = terminacao.strip().lower()
    if t.startswith(("curto", "short")):
        return "curto"
    if t.startswith(("aberto", "circuito aberto", "open")):
        return "aberto"
    raise ValueError("Terminação do toco deve ser 'curto' ou 'aberto'.")


def _tipo_tan(topologia: str, terminacao: str) -> bool:
    """
    Toco "tipo tangente" (imitância j·tan βl): paralelo aberto (y) e série curto (z).
    Os demais (paralelo curto, série aberto) são "tipo cotangente" (−j·cot βl).
    """
    return (topologia, terminacao) in (("paralelo", "aberto"), ("serie", "curto"))


def imitancia_toco(l_lambda: float, topologia: str, terminacao: str) -> complex:
    """
    Imitância normalizada vista na entrada de um toco de comprimento ``l`` (λ):
    admitância (paralelo) ou impedância (série).

        j·tan(βl)   — paralelo aberto / série em curto
        −j·cot(βl)  — paralelo em curto / série aberto
    """
    top, term = _normalizar_topologia(topologia), _normalizar_terminacao(terminacao)
    beta_l = 2.0 * math.pi * l_lambda
    if _tipo_tan(top, term):
        return 1j * math.tan(beta_l)
    s = math.sin(beta_l)
    if abs(s) < _EPS:
        return complex(math.inf, 0.0)
    return -1j * math.cos(beta_l) / s


def comprimento_toco(valor: float, topologia: str, terminacao: str) -> float:
    """
    Menor comprimento de toco (λ, em [0; 0,5)) cuja imitância de entrada é ``j·valor``
    (susceptância normalizada no paralelo, reatância normalizada na série).
    """
    top, term = _normalizar_topologia(topologia), _normalizar_terminacao(terminacao)
    if _tipo_tan(top, term):
        ang = math.atan(valor) % math.pi            # tan βl = valor
    else:
        ang = math.atan2(1.0, -valor)               # cot βl = −valor, βl ∈ (0, π)
    return ang / (2.0 * math.pi)


@dataclass(frozen=True)
class SolucaoToco:
    """
    Uma solução de casamento por toco simples.

    Atributos:
        indice: 1 ou 2 (ordenadas por d crescente).
        topologia / terminacao: configuração do toco.
        t: tan(βd) usado na solução (∞ quando d = λ/4).
        d_lambda: distância carga → toco (λ).
        l_lambda: comprimento do toco (λ).
        zl_n: impedância normalizada da carga.
        w_carga: grandeza propagada (y_L no paralelo; z_L na série).
        w_juncao: w(d) = 1 + j·v na posição do toco.
        valor_toco: imitância normalizada do toco = −v (b_s no paralelo, x_s na série).
    """

    indice: int
    topologia: str
    terminacao: str
    t: float
    d_lambda: float
    l_lambda: float
    zl_n: complex
    w_carga: complex
    w_juncao: complex
    valor_toco: float


def _d_de_t(t: float) -> float:
    if math.isinf(t):
        return 0.25
    ang = math.atan(t)
    if ang < 0:
        ang += math.pi
    return ang / (2.0 * math.pi)


def resolver_toco_simples(zl: complex, z0: float, topologia: str = "paralelo",
                          terminacao: str = "curto") -> list[SolucaoToco]:
    """
    Casamento por toco simples em forma fechada.

    Com ``w`` = y_L (paralelo) ou z_L (série), ``w = u + jv`` e ``t = tan βd``,
    impor ``Re{w(d)} = 1`` com ``w(d) = (w + jt)/(1 + jwt)`` leva a

        (u² + v² − u)·t² − 2v·t + (1 − u) = 0,
        t = [v ± √(u((1−u)² + v²))] / (u² + v² − u).

    (Equivale às fórmulas clássicas de Pozar, eqs. 5.4–5.9, reescritas na grandeza
    propagada.) O toco então fornece ``−Im{w(d)}``.

    Entrada:
        zl: impedância da carga (Ω). Parte real deve ser > 0.
        z0: impedância característica (Ω).
        topologia: "paralelo" ou "serie".
        terminacao: "curto" ou "aberto".
    Saída:
        Lista com as duas soluções (uma só se a carga já está casada), por d crescente.
    Levanta:
        ValueError para Z0 inválido, carga reativa pura/curto ou parâmetros inválidos.
    """
    _validar_z0(z0)
    top, term = _normalizar_topologia(topologia), _normalizar_terminacao(terminacao)
    zl = complex(zl)
    if not _finito(zl):
        raise ValueError("ZL deve ser finita para o casamento por toco.")
    zn = zl / z0
    if zn.real <= _EPS:
        raise ValueError(
            "A parte real de ZL deve ser positiva: carga puramente reativa ou em curto "
            "reflete toda a potência (|Γ| = 1) e não pode ser casada por toco."
        )
    w = inverter(zn) if top == "paralelo" else zn
    u, v = w.real, w.imag

    # Carga já casada: nenhum toco necessário.
    if abs(w - 1.0) < 1e-12:
        return [SolucaoToco(1, top, term, 0.0, 0.0, 0.0, zn, w, 1.0 + 0.0j, 0.0)]

    a = u * u + v * v - u
    c = 1.0 - u
    raiz = math.sqrt(max(u * ((1.0 - u) ** 2 + v * v), 0.0))
    # Forma numericamente estável: t1 = q/a e t2 = c/q (produto das raízes = c/a).
    q = v + (raiz if v >= 0 else -raiz)
    t1 = q / a if abs(a) > 0 else math.inf
    t2 = c / q if abs(q) > 0 else math.inf
    ts = sorted(((_d_de_t(t), t) for t in (t1, t2)), key=lambda p: p[0])

    solucoes: list[SolucaoToco] = []
    for i, (d, t) in enumerate(ts, 1):
        if math.isinf(t):
            wd = inverter(w)
        else:
            wd = (w + 1j * t) / (1.0 + 1j * w * t)
        valor = -wd.imag
        l = comprimento_toco(valor, top, term)
        solucoes.append(SolucaoToco(i, top, term, t, d, l, zn, w, complex(1.0, wd.imag), valor))
    return solucoes


def gamma_apos_toco(sol: SolucaoToco) -> complex:
    """
    Verificação física independente: propaga ``w_carga`` por ``d`` (fórmula da linha
    de ``unidade2_calculos``), soma a imitância do toco de comprimento ``l`` e devolve o
    coeficiente de reflexão resultante (deve ser ≈ 0).
    """
    wd = u2.impedancia_ao_longo_da_linha(sol.w_carga, 1.0, sol.d_lambda)
    ws = imitancia_toco(sol.l_lambda, sol.topologia, sol.terminacao)
    if not _finito(ws):
        # Toco em curto na entrada (paralelo) ou aberto (série) de comprimento nulo.
        return -1.0 + 0.0j if sol.topologia == "paralelo" else 1.0 + 0.0j
    total = wd + ws
    if sol.topologia == "paralelo":
        return y_para_gamma(total)
    return z_para_gamma(total)


@dataclass(frozen=True)
class TrajetoriaToco:
    """
    Trajetória (no plano Γ_plot) de uma solução de casamento.

    Atributos:
        linha: arco de |Γ| constante da carga (y_L ou z_L) até a junção, sentido horário.
        toco: arco sobre o círculo g = 1 (ou r = 1) da junção até o centro.
        arco_terminacao: arco periférico (|Γ| = 1) que representa o comprimento do toco,
            da terminação (curto/aberto) até a imitância de entrada do toco.
        p_carga_z: posição de z_L.
        p_carga_w: posição da grandeza propagada inicial (y_L no paralelo; = z_L na série).
        p_juncao: posição de w(d) = 1 + jv.
        p_toco_in: posição da imitância de entrada do toco (j·valor_toco).
        p_centro: origem (casado).
    """

    linha: np.ndarray
    toco: np.ndarray
    arco_terminacao: np.ndarray
    p_carga_z: complex
    p_carga_w: complex
    p_juncao: complex
    p_toco_in: complex
    p_centro: complex = 0.0 + 0.0j


def trajetoria_toco(sol: SolucaoToco, n_toco: int = 121) -> TrajetoriaToco:
    """
    Constrói os arcos da solução: rotação em direção ao gerador (θ(d) = θ0 − 2βd) ao
    longo do círculo de ROE constante e deslocamento do toco ao longo de g = 1 até Γ = 0.
    """
    g_w0 = gamma_plot(sol.w_carga)
    linha = arco_rotacao(g_w0, sol.d_lambda)
    v = sol.w_juncao.imag
    s = np.linspace(0.0, 1.0, n_toco)
    wv = 1.0 + 1j * v * (1.0 - s)          # 1 + jv → 1 + j0 sobre g = 1
    toco = (wv - 1.0) / (wv + 1.0)
    g_ini = (-1.0 + 0.0j) if _tipo_tan(sol.topologia, sol.terminacao) else (1.0 + 0.0j)
    arco_term = arco_rotacao(g_ini, sol.l_lambda)
    return TrajetoriaToco(
        linha=linha, toco=toco, arco_terminacao=arco_term,
        p_carga_z=gamma_plot(sol.zl_n), p_carga_w=g_w0,
        p_juncao=gamma_plot(sol.w_juncao),
        p_toco_in=gamma_plot(1j * sol.valor_toco),
    )
