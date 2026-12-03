"""
Unidade 3 — Guias de Onda, Cavidades Ressonantes e Fibras Ópticas.

Matemática pura, sem interface gráfica. Cada fórmula é uma função isolada;
funções de alto nível apenas encadeiam as menores.

Convenções (iguais às das Unidades 1 e 2):

* Fasores com convenção de engenharia ``e^{+jωt}``; propagação em ``+z`` como
  ``e^{-jβz}``. Amplitudes são de PICO.
* Guia retangular: seção ``a × b`` (``a`` ≥ ``b``), eixo ``x`` ao longo de ``a``,
  ``y`` ao longo de ``b``, propagação em ``z``.
* Guia circular: raio ``a``, coordenadas ``(ρ, φ, z)``.
* Todas as grandezas de entrada em unidades SI (m, Hz, S/m), salvo indicação.
* Meio interno do guia: dielétrico sem perdas de ``εr``, ``μr`` (perdas
  tratadas à parte por ``tan_delta``).

Reutiliza constantes e ``resistencia_superficial`` da Unidade 1 e as
conversões Np ⇔ dB de ``core/utils_complexos.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

import numpy as np

from core.unidade1_calculos import C0, ETA0, resistencia_superficial
from core.utils_complexos import np_por_m_para_db_por_m

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

# Primeira raiz de J0: define o limite monomodo da fibra degrau (V < 2.4048).
V_CORTE_MONOMODO: float = 2.404825557695773

# Rigidez dielétrica do ar seco (V/m), usada na potência máxima de ruptura.
E_RUPTURA_AR: float = 3.0e6

# Tolerância relativa para considerar f = fc (modo "no corte").
_TOL_CORTE: float = 1e-9


# ---------------------------------------------------------------------------
# Validações
# ---------------------------------------------------------------------------

def _positivo(nome: str, valor: float) -> None:
    """Garante valor estritamente positivo."""
    if not valor > 0:
        raise ValueError(f"'{nome}' deve ser maior que zero (recebido {valor}).")


def _nao_negativo(nome: str, valor: float) -> None:
    """Garante valor maior ou igual a zero."""
    if valor < 0:
        raise ValueError(f"'{nome}' não pode ser negativo (recebido {valor}).")


def _inteiro_nao_negativo(nome: str, valor: int) -> None:
    """Garante índice de modo inteiro e não negativo."""
    if int(valor) != valor or valor < 0:
        raise ValueError(f"O índice '{nome}' deve ser um inteiro não negativo (recebido {valor}).")


def _tipo_modo(tipo: str) -> str:
    """Normaliza 'TE'/'TM' (aceita minúsculas)."""
    t = str(tipo).strip().upper()
    if t not in ("TE", "TM"):
        raise ValueError(f"Tipo de modo inválido: '{tipo}'. Use 'TE' ou 'TM'.")
    return t


# ---------------------------------------------------------------------------
# Meio e grandezas básicas
# ---------------------------------------------------------------------------

def velocidade_no_meio(eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Velocidade de propagação da onda plana no meio: v = c / √(μr·εr)  (m/s).

    Entradas: eps_r, mu_r (permissividade e permeabilidade relativas).
    """
    _positivo("εr", eps_r)
    _positivo("μr", mu_r)
    return C0 / math.sqrt(eps_r * mu_r)


