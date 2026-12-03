"""
Unidade 1 — Linhas de Transmissão e Ondas (UFRN - DEE).

Cada fórmula física é uma função Python pura e isolada: recebe valores,
devolve valores e não depende da interface gráfica. Funções de alto nível
(ex.: ``analisar_lt_parametros_distribuidos``) apenas encadeiam as funções
menores, reutilizando-as.

Convenções adotadas em todo o módulo:

* Fasores são amplitudes de pico, exceto quando o nome indicar ``rms``.
* Fasores e impedâncias usam a convenção de engenharia ``e^{+jωt}``.
* ``d`` é a distância medida a partir da CARGA (d = 0 na carga,
  d = l no gerador). ``z`` é medida a partir do GERADOR (z = l − d).
* Atenuação ``α`` em Np/m e constante de fase ``β`` em rad/m.
"""

from __future__ import annotations

import cmath
import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

from core.utils_complexos import np_por_m_para_db_por_m

# ---------------------------------------------------------------------------
# Constantes físicas (valores do vácuo, SI)
# ---------------------------------------------------------------------------

EPS0: float = 8.8541878128e-12          # permissividade do vácuo ε₀ (F/m)
MU0: float = 4.0 * math.pi * 1e-7       # permeabilidade do vácuo μ₀ (H/m)
C0: float = 299_792_458.0               # velocidade da luz no vácuo c (m/s)
ETA0: float = math.sqrt(MU0 / EPS0)     # impedância intrínseca do vácuo η₀ ≈ 376.73 Ω

# Tolerância numérica usada em comparações de igualdade de ponto flutuante.
_TOL: float = 1e-9


# ---------------------------------------------------------------------------
# Validações auxiliares
# ---------------------------------------------------------------------------

def _exigir_positivo(nome: str, valor: float) -> None:
    """Garante que ``valor`` seja estritamente maior que zero."""
    if not valor > 0:
        raise ValueError(f"'{nome}' deve ser maior que zero (recebido {valor}).")


def _exigir_nao_negativo(nome: str, valor: float) -> None:
    """Garante que ``valor`` seja maior ou igual a zero."""
    if valor < 0:
        raise ValueError(f"'{nome}' não pode ser negativo (recebido {valor}).")


def _exigir_modulo_menor_que_um(nome: str, valor: complex) -> None:
    """Garante |Γ| < 1, condição de onda passiva (não amplificada)."""
    if abs(valor) >= 1.0:
        raise ValueError(f"'{nome}' deve ter módulo menor que 1 (recebido {abs(valor):.4g}).")


# ===========================================================================
# TÓPICO 1 — Propagação de ondas eletromagnéticas em meios materiais
# ===========================================================================

def frequencia_angular(f_hz: float) -> float:
    """
    Frequência angular ω = 2πf.

    Entrada:
        f_hz: frequência (Hz).
    Saída:
        ω em rad/s.
    """
    _exigir_positivo("frequência f", f_hz)
    # ω é o quanto de fase o campo gira por segundo.
    return 2.0 * math.pi * f_hz


def permissividade(eps_r: float) -> float:
    """
    Permissividade absoluta do meio ε = ε_r · ε₀.

    Entrada:
        eps_r: permissividade relativa (adimensional, ≥ 1 para meios comuns).
    Saída:
        ε em F/m.
    """
    _exigir_positivo("εr", eps_r)
    return eps_r * EPS0


def permeabilidade(mu_r: float) -> float:
    """
    Permeabilidade absoluta do meio μ = μ_r · μ₀.

    Entrada:
        mu_r: permeabilidade relativa (adimensional; ≈ 1 para não magnéticos).
    Saída:
        μ em H/m.
    """
    _exigir_positivo("μr", mu_r)
    return mu_r * MU0


def tangente_de_perdas(sigma: float, eps_r: float, f_hz: float) -> float:
    """
    Tangente de perdas tan δ = σ / (ω·ε).

    Mede a razão entre a corrente de condução (σE) e a corrente de
    deslocamento (jωεE). Se tan δ ≫ 1 o meio se comporta como condutor;
    se tan δ ≪ 1 ele se comporta como dielétrico.

    Entradas:
        sigma: condutividade σ (S/m), ≥ 0.
        eps_r: permissividade relativa.
        f_hz: frequência (Hz).
    Saída:
        tan δ (adimensional).
    """
    _exigir_nao_negativo("σ", sigma)
    omega = frequencia_angular(f_hz)
    eps = permissividade(eps_r)
    return sigma / (omega * eps)


def classificar_meio(tan_delta: float, sigma: float, eps_r: float = 1.0) -> str:
    """
    Classifica o meio conforme sua tangente de perdas.

    Regras (aproximadas, de acordo com a razão σ/(ωε)):
        * σ = 0 e ε_r = 1          → espaço livre
        * σ = 0 e ε_r ≠ 1          → dielétrico sem perdas
        * tan δ < 0.01             → dielétrico com baixas perdas
        * 0.01 ≤ tan δ < 10        → meio com perdas moderadas (transição)
        * tan δ ≥ 10               → bom condutor

    Entradas:
        tan_delta: tangente de perdas (adimensional).
        sigma: condutividade (S/m).
        eps_r: permissividade relativa.
    Saída:
        Nome da classificação (texto).
    """
    if sigma == 0:
        return "Espaço livre" if math.isclose(eps_r, 1.0) else "Dielétrico sem perdas"
    if tan_delta < 0.01:
        return "Dielétrico com baixas perdas"
    if tan_delta < 10.0:
        return "Meio com perdas moderadas (transição)"
    return "Bom condutor"


def constante_propagacao_meio(eps_r: float, mu_r: float, sigma: float, f_hz: float) -> complex:
    """
    Constante de propagação do meio γ = α + jβ = √( jωμ · (σ + jωε) ).

    A raiz é a principal, escolhida de modo que α ≥ 0 e β ≥ 0 para
    uma onda que decai ao propagar-se.

    Entradas:
        eps_r, mu_r: permissividade e permeabilidade relativas.
        sigma: condutividade (S/m).
        f_hz: frequência (Hz).
    Saída:
        γ (complexo, 1/m).
    """
    omega = frequencia_angular(f_hz)
    mu = permeabilidade(mu_r)
    eps = permissividade(eps_r)
    # jωμ é a "impedância indutiva" do meio; (σ + jωε) é a admitância total.
    return cmath.sqrt(1j * omega * mu * (sigma + 1j * omega * eps))


def impedancia_intrinseca_meio(eps_r: float, mu_r: float, sigma: float, f_hz: float) -> complex:
    """
    Impedância intrínseca do meio η = √( jωμ / (σ + jωε) ).

    No vácuo vale η₀ ≈ 376.73 Ω. Em um dielétrico sem perdas vale √(μ/ε).

    Entradas:
        eps_r, mu_r, sigma, f_hz: como em ``constante_propagacao_meio``.
    Saída:
        η (complexo, Ω).
    """
    omega = frequencia_angular(f_hz)
    mu = permeabilidade(mu_r)
    eps = permissividade(eps_r)
    return cmath.sqrt(1j * omega * mu / (sigma + 1j * omega * eps))


def atenuacao_np_por_m(gamma: complex) -> float:
    """
    Parte real de γ: constante de atenuação α (Np/m).

    α representa a queda exponencial da amplitude: |E| ∝ e^{-α·z}.
    """
    return gamma.real


def constante_fase(gamma: complex) -> float:
    """
    Parte imaginária de γ: constante de fase β (rad/m).

    β indica quantos radianos de fase a onda acumula por metro.
    """
    return gamma.imag


def velocidade_de_fase(omega: float, beta: float) -> float:
    """
    Velocidade de fase v_p = ω / β (m/s).

    É a velocidade com que um ponto de fase constante se desloca.
    """
    _exigir_positivo("β", beta)
    return omega / beta


def comprimento_de_onda(beta: float) -> float:
    """
    Comprimento de onda λ = 2π / β (m).

    Distância espacial em que a fase varia de 2π radianos.
    """
    _exigir_positivo("β", beta)
    return 2.0 * math.pi / beta


def profundidade_pelicular(f_hz: float, sigma_c: float, mu_r: float = 1.0) -> float:
    """
    Profundidade pelicular (skin depth) δ_s = 1 / √(π·f·μ·σ) (m).

    Distância em que a densidade de corrente cai para 1/e do valor na
    superfície de um condutor. Só é significativa para bons condutores.

    Entradas:
        f_hz: frequência (Hz).
        sigma_c: condutividade do condutor (S/m).
        mu_r: permeabilidade relativa do condutor.
    Saída:
        δ_s em metros.
    """
    _exigir_positivo("frequência f", f_hz)
    _exigir_positivo("σ do condutor", sigma_c)
    mu = permeabilidade(mu_r)
    return 1.0 / math.sqrt(math.pi * f_hz * mu * sigma_c)


def resistencia_superficial(f_hz: float, sigma_c: float, mu_r: float = 1.0) -> float:
    """
    Resistência superficial R_s = √(π·f·μ / σ) (Ω/□).

    Por causa do efeito pelicular, a corrente circula apenas numa camada
    fina da superfície; R_s quantifica a perda ôhmica nessa camada.

    Entradas:
        f_hz: frequência (Hz).
        sigma_c: condutividade do condutor (S/m).
        mu_r: permeabilidade relativa do condutor.
    Saída:
        R_s em ohms.
    """
    _exigir_positivo("frequência f", f_hz)
    _exigir_positivo("σ do condutor", sigma_c)
    mu = permeabilidade(mu_r)
    return math.sqrt(math.pi * f_hz * mu / sigma_c)


@dataclass(frozen=True)
class ResultadoPropagacao:
    """Conjunto de resultados do tópico 1 para um meio."""

    tan_delta: float
    classificacao: str
    gamma: complex
    eta: complex
    alpha_np_m: float
    alpha_db_m: float
    beta: float
    vp: float
    lambda_m: float
    delta_s: Optional[float]


def analisar_propagacao_meio(
    eps_r: float,
    mu_r: float,
    sigma: float,
    f_hz: float,
    sigma_condutor: Optional[float] = None,
) -> ResultadoPropagacao:
    """
    Análise completa da propagação de uma onda plana em um meio.

    Encadeia: tan δ → classificação → γ → (α, β) → η → v_p → λ → δ_s.

    Entradas:
        eps_r, mu_r: permissividade e permeabilidade relativas do meio.
        sigma: condutividade do meio (S/m).
        f_hz: frequência (Hz).
        sigma_condutor: condutividade para δ_s. Se None, usa ``sigma``.
    Saída:
        ``ResultadoPropagacao`` com todos os valores acima.
    """
    tan_d = tangente_de_perdas(sigma, eps_r, f_hz) if sigma > 0 else 0.0
    classe = classificar_meio(tan_d, sigma, eps_r)
    gamma = constante_propagacao_meio(eps_r, mu_r, sigma, f_hz)
    alpha = atenuacao_np_por_m(gamma)
    beta = constante_fase(gamma)
    eta = impedancia_intrinseca_meio(eps_r, mu_r, sigma, f_hz)
    omega = frequencia_angular(f_hz)
    vp = velocidade_de_fase(omega, beta)
    lam = comprimento_de_onda(beta)

    gamma_delta = (
        constante_propagacao_meio(eps_r, mu_r, sigma_condutor, f_hz)
        if sigma_condutor is not None
        else gamma
    )
    alpha_delta = atenuacao_np_por_m(gamma_delta)
    delta_s = 1.0 / alpha_delta if alpha_delta > 0 else math.inf

    return ResultadoPropagacao(
        tan_delta=tan_d,
        classificacao=classe,
        gamma=gamma,
        eta=eta,
        alpha_np_m=alpha,
        alpha_db_m=np_por_m_para_db_por_m(alpha),
        beta=beta,
        vp=vp,
        lambda_m=lam,
        delta_s=delta_s,
    )


# ===========================================================================
# TÓPICO 2 — Linha de transmissão com parâmetros distribuídos (R', L', G', C')
# ===========================================================================