def impedancia_intrinseca(eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Impedância intrínseca do dielétrico: η = η0·√(μr/εr)  (Ω)."""
    _positivo("εr", eps_r)
    _positivo("μr", mu_r)
    return ETA0 * math.sqrt(mu_r / eps_r)


def numero_onda(f_hz: float, eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Número de onda do meio: k = ω/v = 2πf/v  (rad/m)."""
    _positivo("frequência f", f_hz)
    return 2.0 * math.pi * f_hz / velocidade_no_meio(eps_r, mu_r)


# ---------------------------------------------------------------------------
# Guias padrão da indústria (EIA) — dimensões internas
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GuiaPadrao:
    """
    Guia retangular padrão.

    Atributos:
        nome: designação EIA (ex.: "WR-90").
        a_mm, b_mm: dimensões internas em milímetros.
        f_min_ghz, f_max_ghz: faixa recomendada de operação monomodo (TE10).
    """

    nome: str
    a_mm: float
    b_mm: float
    f_min_ghz: float
    f_max_ghz: float

    @property
    def a(self) -> float:
        """Dimensão maior a (m)."""
        return self.a_mm * 1e-3

    @property
    def b(self) -> float:
        """Dimensão menor b (m)."""
        return self.b_mm * 1e-3


_IN = 25.4  # mm por polegada

GUIAS_PADRAO: dict[str, GuiaPadrao] = {
    g.nome: g
    for g in (
        GuiaPadrao("WR-430", 4.300 * _IN, 2.150 * _IN, 1.70, 2.60),
        GuiaPadrao("WR-340", 3.400 * _IN, 1.700 * _IN, 2.20, 3.30),
        GuiaPadrao("WR-284", 2.840 * _IN, 1.340 * _IN, 2.60, 3.95),
        GuiaPadrao("WR-229", 2.290 * _IN, 1.145 * _IN, 3.30, 4.90),
        GuiaPadrao("WR-187", 1.872 * _IN, 0.872 * _IN, 3.95, 5.85),
        GuiaPadrao("WR-159", 1.590 * _IN, 0.795 * _IN, 4.90, 7.05),
        GuiaPadrao("WR-137", 1.372 * _IN, 0.622 * _IN, 5.85, 8.20),
        GuiaPadrao("WR-112", 1.122 * _IN, 0.497 * _IN, 7.05, 10.00),
        GuiaPadrao("WR-90", 0.900 * _IN, 0.400 * _IN, 8.20, 12.40),
        GuiaPadrao("WR-75", 0.750 * _IN, 0.375 * _IN, 10.00, 15.00),
        GuiaPadrao("WR-62", 0.622 * _IN, 0.311 * _IN, 12.40, 18.00),
        GuiaPadrao("WR-51", 0.510 * _IN, 0.255 * _IN, 15.00, 22.00),
        GuiaPadrao("WR-42", 0.420 * _IN, 0.170 * _IN, 18.00, 26.50),
        GuiaPadrao("WR-34", 0.340 * _IN, 0.170 * _IN, 22.00, 33.00),
        GuiaPadrao("WR-28", 0.280 * _IN, 0.140 * _IN, 26.50, 40.00),
    )
}


def obter_guia_padrao(nome: str) -> GuiaPadrao:
    """
    Busca um guia padrão pela designação (ex.: "WR-90", "wr90" ou "WR 90").

    Levanta ValueError se a designação não existir na tabela.
    """
    chave = str(nome).strip().upper().replace(" ", "-")
    if chave.startswith("WR") and not chave.startswith("WR-"):
        chave = "WR-" + chave[2:]
    if chave not in GUIAS_PADRAO:
        raise ValueError(f"Guia padrão '{nome}' não encontrado. "
                         f"Disponíveis: {', '.join(GUIAS_PADRAO)}.")
    return GUIAS_PADRAO[chave]


# ---------------------------------------------------------------------------
# Guia retangular — Helmholtz, frequência de corte e modos
# ---------------------------------------------------------------------------

def _validar_guia_retangular(a: float, b: float) -> None:
    _positivo("dimensão a", a)
    _positivo("dimensão b", b)


def validar_modo_retangular(tipo: str, m: int, n: int) -> str:
    """
    Verifica se TE_mn / TM_mn existe num guia retangular e devolve o tipo normalizado.

    Regras (resultado da equação de Helmholtz com condições de contorno):
        * TE_mn: m, n ≥ 0, mas não ambos nulos;
        * TM_mn: m, n ≥ 1.
    """
    t = _tipo_modo(tipo)
    _inteiro_nao_negativo("m", m)
    _inteiro_nao_negativo("n", n)
    if t == "TE" and m == 0 and n == 0:
        raise ValueError("TE00 não existe: m e n não podem ser ambos nulos para modos TE.")
    if t == "TM" and (m == 0 or n == 0):
        raise ValueError(f"TM{m}{n} não existe: modos TM exigem m ≥ 1 e n ≥ 1.")
    return t


def kc_retangular(m: int, n: int, a: float, b: float) -> float:
    """
    Número de onda de corte kc de um guia retangular (rad/m).

    Da separação de variáveis em ∇t²Φ + kc²Φ = 0 com Φ = X(x)Y(y):
        kc² = (mπ/a)² + (nπ/b)².
    """
    _validar_guia_retangular(a, b)
    return math.hypot(m * math.pi / a, n * math.pi / b)


def frequencia_corte_retangular(tipo: str, m: int, n: int, a: float, b: float,
                                eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Frequência de corte do modo TE_mn ou TM_mn (Hz):

        fc = (v/2)·√((m/a)² + (n/b)²),   v = c/√(μr·εr).
    """
    validar_modo_retangular(tipo, m, n)
    _validar_guia_retangular(a, b)
    v = velocidade_no_meio(eps_r, mu_r)
    return (v / 2.0) * math.hypot(m / a, n / b)


def listar_modos_retangular(a: float, b: float, eps_r: float = 1.0, mu_r: float = 1.0,
                            indice_max: int = 4) -> list[tuple[str, float]]:
    """
    Lista os modos TE_mn e TM_mn (m, n ≤ ``indice_max``) por frequência de corte crescente.

    Saída: lista de ``(nome, fc_hz)``, p. ex. ``("TE10", 6.557e9)``.
    """
    _validar_guia_retangular(a, b)
    modos: list[tuple[str, float]] = []
    for m in range(indice_max + 1):
        for n in range(indice_max + 1):
            for tipo in ("TE", "TM"):
                try:
                    validar_modo_retangular(tipo, m, n)
                except ValueError:
                    continue
                modos.append((f"{tipo}{m}{n}",
                              frequencia_corte_retangular(tipo, m, n, a, b, eps_r, mu_r)))
    modos.sort(key=lambda par: (par[1], par[0]))
    return modos


def listar_primeiros_modos_retangular(a: float, b: float, eps_r: float = 1.0, mu_r: float = 1.0,
                                      quantidade: int = 8,
                                      indice_limite: int = 512) -> list[tuple[str, float]]:
    """
    Os ``quantidade`` modos de menor frequência de corte, sem truncar em um índice fixo.

    O índice máximo cresce até que nenhum modo fora da faixa pesquisada possa ter fc
    menor que o último modo devolvido (os candidatos mais baixos fora da faixa são
    TE_{idx+1,0} e TE_{0,idx+1}). Em guias muito achatados (a ≫ b) isso inclui
    TE50, TE60... antes de TE01, o que uma lista com m, n ≤ 4 omitiria.
    """
    _validar_guia_retangular(a, b)
    idx = max(4, quantidade)
    while True:
        modos = listar_modos_retangular(a, b, eps_r, mu_r, idx)
        fora = min(frequencia_corte_retangular("TE", idx + 1, 0, a, b, eps_r, mu_r),
                   frequencia_corte_retangular("TE", 0, idx + 1, a, b, eps_r, mu_r))
        if (len(modos) >= quantidade and modos[quantidade - 1][1] < fora) or idx >= indice_limite:
            return modos[:quantidade]
        idx = min(idx * 2, indice_limite)


def classificar_propagacao(f_hz: float, fc_hz: float) -> str:
    """
    Classifica o regime do modo:

        * ``"Evanescente"`` se f < fc;
        * ``"Corte"``      se f = fc (tolerância relativa de 1e-9);
        * ``"Propagante"``  se f > fc.
    """
    _positivo("frequência f", f_hz)
    _positivo("frequência de corte fc", fc_hz)
    if math.isclose(f_hz, fc_hz, rel_tol=_TOL_CORTE):
        return "Corte"
    return "Evanescente" if f_hz < fc_hz else "Propagante"


def modos_propagantes_retangular(f_hz: float, a: float, b: float, eps_r: float = 1.0,
                                 mu_r: float = 1.0, indice_max: int = 8) -> list[str]:
    """
    Nomes dos modos com fc < f (propagantes) num guia retangular.

    ``indice_max`` é só o mínimo pesquisado: o índice é ampliado até cobrir todo modo
    cuja fc possa ficar abaixo de f (m < 2·a·f/v e n < 2·b·f/v), limitado a 200.
    """
    _positivo("frequência f", f_hz)
    v = velocidade_no_meio(eps_r, mu_r)
    necessario = int(math.ceil(2.0 * max(a, b) * f_hz / v)) + 1
    indice_max = min(max(indice_max, necessario), 200)
    return [nome for nome, fc in listar_modos_retangular(a, b, eps_r, mu_r, indice_max)
            if fc < f_hz and not math.isclose(fc, f_hz, rel_tol=_TOL_CORTE)]


@dataclass(frozen=True)
class ResultadoModo:
    """
    Parâmetros de propagação de um modo TE/TM (guia retangular ou circular).

    Campos:
        tipo: "TE" ou "TM"; fc, f: frequências de corte e de operação (Hz).
        estado: "Propagante", "Corte" ou "Evanescente".
        k: número de onda do meio (rad/m).
        beta: constante de fase (rad/m); 0 se não propagante.
        alpha: atenuação evanescente (Np/m); 0 se propagante.
        lambda_0: comprimento de onda no meio ilimitado v/f (m).
        lambda_g: comprimento de onda no guia 2π/β (m); inf se não propagante.
        v_fase, v_grupo: velocidades de fase e de grupo (m/s).
        z_onda: impedância de onda do modo (Ω); imaginária pura se evanescente.
        eta: impedância intrínseca do meio (Ω).
    """

    tipo: str
    fc: float
    f: float
    estado: str
    k: float
    beta: float
    alpha: float
    lambda_0: float
    lambda_g: float
    v_fase: float
    v_grupo: float
    z_onda: complex
    eta: float


def analisar_modo(tipo: str, f_hz: float, fc_hz: float,
                  eps_r: float = 1.0, mu_r: float = 1.0) -> ResultadoModo:
    """
    Calcula β, λg, vf, vg e Z_TE/Z_TM de um modo cuja frequência de corte é ``fc_hz``.

    Para f > fc, com s = √(1 − (fc/f)²):
        β = k·s,  λg = λ/s,  vf = v/s,  vg = v·s,  vf·vg = v²,
        Z_TE = η/s,  Z_TM = η·s.
    Para f < fc a onda é evanescente: α = k·√((fc/f)² − 1) e as
    impedâncias são reativas (Z_TE = +jη/√(…), Z_TM = −jη·√(…)).
    No corte: β = 0, vf → ∞, vg = 0, Z_TE → ∞ e Z_TM = 0.
    """
    t = _tipo_modo(tipo)
    estado = classificar_propagacao(f_hz, fc_hz)
    v = velocidade_no_meio(eps_r, mu_r)
    k = 2.0 * math.pi * f_hz / v
    eta = impedancia_intrinseca(eps_r, mu_r)
    lambda_0 = v / f_hz
    razao2 = (fc_hz / f_hz) ** 2

    if estado == "Propagante":
        s = math.sqrt(1.0 - razao2)
        z = complex(eta / s) if t == "TE" else complex(eta * s)
        return ResultadoModo(t, fc_hz, f_hz, estado, k, k * s, 0.0, lambda_0,
                             lambda_0 / s, v / s, v * s, z, eta)
    if estado == "Corte":
        z = complex(math.inf) if t == "TE" else 0j
        return ResultadoModo(t, fc_hz, f_hz, estado, k, 0.0, 0.0, lambda_0,
                             math.inf, math.inf, 0.0, z, eta)
    r = math.sqrt(razao2 - 1.0)
    z = complex(0.0, eta / r) if t == "TE" else complex(0.0, -eta * r)
    return ResultadoModo(t, fc_hz, f_hz, estado, k, 0.0, k * r, lambda_0,
                         math.inf, math.nan, math.nan, z, eta)


def impedancia_onda(tipo: str, f_hz: float, fc_hz: float,
                    eps_r: float = 1.0, mu_r: float = 1.0) -> complex:
    """Impedância de onda Z_TE ou Z_TM do modo (Ω). Atalho para ``analisar_modo``."""
    return analisar_modo(tipo, f_hz, fc_hz, eps_r, mu_r).z_onda


# ---------------------------------------------------------------------------
# Guia retangular — campos transversais
# ---------------------------------------------------------------------------

def _beta_complexo(f_hz: float, fc_hz: float, eps_r: float, mu_r: float) -> complex:
    """β com ramo físico: real positivo se propagante; −jα se evanescente (e^{-jβz} decai)."""
    k = numero_onda(f_hz, eps_r, mu_r)
    kc = 2.0 * math.pi * fc_hz / velocidade_no_meio(eps_r, mu_r)
    radicando = k * k - kc * kc
    if radicando >= 0:
        return complex(math.sqrt(radicando), 0.0)
    return complex(0.0, -math.sqrt(-radicando))


def campos_retangular(tipo: str, m: int, n: int, a: float, b: float, f_hz: float,
                      x, y, amplitude: float = 1.0,
                      eps_r: float = 1.0, mu_r: float = 1.0) -> dict[str, np.ndarray]:
    """
    Campos do modo TE_mn / TM_mn em z = 0 (fasores), obtidos da equação de Helmholtz.

    Solução com Hz (TE) ou Ez (TM) ∝ produto de senos/cossenos; as componentes
    transversais seguem de Hz ou Ez por
        Et = (−jβ ∇t Ez − jωμ ẑ×∇t Hz)/kc²  e  Ht = (−jβ ∇t Hz + jωε ẑ×∇t Ez)/kc².

    TE_mn (``amplitude`` = H0, A/m):
        Hz = H0 cos(mπx/a) cos(nπy/b)
        Ex = (jωμ/kc²)(nπ/b) H0 cos(mπx/a) sin(nπy/b)
        Ey = −(jωμ/kc²)(mπ/a) H0 sin(mπx/a) cos(nπy/b)
        Hx = (jβ/kc²)(mπ/a) H0 sin(mπx/a) cos(nπy/b)
        Hy = (jβ/kc²)(nπ/b) H0 cos(mπx/a) sin(nπy/b)
    TM_mn (``amplitude`` = E0, V/m):
        Ez = E0 sin(mπx/a) sin(nπy/b)
        Ex = −(jβ/kc²)(mπ/a) E0 cos(mπx/a) sin(nπy/b)
        Ey = −(jβ/kc²)(nπ/b) E0 sin(mπx/a) cos(nπy/b)
        Hx = (jωε/kc²)(nπ/b) E0 sin(mπx/a) cos(nπy/b)
        Hy = −(jωε/kc²)(mπ/a) E0 cos(mπx/a) sin(nπy/b)

    Entradas: x, y escalares ou arrays (m), mesma forma/broadcast.
    Saída: dicionário com 'Ex','Ey','Hx','Hy' e 'Hz' (TE) ou 'Ez' (TM).
    """
    t = validar_modo_retangular(tipo, m, n)
    _validar_guia_retangular(a, b)
    v = velocidade_no_meio(eps_r, mu_r)
    mu = mu_r * 4e-7 * math.pi
    eps = eps_r * 8.8541878128e-12
    omega = 2.0 * math.pi * f_hz
    kc = kc_retangular(m, n, a, b)
    beta = _beta_complexo(f_hz, kc * v / (2.0 * math.pi), eps_r, mu_r)
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    kx, ky = m * math.pi / a, n * math.pi / b
    cx, sx = np.cos(kx * x), np.sin(kx * x)
    cy, sy = np.cos(ky * y), np.sin(ky * y)
    kc2 = kc * kc
    A = amplitude
    if t == "TE":
        return {
            "Hz": A * cx * cy + 0j,
            "Ex": (1j * omega * mu / kc2) * ky * A * cx * sy,
            "Ey": -(1j * omega * mu / kc2) * kx * A * sx * cy,
            "Hx": (1j * beta / kc2) * kx * A * sx * cy,
            "Hy": (1j * beta / kc2) * ky * A * cx * sy,
        }
    return {
        "Ez": A * sx * sy + 0j,
        "Ex": -(1j * beta / kc2) * kx * A * cx * sy,
        "Ey": -(1j * beta / kc2) * ky * A * sx * cy,
        "Hx": (1j * omega * eps / kc2) * ky * A * sx * cy,
        "Hy": -(1j * omega * eps / kc2) * kx * A * cx * sy,
    }


def campo_ey_te10(x, a: float, E0: float = 1.0):
    """Perfil transversal do modo dominante: Ey(x) = E0·sin(πx/a), uniforme em y."""
    _positivo("dimensão a", a)
    return E0 * np.sin(math.pi * np.asarray(x, dtype=float) / a)


def campo_ey_te10_xy(x, y, a: float, E0: float = 1.0) -> np.ndarray:
    """Grade 2D de Ey(x, y) do TE10 (``x`` e ``y`` vetores); formato (len(y), len(x))."""
    perfil = campo_ey_te10(x, a, E0)
    return np.tile(perfil, (len(np.atleast_1d(y)), 1))


# ---------------------------------------------------------------------------
# Modo dominante TE10 — potência, ruptura e perdas
# ---------------------------------------------------------------------------

def _res_te10(f_hz: float, a: float, b: float, eps_r: float, mu_r: float) -> ResultadoModo:
    fc = frequencia_corte_retangular("TE", 1, 0, a, b, eps_r, mu_r)
    return analisar_modo("TE", f_hz, fc, eps_r, mu_r)


def potencia_te10(E0: float, a: float, b: float, f_hz: float,
                  eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Potência média transmitida pelo TE10 em função da amplitude de pico E0 (W).

    Com Ey = E0 sin(πx/a) e Hx = −Ey/Z_TE:
        P = ½ ∫∫ |Ey|²/Z_TE dx dy = E0²·a·b / (4·Z_TE10).
    """
    _validar_guia_retangular(a, b)
    r = _res_te10(f_hz, a, b, eps_r, mu_r)
    if r.estado != "Propagante":
        raise ValueError(f"O modo TE10 está em regime '{r.estado}' em f = {f_hz:g} Hz "
                         f"(fc = {r.fc:g} Hz): não transporta potência média.")
    return E0 ** 2 * a * b / (4.0 * r.z_onda.real)


def amplitude_e0_te10(P_w: float, a: float, b: float, f_hz: float,
                      eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Amplitude de pico E0 (V/m) necessária para transmitir a potência ``P_w`` no TE10:

        E0 = √(4·Z_TE10·P / (a·b)).
    """
    _nao_negativo("potência P", P_w)
    _validar_guia_retangular(a, b)
    r = _res_te10(f_hz, a, b, eps_r, mu_r)
    if r.estado != "Propagante":
        raise ValueError(f"O modo TE10 está em regime '{r.estado}' em f = {f_hz:g} Hz "
                         f"(fc = {r.fc:g} Hz): não transporta potência média.")
    return math.sqrt(4.0 * r.z_onda.real * P_w / (a * b))


def potencia_maxima_te10(a: float, b: float, f_hz: float, eps_r: float = 1.0,
                         mu_r: float = 1.0, e_ruptura: float = E_RUPTURA_AR) -> float:
    """Potência máxima antes da ruptura dielétrica: P = potencia_te10(E0 = E_ruptura)."""
    _positivo("campo de ruptura", e_ruptura)
    return potencia_te10(e_ruptura, a, b, f_hz, eps_r, mu_r)


def atenuacao_condutor_retangular(tipo: str, m: int, n: int, f_hz: float,
                                   a: float, b: float, sigma_c: float,
                                   eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Atenuação condutora para qualquer modo TE/TM retangular propagante (Np/m)."""
    _validar_guia_retangular(a, b)
    _positivo("condutividade σ das paredes", sigma_c)
    tipo = validar_modo_retangular(tipo, m, n)
    fc = frequencia_corte_retangular(tipo, m, n, a, b, eps_r, mu_r)
    r = analisar_modo(tipo, f_hz, fc, eps_r, mu_r)
    if r.estado != "Propagante":
        raise ValueError(f"αc só é definida para modo propagante ({tipo}{m}{n} está '{r.estado}').")

    kx, ky = m * math.pi / a, n * math.pi / b
    kc2 = kx ** 2 + ky ** 2

    def integral_cos2(length: float, indice: int) -> float:
        return length if indice == 0 else length / 2.0

    def integral_sin2(length: float, indice: int) -> float:
        return 0.0 if indice == 0 else length / 2.0

    if tipo == "TE":
        # Use Hz amplitude 1; it cancels in the ratio of wall loss to power.
        h_beta = r.beta / kc2
        integral_parede_x = 2.0 * (
            integral_cos2(b, n) + (h_beta * ky) ** 2 * integral_sin2(b, n)
        )
        integral_parede_y = 2.0 * (
            integral_cos2(a, m) + (h_beta * kx) ** 2 * integral_sin2(a, m)
        )
        e_coef = r.k * r.eta / kc2
        integral_e2 = e_coef ** 2 * (
            ky ** 2 * integral_cos2(a, m) * integral_sin2(b, n)
            + kx ** 2 * integral_sin2(a, m) * integral_cos2(b, n)
        )
        potencia = integral_e2 / (2.0 * r.z_onda.real)
        integral_superficie = integral_parede_x + integral_parede_y
    else:
        # Use Ez amplitude 1; it cancels in the ratio of wall loss to power.
        h_coef = r.k / (r.eta * kc2)
        integral_parede_x = 2.0 * h_coef ** 2 * kx ** 2 * integral_sin2(b, n)
        integral_parede_y = 2.0 * h_coef ** 2 * ky ** 2 * integral_sin2(a, m)
        integral_h2 = h_coef ** 2 * (
            ky ** 2 * integral_sin2(a, m) * integral_cos2(b, n)
            + kx ** 2 * integral_cos2(a, m) * integral_sin2(b, n)
        )
        potencia = r.z_onda.real * integral_h2 / 2.0
        integral_superficie = integral_parede_x + integral_parede_y

    rs = resistencia_superficial(f_hz, sigma_c, 1.0)
    return rs * integral_superficie / (4.0 * potencia)


def atenuacao_condutor_te10(f_hz: float, a: float, b: float, sigma_c: float,
                            eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Compatibilidade: atenuação condutora do modo dominante TE10 (Np/m)."""
    return atenuacao_condutor_retangular("TE", 1, 0, f_hz, a, b, sigma_c, eps_r, mu_r)


def atenuacao_dieletrico(f_hz: float, fc_hz: float, tan_delta: float,
                         eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Atenuação por perdas no dielétrico de preenchimento, qualquer modo TE/TM (Np/m):

        αd = k²·tanδ / (2β),   β = k·√(1 − (fc/f)²).
    """
    _nao_negativo("tan δ", tan_delta)
    r = analisar_modo("TE", f_hz, fc_hz, eps_r, mu_r)
    if r.estado != "Propagante":
        raise ValueError(f"αd só é definida para modo propagante (modo está '{r.estado}').")
    return r.k ** 2 * tan_delta / (2.0 * r.beta)


def atenuacao_total_np(alpha_c: float, alpha_d: float) -> float:
    """Atenuação total α = αc + αd (Np/m)."""
    return alpha_c + alpha_d


def atenuacao_np_para_db(alpha_np_m: float) -> float:
    """Converte Np/m em dB/m (reutiliza ``utils_complexos``)."""
    return np_por_m_para_db_por_m(alpha_np_m)


def faixa_monomodo_retangular(a: float, b: float, eps_r: float = 1.0,
                              mu_r: float = 1.0) -> tuple[float, float]:
    """
    Faixa em que apenas o TE10 propaga: ``(fc10, f_segundo_modo)``, onde o
    segundo modo é o de menor fc depois do TE10 (TE20 ou TE01).
    """
    modos = listar_modos_retangular(a, b, eps_r, mu_r, 2)
    fc10 = next(fc for nome, fc in modos if nome == "TE10")
    fc_prox = next(fc for nome, fc in modos if fc > fc10 * (1 + 1e-12))
    return fc10, fc_prox


# ---------------------------------------------------------------------------
# Funções de Bessel e guia circular
# ---------------------------------------------------------------------------

_N_QUAD = 512  # pontos da quadratura trapezoidal periódica (precisão de máquina)


def bessel_j(n: int, x):
    """
    Função de Bessel de 1ª espécie e ordem inteira n ≥ 0.

    Usa  J_n(x) = (1/2π) ∫₀^{2π} cos(nτ − x·sinτ) dτ  com regra trapezoidal
    em N pontos: para integrando periódico a convergência é exponencial e o
    erro fica na precisão de máquina para |x| ≲ 100 (sem depender de SciPy).
    """
    _inteiro_nao_negativo("n", n)
    tau = 2.0 * np.pi * np.arange(_N_QUAD) / _N_QUAD
    xa = np.asarray(x, dtype=float)
    arg = n * tau[:, None] - xa.reshape(1, -1) * np.sin(tau)[:, None]
    res = np.cos(arg).mean(axis=0).reshape(xa.shape)
    return float(res) if res.ndim == 0 else res


def bessel_jp(n: int, x):
    """Derivada J'_n(x) = (J_{n−1}(x) − J_{n+1}(x))/2, com J_{−1} = −J_1."""
    _inteiro_nao_negativo("n", n)
    anterior = -bessel_j(1, x) if n == 0 else bessel_j(n - 1, x)
    return 0.5 * (anterior - bessel_j(n + 1, x))


def _raiz_positiva(funcao, ordem_raiz: int) -> float:
    """``ordem_raiz``-ésima raiz positiva de ``funcao`` por varredura + bissecção."""
    passo = 0.1
    x0 = 0.1  # evita a raiz trivial em x = 0 (J'_0 e J_n, n ≥ 1)
    f0 = float(funcao(x0))
    contagem = 0
    limite = 2000.0
    while x0 < limite:
        x1 = x0 + passo
        f1 = float(funcao(x1))
        if f0 == 0.0 or f0 * f1 < 0.0:
            lo, hi, flo = x0, x1, f0
            for _ in range(80):
                meio = 0.5 * (lo + hi)
                fm = float(funcao(meio))
                if flo * fm <= 0.0:
                    hi = meio
                else:
                    lo, flo = meio, fm
            contagem += 1
            if contagem == ordem_raiz:
                return 0.5 * (lo + hi)
        x0, f0 = x1, f1
    raise ValueError("Raiz de Bessel não encontrada: reduza o índice m.")


@lru_cache(maxsize=512)
def raiz_bessel_j(n: int, m: int) -> float:
    """m-ésima raiz positiva ρ_nm de J_n(ρ) = 0 (modos TM circulares). Ex.: ρ01 = 2.4048."""
    _inteiro_nao_negativo("n", n)
    if int(m) != m or m < 1:
        raise ValueError(f"O índice m deve ser um inteiro ≥ 1 (recebido {m}).")
    return _raiz_positiva(lambda x: bessel_j(n, x), int(m))


@lru_cache(maxsize=512)
def raiz_bessel_jp(n: int, m: int) -> float:
    """m-ésima raiz positiva ρ'_nm de J'_n(ρ) = 0 (modos TE circulares). Ex.: ρ'11 = 1.8412."""
    _inteiro_nao_negativo("n", n)
    if int(m) != m or m < 1:
        raise ValueError(f"O índice m deve ser um inteiro ≥ 1 (recebido {m}).")
    return _raiz_positiva(lambda x: bessel_jp(n, x), int(m))


def kc_circular(tipo: str, n: int, m: int, raio: float) -> float:
    """kc = ρ_nm/a (TM) ou ρ'_nm/a (TE), em rad/m."""
    t = _tipo_modo(tipo)
    _positivo("raio a", raio)
    rho = raiz_bessel_j(n, m) if t == "TM" else raiz_bessel_jp(n, m)
    return rho / raio


def frequencia_corte_circular(tipo: str, n: int, m: int, raio: float,
                              eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Frequência de corte do TE_nm / TM_nm num guia circular de raio ``a`` (Hz):

        fc = v·ρ/(2π a),  ρ = ρ'_nm (TE, J'_n(ρ') = 0)  ou  ρ_nm (TM, J_n(ρ) = 0).
    """
    kc = kc_circular(tipo, n, m, raio)
    return velocidade_no_meio(eps_r, mu_r) * kc / (2.0 * math.pi)


def listar_modos_circular(raio: float, eps_r: float = 1.0, mu_r: float = 1.0,
                          n_max: int = 3, m_max: int = 3) -> list[tuple[str, float]]:
    """Modos TE_nm/TM_nm de um guia circular ordenados por fc crescente: ``(nome, fc)``."""
    _positivo("raio a", raio)
    modos = []
    for tipo in ("TE", "TM"):
        for n in range(n_max + 1):
            for m in range(1, m_max + 1):
                modos.append((f"{tipo}{n}{m}",
                              frequencia_corte_circular(tipo, n, m, raio, eps_r, mu_r)))
    modos.sort(key=lambda par: (par[1], par[0]))
    return modos


def campos_circular(tipo: str, n: int, m: int, raio: float, f_hz: float, rho, phi,
                    amplitude: float = 1.0, eps_r: float = 1.0,
                    mu_r: float = 1.0) -> dict[str, np.ndarray]:
    """
    Campos transversais do modo TE_nm / TM_nm circular em z = 0 (variante ``cos nφ``).

    TE (Hz = H0 cos nφ J_n(kcρ)):
        Eρ = (jωμ n/(kc²ρ)) H0 sin nφ J_n,     Eφ = (jωμ/kc) H0 cos nφ J'_n
        Hρ = −(jβ/kc) H0 cos nφ J'_n,          Hφ = (jβ n/(kc²ρ)) H0 sin nφ J_n
    TM (Ez = E0 cos nφ J_n(kcρ)):
        Eρ = −(jβ/kc) E0 cos nφ J'_n,          Eφ = (jβ n/(kc²ρ)) E0 sin nφ J_n
        Hρ = −(jωε n/(kc²ρ)) E0 sin nφ J_n,    Hφ = −(jωε/kc) E0 cos nφ J'_n

    ρ deve ser > 0 (as expressões têm 1/ρ). Retorna 'Erho','Ephi','Hrho','Hphi'
    e 'Hz' (TE) ou 'Ez' (TM).
    """
    t = _tipo_modo(tipo)
    _positivo("raio a", raio)
    kc = kc_circular(t, n, m, raio)
    v = velocidade_no_meio(eps_r, mu_r)
    beta = _beta_complexo(f_hz, kc * v / (2.0 * math.pi), eps_r, mu_r)
    omega = 2.0 * math.pi * f_hz
    mu = mu_r * 4e-7 * math.pi
    eps = eps_r * 8.8541878128e-12
    r = np.asarray(rho, dtype=float)
    if np.any(r <= 0):
        raise ValueError("ρ deve ser maior que zero para avaliar as componentes transversais.")
    p = np.asarray(phi, dtype=float)
    jn, jnp = bessel_j(n, kc * r), bessel_jp(n, kc * r)
    cn, sn = np.cos(n * p), np.sin(n * p)
    kc2 = kc * kc
    A = amplitude
    if t == "TE":
        return {
            "Hz": A * cn * jn + 0j,
            "Erho": 1j * omega * mu * n / (kc2 * r) * A * sn * jn,
            "Ephi": 1j * omega * mu / kc * A * cn * jnp,
            "Hrho": -1j * beta / kc * A * cn * jnp,
            "Hphi": 1j * beta * n / (kc2 * r) * A * sn * jn,
        }
    return {
        "Ez": A * cn * jn + 0j,
        "Erho": -1j * beta / kc * A * cn * jnp,
        "Ephi": 1j * beta * n / (kc2 * r) * A * sn * jn,
        "Hrho": -1j * omega * eps * n / (kc2 * r) * A * sn * jn,
        "Hphi": -1j * omega * eps / kc * A * cn * jnp,
    }


# ---------------------------------------------------------------------------
# Cavidades ressonantes retangulares
# ---------------------------------------------------------------------------

def validar_modo_cavidade(tipo: str, m: int, n: int, p: int) -> str:
    """
    Verifica a existência de TE_mnp / TM_mnp (eixo de referência z, dimensão c).

        * TE_mnp: p ≥ 1 e (m, n) não ambos nulos;
        * TM_mnp: m ≥ 1, n ≥ 1, p ≥ 0.
    """
    t = _tipo_modo(tipo)
    for nome, valor in (("m", m), ("n", n), ("p", p)):
        _inteiro_nao_negativo(nome, valor)
    if t == "TE" and (p < 1 or (m == 0 and n == 0)):
        raise ValueError(f"TE{m}{n}{p} não existe: modos TE exigem p ≥ 1 e m, n não ambos nulos.")
    if t == "TM" and (m < 1 or n < 1):
        raise ValueError(f"TM{m}{n}{p} não existe: modos TM exigem m ≥ 1 e n ≥ 1.")
    return t


def frequencia_ressonancia(m: int, n: int, p: int, a: float, b: float, c: float,
                           eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """
    Frequência de ressonância da cavidade retangular a × b × c (Hz):

        fr = (v/2)·√((m/a)² + (n/b)² + (p/c)²).
    """
    for nome, valor in (("a", a), ("b", b), ("c", c)):
        _positivo(f"dimensão {nome}", valor)
    for nome, valor in (("m", m), ("n", n), ("p", p)):
        _inteiro_nao_negativo(nome, valor)
    if m == n == p == 0:
        raise ValueError("Os índices (m, n, p) não podem ser todos nulos.")
    v = velocidade_no_meio(eps_r, mu_r)
    return (v / 2.0) * math.sqrt((m / a) ** 2 + (n / b) ** 2 + (p / c) ** 2)


def comprimento_onda_ressonante(fr_hz: float, eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Comprimento de onda ressonante λr = v/fr no meio de preenchimento (m)."""
    _positivo("frequência fr", fr_hz)
    return velocidade_no_meio(eps_r, mu_r) / fr_hz


def listar_modos_cavidade(a: float, b: float, c: float, eps_r: float = 1.0,
                          mu_r: float = 1.0, indice_max: int = 3,
                          quantidade: Optional[int] = None) -> list[tuple[str, float]]:
    """
    Modos TE_mnp/TM_mnp válidos por frequência de ressonância crescente.

    Saída: ``[(nome, fr_hz), ...]`` (possivelmente truncada em ``quantidade``).
    Modos degenerados (mesma fr) aparecem juntos.
    """
    modos: list[tuple[str, float]] = []
    for m in range(indice_max + 1):
        for n in range(indice_max + 1):
            for p in range(indice_max + 1):
                if m == n == p == 0:
                    continue
                for tipo in ("TE", "TM"):
                    try:
                        validar_modo_cavidade(tipo, m, n, p)
                    except ValueError:
                        continue
                    modos.append((f"{tipo}{m}{n}{p}",
                                  frequencia_ressonancia(m, n, p, a, b, c, eps_r, mu_r)))
    modos.sort(key=lambda par: (round(par[1], 3), par[0]))
    return modos[:quantidade] if quantidade else modos


# ---------------------------------------------------------------------------
# Fibras ópticas
# ---------------------------------------------------------------------------

def _validar_indices(n1: float, n2: float, n0: float = 1.0) -> None:
    _positivo("índice do núcleo n1", n1)
    _positivo("índice da casca n2", n2)
    _positivo("índice do meio externo n0", n0)
    if n1 <= n2:
        raise ValueError(f"Guiamento exige n1 > n2 (recebido n1 = {n1:g}, n2 = {n2:g}).")


def angulo_critico_graus(n1: float, n2: float) -> float:
    """
    Ângulo crítico núcleo/casca, medido a partir da NORMAL à interface (graus):

        θc = arcsen(n2/n1).
    """
    _validar_indices(n1, n2)
    return math.degrees(math.asin(n2 / n1))


def abertura_numerica(n1: float, n2: float) -> float:
    """Abertura numérica NA = √(n1² − n2²)."""
    _validar_indices(n1, n2)
    return math.sqrt(n1 * n1 - n2 * n2)


def na_para_n2(n1: float, na: float) -> float:
    """
    Inverte a abertura numérica para obter o índice da casca:
        NA = √(n1² − n2²)  ⟹  n2 = √(n1² − NA²)
    
    Exige que NA < n1 (caso contrário não há guiamento).
    """
    _positivo("índice do núcleo n1", n1)
    _nao_negativo("abertura numérica NA", na)
    if na >= n1:
        raise ValueError(f"NA deve ser menor que n1 (recebido NA = {na:g}, n1 = {n1:g}).")
    return math.sqrt(n1 * n1 - na * na)


def angulo_aceitacao_graus(n1: float, n2: float, n0: float = 1.0) -> float:
    """
    Semi-ângulo de aceitação θa (graus): n0·sen θa = NA.
    Se NA ≥ n0, qualquer raio externo é aceito e devolve-se 90°.
    """
    _validar_indices(n1, n2, n0)
    s = abertura_numerica(n1, n2) / n0
    return 90.0 if s >= 1.0 else math.degrees(math.asin(s))


def diferenca_relativa_indices(n1: float, n2: float) -> float:
    """Δ = (n1² − n2²)/(2n1²)."""
    _validar_indices(n1, n2)
    return (n1 * n1 - n2 * n2) / (2.0 * n1 * n1)


def frequencia_normalizada(raio_nucleo: float, lambda0: float, na: float) -> float:
    """
    Frequência normalizada V = (2π·a/λ0)·NA   (a e λ0 na mesma unidade).
    """
    _positivo("raio do núcleo a", raio_nucleo)
    _positivo("comprimento de onda λ0", lambda0)
    _positivo("abertura numérica NA", na)
    return 2.0 * math.pi * raio_nucleo / lambda0 * na


def e_monomodo(v_norm: float) -> bool:
    """True se V < 2.4048 (apenas o modo HE11 propaga na fibra degrau)."""
    return v_norm < V_CORTE_MONOMODO


def raio_maximo_monomodo(lambda0: float, na: float) -> float:
    """Maior raio de núcleo monomodo: a_max = 2.4048·λ0/(2π·NA)  (mesma unidade de λ0)."""
    _positivo("comprimento de onda λ0", lambda0)
    _positivo("abertura numérica NA", na)
    return V_CORTE_MONOMODO * lambda0 / (2.0 * math.pi * na)


def lambda_corte_monomodo(raio_nucleo: float, na: float) -> float:
    """Comprimento de onda de corte: λc = 2π·a·NA/2.4048 (monomodo para λ0 > λc)."""
    _positivo("raio do núcleo a", raio_nucleo)
    _positivo("abertura numérica NA", na)
    return 2.0 * math.pi * raio_nucleo * na / V_CORTE_MONOMODO


def numero_modos_degrau(v_norm: float) -> int:
    """Estimativa do número de modos guiados em fibra multimodo degrau: M ≈ V²/2 (inteiro)."""
    _nao_negativo("V", v_norm)
    return max(1, int(round(v_norm ** 2 / 2.0)))


# ---------------------------------------------------------------------------
# Conversões de potência e orçamento de enlace
# ---------------------------------------------------------------------------

def mw_para_dbm(p_mw: float) -> float:
    """Potência em mW → dBm."""
    _positivo("potência", p_mw)
    return 10.0 * math.log10(p_mw)


def dbm_para_mw(p_dbm: float) -> float:
    """Potência em dBm → mW."""
    return 10.0 ** (p_dbm / 10.0)


@dataclass(frozen=True)
class ResultadoEnlace:
    """
    Orçamento de enlace óptico.

    Campos (perdas em dB, potências em dBm / mW):
        perda_fibra, perda_conectores, perda_emendas, perda_total;
        p_entrada_dbm, p_saida_dbm, p_entrada_mw, p_saida_mw;
        sensibilidade_dbm, margem_db (p_saida − sensibilidade);
        comprimento_max_km: alcance até a sensibilidade (inf se α = 0 e perdas fixas cabem).
    """

    perda_fibra: float
    perda_conectores: float
    perda_emendas: float
    perda_total: float
    p_entrada_dbm: float
    p_saida_dbm: float
    p_entrada_mw: float
    p_saida_mw: float
    sensibilidade_dbm: float
    margem_db: float
    comprimento_max_km: float


def orcamento_enlace(p_entrada_dbm: float, alpha_db_km: float, comprimento_km: float,
                     n_conectores: int = 0, perda_conector_db: float = 0.0,
                     n_emendas: int = 0, perda_emenda_db: float = 0.0,
                     sensibilidade_dbm: float = -30.0) -> ResultadoEnlace:
    """
    Orçamento de potência de um enlace óptico:

        P_out[dBm] = P_in[dBm] − α·L − Nc·Lc − Ne·Le,
        margem = P_out − sensibilidade,
        L_max = (P_in − sens − Nc·Lc − Ne·Le)/α.
    """
    _nao_negativo("atenuação α", alpha_db_km)
    _nao_negativo("comprimento L", comprimento_km)
    _nao_negativo("perda por conector", perda_conector_db)
    _nao_negativo("perda por emenda", perda_emenda_db)
    for nome, q in (("número de conectores", n_conectores), ("número de emendas", n_emendas)):
        if int(q) != q or q < 0:
            raise ValueError(f"O {nome} deve ser um inteiro não negativo (recebido {q}).")
    p_fibra = alpha_db_km * comprimento_km
    p_conn = n_conectores * perda_conector_db
    p_emen = n_emendas * perda_emenda_db
    total = p_fibra + p_conn + p_emen
    p_out = p_entrada_dbm - total
    folga = p_entrada_dbm - sensibilidade_dbm - p_conn - p_emen
    if alpha_db_km > 0:
        l_max = max(folga / alpha_db_km, 0.0)
    else:
        l_max = math.inf if folga >= 0 else 0.0
    return ResultadoEnlace(p_fibra, p_conn, p_emen, total, p_entrada_dbm, p_out,
                           dbm_para_mw(p_entrada_dbm), dbm_para_mw(p_out),
                           sensibilidade_dbm, p_out - sensibilidade_dbm, l_max)