@dataclass(frozen=True)
class ResultadoLT:
    """Resultados da análise de uma LT a partir de seus parâmetros distribuídos."""

    gamma: complex          # γ = α + jβ (1/m)
    z0: complex             # impedância característica Z₀ (Ω)
    y0: complex             # admitância característica Y₀ = 1/Z₀ (S)
    alpha_np_m: float       # α (Np/m)
    alpha_db_m: float       # α (dB/m)
    beta: float             # β (rad/m)
    vp: float               # velocidade de fase (m/s)
    lambda_m: float         # comprimento de onda (m)
    l_m: float              # comprimento físico da linha (m)
    l_lambda: float         # razão l/λ
    eletricamente_longa: bool  # True se l ≥ λ/10 (critério usual)


def impedancia_serie(R: float, L: float, omega: float) -> complex:
    """
    Impedância série por unidade de comprimento Z' = R' + jωL' (Ω/m).

    R' representa perdas ôhmicas; L' é a indutância por metro dos condutores.
    """
    return complex(R, omega * L)


def admitancia_derivacao(G: float, C: float, omega: float) -> complex:
    """
    Admitância em derivação por unidade de comprimento Y' = G' + jωC' (S/m).

    G' representa perdas no dielétrico; C' é a capacitância por metro.
    """
    return complex(G, omega * C)


def gamma_linha(R: float, L: float, G: float, C: float, f_hz: float) -> complex:
    """
    Constante de propagação γ = √(Z'·Y') = α + jβ (1/m).

    Produto Z'·Y' = (R' + jωL')(G' + jωC'). A raiz principal fornece α ≥ 0.
    """
    _exigir_nao_negativo("R'", R)
    _exigir_nao_negativo("L'", L)
    _exigir_nao_negativo("G'", G)
    _exigir_nao_negativo("C'", C)
    omega = frequencia_angular(f_hz)
    return cmath.sqrt(impedancia_serie(R, L, omega) * admitancia_derivacao(G, C, omega))


def impedancia_caracteristica(R: float, L: float, G: float, C: float, f_hz: float) -> complex:
    """
    Impedância característica Z₀ = √(Z'/Y') (Ω).

    É a razão entre tensão e corrente de uma onda que se propaga sozinha
    na linha (sem reflexões). Depende apenas da geometria e dos materiais.
    """
    omega = frequencia_angular(f_hz)
    y = admitancia_derivacao(G, C, omega)
    if y == 0:
        raise ValueError("Admitância em derivação nula: Z₀ indefinida (use C' ou G' > 0).")
    return cmath.sqrt(impedancia_serie(R, L, omega) / y)


def analisar_lt_parametros_distribuidos(
    R: float, L: float, G: float, C: float, f_hz: float, l_m: float
) -> ResultadoLT:
    """
    Análise completa de uma LT dados R', L', G', C', f e l.

    Encadeia: γ → Z₀ → Y₀ → (α, β) → v_p → λ → critério de linha longa.

    Entradas:
        R, L, G, C: parâmetros primários por metro (Ω/m, H/m, S/m, F/m).
        f_hz: frequência (Hz).
        l_m: comprimento físico da linha (m).
    Saída:
        ``ResultadoLT``.
    """
    _exigir_positivo("comprimento l", l_m)
    gamma = gamma_linha(R, L, G, C, f_hz)
    z0 = impedancia_caracteristica(R, L, G, C, f_hz)
    alpha = atenuacao_np_por_m(gamma)
    beta = constante_fase(gamma)
    omega = frequencia_angular(f_hz)
    vp = velocidade_de_fase(omega, beta)
    lam = comprimento_de_onda(beta)
    razao = l_m / lam
    return ResultadoLT(
        gamma=gamma,
        z0=z0,
        y0=1.0 / z0,
        alpha_np_m=alpha,
        alpha_db_m=np_por_m_para_db_por_m(alpha),
        beta=beta,
        vp=vp,
        lambda_m=lam,
        l_m=l_m,
        l_lambda=razao,
        eletricamente_longa=razao >= 0.1,
    )


# ===========================================================================
# TÓPICO 3 — Linhas coaxiais e bifilares (geometria → parâmetros primários)
# ===========================================================================

@dataclass(frozen=True)
class ParametrosPrimarios:
    """Parâmetros primários por metro obtidos a partir da geometria."""

    rs: float   # resistência superficial R_s (Ω/□)
    R: float    # resistência série R' (Ω/m)
    L: float    # indutância L' (H/m)
    G: float    # condutância G' (S/m)
    C: float    # capacitância C' (F/m)


def _sigma_dieletrico(sigma_d: Optional[float], tan_delta: Optional[float],
                      eps_r: float, f_hz: float) -> float:
    """
    Obtém a condutividade efetiva do dielétrico.

    Se ``tan_delta`` for informado, σ_d = ω·ε·tan δ (equivalência entre as
    duas formas de descrever as perdas). Caso contrário usa ``sigma_d``.
    """
    if tan_delta is not None:
        _exigir_nao_negativo("tan δ", tan_delta)
        return frequencia_angular(f_hz) * permissividade(eps_r) * tan_delta
    if sigma_d is None:
        return 0.0
    _exigir_nao_negativo("σ_d", sigma_d)
    return sigma_d


def parametros_coaxial(
    a: float,
    b: float,
    sigma_c: float,
    eps_r: float,
    mu_r: float,
    f_hz: float,
    sigma_d: Optional[float] = None,
    tan_delta: Optional[float] = None,
) -> ParametrosPrimarios:
    """
    Parâmetros primários de uma linha coaxial.

    Geometria: condutor interno de raio ``a`` e blindagem de raio interno ``b``.

        R' = (R_s / 2π)·(1/a + 1/b)     perdas no condutor (efeito pelicular)
        L' = (μ / 2π)·ln(b/a)            indutância externa
        C' = 2πε / ln(b/a)               capacitância entre condutores
        G' = 2πσ_d / ln(b/a)             perdas no dielétrico

    Entradas:
        a, b: raios (m), com b > a > 0.
        sigma_c: condutividade dos condutores (S/m).
        eps_r, mu_r: propriedades relativas do dielétrico.
        f_hz: frequência (Hz).
        sigma_d: condutividade do dielétrico (S/m), opcional.
        tan_delta: alternativa a ``sigma_d``, opcional.
    Saída:
        ``ParametrosPrimarios``.
    """
    _exigir_positivo("raio a", a)
    if b <= a:
        raise ValueError("Na linha coaxial o raio b (blindagem) deve ser maior que o raio a.")
    sig_d = _sigma_dieletrico(sigma_d, tan_delta, eps_r, f_hz)
    rs = resistencia_superficial(f_hz, sigma_c, mu_r)
    ln_ba = math.log(b / a)  # termo geométrico comum às expressões de L', C' e G'
    mu = permeabilidade(mu_r)
    eps = permissividade(eps_r)
    return ParametrosPrimarios(
        rs=rs,
        R=rs / (2.0 * math.pi) * (1.0 / a + 1.0 / b),
        L=mu / (2.0 * math.pi) * ln_ba,
        G=2.0 * math.pi * sig_d / ln_ba,
        C=2.0 * math.pi * eps / ln_ba,
    )


def parametros_bifilar(
    a: float,
    D: float,
    sigma_c: float,
    eps_r: float,
    mu_r: float,
    f_hz: float,
    sigma_d: Optional[float] = None,
    tan_delta: Optional[float] = None,
) -> ParametrosPrimarios:
    """
    Parâmetros primários de uma linha bifilar (dois fios paralelos).

    Geometria: fios de raio ``a`` com centros separados por ``D``.
    Usa arccosh(D / 2a), que é o análogo do ln(b/a) do coaxial:

        R' = R_s / (π·a)                 dois fios em série no circuito
        L' = (μ / π)·arccosh(D / 2a)
        C' = π·ε / arccosh(D / 2a)
        G' = π·σ_d / arccosh(D / 2a)

    Entradas:
        a: raio de cada fio (m).
        D: distância entre os centros dos fios (m), com D > 2a.
        sigma_c, eps_r, mu_r, f_hz, sigma_d, tan_delta: como em ``parametros_coaxial``.
    Saída:
        ``ParametrosPrimarios``.
    """
    _exigir_positivo("raio a", a)
    if D <= 2.0 * a:
        raise ValueError("Na linha bifilar a separação D deve ser maior que 2·a (fios não podem se tocar).")
    sig_d = _sigma_dieletrico(sigma_d, tan_delta, eps_r, f_hz)
    rs = resistencia_superficial(f_hz, sigma_c, mu_r)
    acosh = math.acosh(D / (2.0 * a))  # termo geométrico comum a L', C' e G'
    mu = permeabilidade(mu_r)
    eps = permissividade(eps_r)
    return ParametrosPrimarios(
        rs=rs,
        R=rs / (math.pi * a),
        L=mu / math.pi * acosh,
        G=math.pi * sig_d / acosh,
        C=math.pi * eps / acosh,
    )


def analisar_coaxial(
    a: float, b: float, sigma_c: float, eps_r: float, mu_r: float, f_hz: float, l_m: float,
    sigma_d: Optional[float] = None, tan_delta: Optional[float] = None,
) -> tuple[ParametrosPrimarios, ResultadoLT]:
    """
    Encadeia geometria coaxial → parâmetros primários → análise da LT.

    Saída:
        (parâmetros primários, ``ResultadoLT``).
    """
    p = parametros_coaxial(a, b, sigma_c, eps_r, mu_r, f_hz, sigma_d, tan_delta)
    return p, analisar_lt_parametros_distribuidos(p.R, p.L, p.G, p.C, f_hz, l_m)


def analisar_bifilar(
    a: float, D: float, sigma_c: float, eps_r: float, mu_r: float, f_hz: float, l_m: float,
    sigma_d: Optional[float] = None, tan_delta: Optional[float] = None,
) -> tuple[ParametrosPrimarios, ResultadoLT]:
    """
    Encadeia geometria bifilar → parâmetros primários → análise da LT.

    Saída:
        (parâmetros primários, ``ResultadoLT``).
    """
    p = parametros_bifilar(a, D, sigma_c, eps_r, mu_r, f_hz, sigma_d, tan_delta)
    return p, analisar_lt_parametros_distribuidos(p.R, p.L, p.G, p.C, f_hz, l_m)


# ===========================================================================
# TÓPICO 4 — Ondas harmônicas no tempo em uma LT (fasores e instantâneos)
# ===========================================================================

def tensao_fasorial(V0_mais: complex, V0_menos: complex, gamma: complex, d: float) -> complex:
    """
    Fasor de tensão V(d) = V₀⁺·e^{γd} + V₀⁻·e^{−γd}.

    Soma das ondas incidente (V₀⁺, que vai em direção à carga) e refletida
    (V₀⁻, que volta para o gerador), ambas referidas à carga (d = 0).

    Entradas:
        V0_mais: amplitude complexa da onda incidente na carga (V).
        V0_menos: amplitude complexa da onda refletida na carga (V).
        gamma: constante de propagação γ (1/m).
        d: distância a partir da carga (m).
    Saída:
        V(d) complexo (V, amplitude de pico).
    """
    return V0_mais * cmath.exp(gamma * d) + V0_menos * cmath.exp(-gamma * d)


def corrente_fasorial(V0_mais: complex, V0_menos: complex, Y0: complex, gamma: complex, d: float) -> complex:
    """
    Fasor de corrente I(d) = Y₀·(V₀⁺·e^{γd} − V₀⁻·e^{−γd}).

    A corrente da onda incidente tem sinal oposto ao da refletida, pois
    o sentido de propagação é invertido.

    Entradas:
        V0_mais, V0_menos, gamma, d: como em ``tensao_fasorial``.
        Y0: admitância característica (S).
    Saída:
        I(d) complexo (A, amplitude de pico).
    """
    return Y0 * (V0_mais * cmath.exp(gamma * d) - V0_menos * cmath.exp(-gamma * d))


def valor_instantaneo(fasor: complex, omega: float, t: float) -> float:
    """
    Converte um fasor em valor instantâneo: x(t) = Re{ X · e^{jωt} }.

    Para X = |X|·e^{jφ} isto equivale a |X|·cos(ωt + φ). Se X = V(d) e d
    for medido a partir da carga, a parcela incidente resulta em
    cos(ωt − βz + φ) com z medido a partir do gerador.

    Entradas:
        fasor: fasor complexo (amplitude de pico).
        omega: frequência angular (rad/s).
        t: instante de tempo (s).
    Saída:
        Valor instantâneo (mesma unidade do fasor).
    """
    return (fasor * cmath.exp(1j * omega * t)).real


def distancia_gerador_para_carga(l_m: float, z_m: float) -> float:
    """
    Converte z (a partir do gerador) em d (a partir da carga): d = l − z.

    Entradas:
        l_m: comprimento da linha (m).
        z_m: posição medida a partir do gerador (m), 0 ≤ z ≤ l.
    Saída:
        Distância d a partir da carga (m).
    """
    if not 0.0 <= z_m <= l_m:
        raise ValueError(f"A posição z = {z_m} m está fora da linha (0 a {l_m} m).")
    return l_m - z_m


# ===========================================================================
# TÓPICO 5 — Linhas sem perdas, baixas perdas e distorção mínima (Heaviside)
# ===========================================================================

def impedancia_caracteristica_sem_perdas(L: float, C: float) -> float:
    """
    Z₀ = √(L'/C') para linha sem perdas (R' = G' = 0).

    Entradas:
        L: indutância por metro (H/m).
        C: capacitância por metro (F/m).
    Saída:
        Z₀ real (Ω).
    """
    _exigir_positivo("L'", L)
    _exigir_positivo("C'", C)
    return math.sqrt(L / C)


def velocidade_fase_sem_perdas(L: float, C: float) -> float:
    """
    v_p = 1/√(L'·C') (m/s). Equivale a c/√(ε_r·μ_r) para linha de ar/dielétrico.
    """
    _exigir_positivo("L'", L)
    _exigir_positivo("C'", C)
    return 1.0 / math.sqrt(L * C)


def beta_sem_perdas(f_hz: float, vp: float) -> float:
    """β = ω / v_p (rad/m) para linha sem perdas."""
    return frequencia_angular(f_hz) / vp


def verificar_heaviside(R: float, L: float, G: float, C: float, tol_rel: float = 1e-6) -> bool:
    """
    Verifica a condição de distorção mínima de Heaviside: R'/L' = G'/C'.

    Equivalente a R'·C' = G'·L'. Nessa condição todas as frequências
    se propagam com a mesma velocidade e a atenuação é independente de ω.

    Entradas:
        R, L, G, C: parâmetros primários.
        tol_rel: tolerância relativa da comparação.
    Saída:
        True se a condição for satisfeita.
    """
    produto_rc = R * C
    produto_gl = G * L
    escala = max(abs(produto_rc), abs(produto_gl), _TOL)
    return abs(produto_rc - produto_gl) <= tol_rel * escala


def r_para_heaviside(L: float, C: float, G: float) -> float:
    """
    Valor de R' que torna a linha de distorção mínima: R' = G'·L'/C'.

    Entradas:
        L, C, G: parâmetros primários (H/m, F/m, S/m).
    Saída:
        R' em Ω/m.
    """
    _exigir_positivo("C'", C)
    return G * L / C


def g_para_heaviside(R: float, L: float, C: float) -> float:
    """
    Valor de G' que torna a linha de distorção mínima: G' = R'·C'/L'.

    Entradas:
        R, L, C: parâmetros primários.
    Saída:
        G' em S/m.
    """
    _exigir_positivo("L'", L)
    return R * C / L


def atenuacao_baixas_perdas(R: float, G: float, z0: float) -> float:
    """
    Aproximação de baixas perdas: α ≈ R'/(2Z₀) + G'·Z₀/2 (Np/m).

    Válida quando R' ≪ ωL' e G' ≪ ωC'. Cada termo representa a parcela
    de perda no condutor (R') e no dielétrico (G').

    Entradas:
        R: resistência série por metro (Ω/m).
        G: condutância em derivação por metro (S/m).
        z0: impedância característica real (Ω).
    Saída:
        α em Np/m.
    """
    _exigir_positivo("Z₀", z0)
    return R / (2.0 * z0) + G * z0 / 2.0


def atenuacao_heaviside_exata(R: float, G: float) -> float:
    """
    Atenuação exata na condição de Heaviside: α = √(R'·G') (Np/m).

    Nessa condição γ = √(R'G') + jω√(L'C'), portanto α não depende de ω.
    """
    _exigir_nao_negativo("R'", R)
    _exigir_nao_negativo("G'", G)
    return math.sqrt(R * G)


# ===========================================================================
# TÓPICO 6 — Transmissão de potência
# ===========================================================================

def potencia_media(V: complex, I: complex) -> float:
    """
    Potência média em um ponto: P = ½·Re{V·I*} (W).

    Usa amplitudes de pico, por isso o fator ½.
    """
    return 0.5 * (V * I.conjugate()).real


def potencia_incidente(V0_mais: complex, z0: complex) -> float:
    """
    Potência média incidente P_inc = |V₀⁺|² / (2·Z₀) (W).

    Para Z₀ complexa usa-se Re{Y₀} = Re{1/Z₀}, que coincide com 1/Z₀ quando Z₀ é real.
    """
    return 0.5 * abs(V0_mais) ** 2 * (1.0 / z0).real


def potencia_refletida(P_inc: float, gamma_L: complex) -> float:
    """Potência média refletida P_ref = P_inc·|Γ_L|² (W)."""
    return P_inc * abs(gamma_L) ** 2


def perda_de_retorno_db(gamma_L: complex) -> float:
    """
    Perda de retorno RL = −20·log₁₀|Γ_L| (dB).

    Quanto maior, menor a potência refletida. RL = ∞ para casamento perfeito.
    """
    if abs(gamma_L) == 0:
        return math.inf
    return -20.0 * math.log10(abs(gamma_L))  # ex.: |Γ| = 0,5 → RL ≈ 6 dB


def perda_por_descasamento_db(gamma_L: complex) -> float:
    """
    Perda por descasamento ML = −10·log₁₀(1 − |Γ_L|²) (dB).

    Quantifica a potência que deixa de ser entregue à carga por causa do descasamento.
    Para |Γ_L| = 1 (carga reativa pura, sem absorção) retorna ∞.
    """
    fator = 1.0 - abs(gamma_L) ** 2
    if fator <= 0.0:
        return math.inf
    return -10.0 * math.log10(fator)


def eficiencia_transmissao(P_L: float, P_in: float) -> float:
    """Eficiência de transmissão η_P = 100·P_L/P_in (%)."""
    _exigir_positivo("P_in", P_in)
    return 100.0 * P_L / P_in


# ===========================================================================
# TÓPICO 7 — Linha terminada: circuito completo (gerador + LT + carga)
# ===========================================================================

def coeficiente_reflexao(ZL: complex, Z0: complex) -> complex:
    """
    Coeficiente de reflexão na carga Γ_L = (Z_L − Z₀)/(Z_L + Z₀).

    Γ_L = 0 → casamento; Γ_L = 1 → circuito aberto; Γ_L = −1 → curto.
    """
    denom = ZL + Z0
    if abs(denom) == 0:
        raise ValueError("Z_L + Z₀ = 0: coeficiente de reflexão indefinido.")
    return (ZL - Z0) / denom


def impedancia_entrada(Z0: complex, ZL: complex, gamma_l: complex) -> complex:
    """
    Impedância de entrada Z_in = Z₀·(Z_L + Z₀·tanh γl) / (Z₀ + Z_L·tanh γl).

    Parâmetro ``gamma_l`` é o produto γ·l (adimensional), que combina
    atenuação e fase ao longo de toda a linha.
    """
    t = cmath.tanh(gamma_l)
    denom = Z0 + ZL * t
    if abs(denom) == 0:
        raise ValueError("Denominador nulo em Z_in: a linha está em ressonância com a carga.")
    return Z0 * (ZL + Z0 * t) / denom


def impedancia_entrada_sem_perdas(Z0: float, ZL: complex, beta_l: float) -> complex:
    """
    Versão sem perdas: Z_in = Z₀·(Z_L + jZ₀·tan βl) / (Z₀ + jZ_L·tan βl).

    Entradas:
        Z0: impedância característica real (Ω).
        ZL: impedância de carga (Ω).
        beta_l: fase total βl (rad).
    Saída:
        Z_in complexa (Ω).
    """
    t = math.tan(beta_l)
    denom = Z0 + 1j * ZL * t
    if abs(denom) == 0:
        raise ValueError("Denominador nulo em Z_in sem perdas.")
    return Z0 * (ZL + 1j * Z0 * t) / denom


def gamma_entrada(gamma_L: complex, gamma_l: complex) -> complex:
    """
    Coeficiente de reflexão na entrada: Γ_in = Γ_L·e^{−2γl}.

    A reflexão percorre a linha duas vezes (ida e volta), acumulando 2γl.
    """
    return gamma_L * cmath.exp(-2.0 * gamma_l)


@dataclass(frozen=True)
class ResultadoCircuito:
    """Resultados do circuito completo gerador → linha → carga."""

    gamma_L: complex
    gamma_in: complex
    Z_in: complex
    V_in: complex       # tensão de entrada (pico)
    I_in: complex       # corrente de entrada (pico)
    V0_mais: complex    # amplitude da onda incidente referida à carga (pico)
    V_L: complex        # tensão na carga (pico)
    I_L: complex        # corrente na carga (pico)
    P_inc: float        # potência incidente na carga (W)
    P_in: float         # potência média na entrada (W)
    P_L: float          # potência média na carga (W)
    eficiencia: float   # η_P (%)


def circuito_linha_terminada(
    Vg: float,
    Zg: complex,
    Z0: complex,
    gamma_l: complex,
    ZL: complex,
    valor_pico: bool = True,
) -> ResultadoCircuito:
    """
    Resolve o circuito completo: gerador (V_g, Z_g) → linha (Z₀, γl) → carga Z_L.

    Passos:
        1. Γ_L, Γ_in e Z_in (impedância vista pelo gerador).
        2. Divisor de tensão no gerador: V_in = V_g·Z_in / (Z_g + Z_in).
        3. Da tensão de entrada obtém-se V₀⁺ pela relação
           V_in = V₀⁺·(e^{γl} + Γ_L·e^{−γl}).
        4. Tensão e corrente na carga e potências.

    Entradas:
        Vg: amplitude do gerador (V). Se ``valor_pico`` for False, é valor eficaz (RMS).
        Zg: impedância interna do gerador (Ω).
        Z0: impedância característica (Ω).
        gamma_l: produto γ·l (adimensional).
        ZL: impedância de carga (Ω).
        valor_pico: indica se ``Vg`` é de pico.
    Saída:
        ``ResultadoCircuito``.
    """
    Vg_pico = Vg if valor_pico else Vg * math.sqrt(2.0)
    GL = coeficiente_reflexao(ZL, Z0)
    Gin = gamma_entrada(GL, gamma_l)
    Zin = impedancia_entrada(Z0, ZL, gamma_l)

    # Divisor de tensão entre Z_g e Z_in. Usamos V_g/(Z_g+Z_in) para a corrente,
    # evitando divisão por Z_in (que pode ser zero em linhas de λ/2 com carga curta).
    denom_g = Zg + Zin
    if abs(denom_g) == 0:
        raise ValueError("Z_g + Z_in = 0: circuito indefinido.")
    V_in = Vg_pico * Zin / denom_g
    I_in = Vg_pico / denom_g

    # Resolve V₀⁺ a partir de V_in = V₀⁺·(e^{γl} + Γ_L·e^{−γl}).
    fator = cmath.exp(gamma_l) + GL * cmath.exp(-gamma_l)
    if abs(fator) == 0:
        raise ValueError("Não foi possível determinar V₀⁺ (fator de propagação nulo).")
    V0p = V_in / fator
    Y0 = 1.0 / Z0
    V_L = V0p * (1.0 + GL)
    I_L = Y0 * V0p * (1.0 - GL)

    P_in = potencia_media(V_in, I_in)
    P_L = potencia_media(V_L, I_L)
    P_inc = potencia_incidente(V0p, Z0)
    return ResultadoCircuito(
        gamma_L=GL,
        gamma_in=Gin,
        Z_in=Zin,
        V_in=V_in,
        I_in=I_in,
        V0_mais=V0p,
        V_L=V_L,
        I_L=I_L,
        P_inc=P_inc,
        P_in=P_in,
        P_L=P_L,
        eficiencia=eficiencia_transmissao(P_L, P_in) if P_in > 0 else 0.0,
    )


# ===========================================================================
# TÓPICO 8 — ROE (COE), posições de máximos e mínimos, problema inverso e
#            terminações especiais
# ===========================================================================

def coe_de_gamma(modulo_gamma: float) -> float:
    """
    Coeficiente de onda estacionária COE = (1 + |Γ|)/(1 − |Γ|).

    COE é a razão entre |V|_max e |V|_min. COE = 1 indica casamento perfeito.
    """
    if not 0.0 <= modulo_gamma < 1.0:
        raise ValueError("|Γ| deve estar no intervalo [0, 1) para calcular o COE.")
    return (1.0 + modulo_gamma) / (1.0 - modulo_gamma)


def gamma_de_coe(coe: float) -> float:
    """Módulo do coeficiente de reflexão |Γ| = (COE − 1)/(COE + 1)."""
    if coe < 1.0:
        raise ValueError("O COE deve ser maior ou igual a 1.")
    return (coe - 1.0) / (coe + 1.0)


def impedancias_max_min(Z0: float, coe: float) -> tuple[float, float]:
    """
    Impedâncias nos pontos de tensão máxima e mínima de uma linha sem perdas.

    Z_max = Z₀·COE e Z_min = Z₀/COE. Ambas são reais, pois nesses pontos
    as ondas incidente e refletida estão em fase (máximo) ou em oposição (mínimo).
    """
    return Z0 * coe, Z0 / coe


@dataclass(frozen=True)
class PosicoesOndaEstacionaria:
    """Posições de máximos e mínimos de tensão medidas a partir da carga."""

    d_max_m: float      # distância da carga até o 1º máximo (m)
    d_min_m: float      # distância da carga até o 1º mínimo (m)
    d_max_lambda: float  # d_max em múltiplos de λ
    d_min_lambda: float  # d_min em múltiplos de λ


def posicoes_maximos_minimos(gamma_L: complex, lambda_m: float) -> PosicoesOndaEstacionaria:
    """
    Posições do primeiro máximo e do primeiro mínimo de |V| a partir da carga.

    Para linha sem perdas, |V(d)| = |V₀⁺|·|1 + Γ_L·e^{−2jβd}|. O módulo
    é máximo quando a fase θ − 2βd = 0 (mód 2π) e mínimo quando vale π.
    Com θ = ∠Γ_L:

        d_max/λ = (θ mod 2π) / (4π)
        d_min/λ = ((θ − π) mod 2π) / (4π)

    Entrada:
        gamma_L: coeficiente de reflexão na carga.
        lambda_m: comprimento de onda λ (m).
    Saída:
        ``PosicoesOndaEstacionaria``.
    """
    _exigir_positivo("λ", lambda_m)
    if abs(gamma_L) < _TOL:
        raise ValueError("Linha casada (|Γ| ≈ 0): não existem máximos ou mínimos de onda estacionária.")
    theta = cmath.phase(gamma_L)
    dmax_l = (theta % (2.0 * math.pi)) / (4.0 * math.pi)
    dmin_l = ((theta - math.pi) % (2.0 * math.pi)) / (4.0 * math.pi)
    return PosicoesOndaEstacionaria(
        d_max_m=dmax_l * lambda_m,
        d_min_m=dmin_l * lambda_m,
        d_max_lambda=dmax_l,
        d_min_lambda=dmin_l,
    )


def max_entrada_a_partir_do_gerador(d_max_m: float, l_m: float, lambda_m: float) -> float:
    """
    Distância da extremidade de entrada (gerador) até o primeiro máximo de tensão.

    Os máximos ocorrem a cada λ/2. O primeiro encontrado a partir do gerador
    é o que está a (l − d_max) módulo λ/2 do gerador.

    Entradas:
        d_max_m: distância da carga ao primeiro máximo (m).
        l_m: comprimento da linha (m).
        lambda_m: comprimento de onda (m).
    Saída:
        z_max,in em metros.
    """
    _exigir_positivo("λ", lambda_m)
    return (l_m - d_max_m) % (lambda_m / 2.0)


def extremos_de_tensao_e_corrente(V0_mais_mod: float, gamma_L: complex, Z0: float) -> dict[str, float]:
    """
    Envoltórias máximas e mínimas de |V| e |I| em linha sem perdas.

    |V|_max = |V₀⁺|·(1 + |Γ|),  |V|_min = |V₀⁺|·(1 − |Γ|)
    |I|_max = |V₀⁺|/Z₀·(1 + |Γ|), |I|_min = |V₀⁺|/Z₀·(1 − |Γ|)

    Entradas:
        V0_mais_mod: |V₀⁺| (V).
        gamma_L: coeficiente de reflexão na carga.
        Z0: impedância característica (Ω).
    Saída:
        dicionário com as quatro envoltórias.
    """
    g = abs(gamma_L)
    v_max = V0_mais_mod * (1.0 + g)
    v_min = V0_mais_mod * (1.0 - g)
    return {
        "V_max": v_max,
        "V_min": v_min,
        "I_max": v_max / Z0,
        "I_min": v_min / Z0,
    }


# ----- Problema inverso -------------------------------------------------------

def zl_a_partir_de_zin(Z_in: complex, Z0: complex, gamma_l: complex) -> complex:
    """
    Problema inverso (método 1): obtém Z_L a partir de Z_in.

    Inverte a relação Z_in = Z₀·(Z_L + Z₀·t)/(Z₀ + Z_L·t), com t = tanh γl:

        Z_L = Z₀·(Z_in − Z₀·t) / (Z₀ − Z_in·t)
    """
    t = cmath.tanh(gamma_l)
    denom = Z0 - Z_in * t
    if abs(denom) == 0:
        raise ValueError("Não é possível inverter: Z₀ − Z_in·tanh(γl) = 0.")
    return Z0 * (Z_in - Z0 * t) / denom


def gamma_L_slotted_line(coe: float, d_min_m: float, lambda_m: float) -> complex:
    """
    Problema inverso (método 2, linha com fenda / slotted line).

    Conhecidos COE e a posição do primeiro mínimo (a partir da carga),
    determina Γ_L:

        |Γ_L| = (COE − 1)/(COE + 1)
        θ = π + 4π·(d_min/λ)  (mód 2π)

    Entradas:
        coe: coeficiente de onda estacionária.
        d_min_m: distância da carga ao primeiro mínimo (m).
        lambda_m: comprimento de onda λ (m).
    Saída:
        Γ_L complexo.
    """
    _exigir_positivo("λ", lambda_m)
    modulo = gamma_de_coe(coe)
    theta = math.pi + 4.0 * math.pi * (d_min_m / lambda_m)
    return cmath.rect(modulo, theta)


def zl_a_partir_de_gamma(gamma_L: complex, Z0: complex) -> complex:
    """
    Z_L = Z₀·(1 + Γ_L)/(1 − Γ_L) (inverso de ``coeficiente_reflexao``).

    Levanta ValueError para Γ_L = 1 (carga em aberto, Z_L infinita).
    """
    denom = 1.0 - gamma_L
    if abs(denom) < _TOL:
        raise ValueError("Γ_L = 1 corresponde a circuito aberto (Z_L infinita).")
    return Z0 * (1.0 + gamma_L) / denom


# ----- Terminações especiais --------------------------------------------------

TERMINACOES_ESPECIAIS: tuple[str, ...] = (
    "curto",          # Z_L = 0
    "aberto",         # Z_L → ∞
    "casada",         # Z_L = Z₀
    "meia_onda",      # trecho de λ/2: Z_in = Z_L
    "quarto_onda",    # transformador de λ/4: Z_in = Z₀²/Z_L
)


def simular_terminacao_especial(
    tipo: str, Z0: float, l_lambda: float, ZL: Optional[complex] = None
) -> dict[str, complex]:
    """
    Simulador rápido de terminações especiais em linha sem perdas.

    Entradas:
        tipo: um de ``TERMINACOES_ESPECIAIS``.
        Z0: impedância característica (Ω).
        l_lambda: comprimento elétrico l/λ (adimensional).
        ZL: carga, usada em "meia_onda" e "quarto_onda" (Ω).
    Saída:
        dicionário com "Z_L", "Z_in" e "Gamma_L".
    """
    if tipo not in TERMINACOES_ESPECIAIS:
        raise ValueError(f"Terminação desconhecida: '{tipo}'.")
    beta_l = 2.0 * math.pi * l_lambda

    if tipo == "curto":
        ZL_val: complex = 0j
        Zin = 1j * Z0 * math.tan(beta_l)               # Z_in = jZ₀ tan βl
    elif tipo == "aberto":
        ZL_val = complex(math.inf, 0.0)
        tan_v = math.tan(beta_l)
        Zin = complex(0.0, -Z0 / tan_v) if abs(tan_v) > _TOL else complex(math.inf, 0.0)
    elif tipo == "casada":
        ZL_val = complex(Z0, 0.0)
        Zin = complex(Z0, 0.0)
    elif tipo == "meia_onda":
        if ZL is None:
            raise ValueError("Informe Z_L para o trecho de λ/2.")
        ZL_val = ZL
        Zin = impedancia_entrada_sem_perdas(Z0, ZL, beta_l)
    else:  # quarto_onda
        if ZL is None:
            raise ValueError("Informe Z_L para o transformador de λ/4.")
        ZL_val = ZL
        Zin = complex(math.inf, 0.0) if ZL == 0 else (Z0 * Z0) / ZL

    # Carga aberta: Z_L → ∞ implica Γ_L = (∞ − Z₀)/(∞ + Z₀) = 1.
    if tipo == "aberto":
        gamma_L = 1.0 + 0j
    else:
        gamma_L = coeficiente_reflexao(ZL_val, Z0)
    return {"Z_L": ZL_val, "Z_in": Zin, "Gamma_L": gamma_L}


# ===========================================================================
# TÓPICO 9 — Perfil de envoltória ao longo da linha (para o gráfico)
# ===========================================================================

def perfil_envoltoria(
    V0_mais: complex,
    gamma_L: complex,
    gamma: complex,
    Y0: complex,
    l_m: float,
    n_pontos: int = 400,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Calcula |V(d)| e |I(d)| em uma malha de ``n_pontos`` entre d = 0 e d = l.

    Usa V₀⁻ = Γ_L·V₀⁺ e as expressões de ``tensao_fasorial`` e
    ``corrente_fasorial``. Os resultados são prontos para plotagem.

    Entradas:
        V0_mais: amplitude complexa incidente na carga (V).
        gamma_L: coeficiente de reflexão na carga.
        gamma: constante de propagação (1/m).
        Y0: admitância característica (S).
        l_m: comprimento da linha (m).
        n_pontos: número de pontos da malha.
    Saída:
        (d, |V(d)|, |I(d)|), arrays NumPy.
    """
    _exigir_positivo("comprimento l", l_m)
    V0_menos = gamma_L * V0_mais
    d = np.linspace(0.0, l_m, n_pontos)
    v_abs = np.array([abs(tensao_fasorial(V0_mais, V0_menos, gamma, x)) for x in d])
    i_abs = np.array([abs(corrente_fasorial(V0_mais, V0_menos, Y0, gamma, x)) for x in d])
    return d, v_abs, i_abs
