"""
Aba da Unidade 1 — Linhas de Transmissão e Ondas (UFRN - DEE).

Organiza os 9 tópicos em um menu lateral. Cada tópico é uma calculadora
(subclasse de ``CalculadoraBase``) que:

1. declara seus campos de entrada (com unidades explícitas);
2. converte o texto digitado em números;
3. chama as funções de ``core.unidade1_calculos``;
4. devolve os resultados intermediários e finais em forma retangular e polar.

Nenhuma fórmula é escrita aqui: a interface apenas coleta entradas e exibe saídas.
"""

from __future__ import annotations

import math
import customtkinter as ctk
import numpy as np

from core import unidade1_calculos as u1
from ui.componentes import (
    CARD, CARD_CLARO, DESTAQUE, DESTAQUE_HOVER, FUNDO, TEXTO, TEXTO_SUAVE,
    Campo, CalculadoraBase, Secao, fmt, fmt_c, fmt_u,
)

# Mapeia o nome exibido na interface para o código aceito por ``simular_terminacao_especial``.
_TIPOS_TERMINACAO: dict[str, str] = {
    "Curto-circuito": "curto",
    "Circuito aberto": "aberto",
    "Carga casada": "casada",
    "Trecho de λ/2": "meia_onda",
    "Transformador de λ/4": "quarto_onda",
}


def _texto_complexo(z: complex) -> str:
    """Escreve um complexo em forma que ``parse_complexo`` reconhece (ex.: 30+20j)."""
    sinal = "+" if z.imag >= 0 else "-"
    return f"{z.real:.8g}{sinal}{abs(z.imag):.8g}j"


# ===========================================================================
# TÓPICO 1 — Propagação de ondas eletromagnéticas em meios
# ===========================================================================

class PropagacaoMeio(CalculadoraBase):
    """Propagação de uma onda plana: γ, α, β, η, v_p, λ, δ_s e classificação do meio."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="1 · Propagação de ondas eletromagnéticas em meios",
            descricao="",
            campos=[
                Campo("eps_r", "Permissividade relativa εr", "adim.", "real", "2.25"),
                Campo("mu_r", "Permeabilidade relativa μr", "adim.", "real", "1"),
                Campo("sigma", "Condutividade σ do meio", "S/m", "real", "1e-5"),
                Campo("f", "Frequência f", "Hz", "real", "1e9"),
            ],
            exemplo={"eps_r": "2.25", "mu_r": "1", "sigma": "1e-5", "f": "1e9"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        eps_r = self.real(valores, "eps_r")
        mu_r = self.real(valores, "mu_r")
        sigma = self.real(valores, "sigma")
        f = self.real(valores, "f")
        r = u1.analisar_propagacao_meio(eps_r, mu_r, sigma, f)
        omega = u1.frequencia_angular(f)
        return [
            ("1. Dados intermediários", [
                ("ω = 2πf", fmt_u(omega, "rad/s")),
                ("ε = εr·ε₀", fmt_u(u1.permissividade(eps_r), "F/m")),
                ("μ = μr·μ₀", fmt_u(u1.permeabilidade(mu_r), "H/m")),
                ("tan δ = σ/(ωε)", fmt(r.tan_delta)),
                ("Classificação do meio", r.classificacao),
            ]),
            ("2. Resultados", [
                ("γ = α + jβ", fmt_c(r.gamma) + " (1/m)"),
                ("α (atenuação)", f"{fmt_u(r.alpha_np_m, 'Np/m')}  =  {fmt_u(r.alpha_db_m, 'dB/m')}"),
                ("β (fase)", fmt_u(r.beta, "rad/m")),
                ("η (impedância intrínseca)", fmt_c(r.eta) + " Ω"),
                ("v_p (velocidade de fase)", fmt_u(r.vp, "m/s")),
                ("λ (comprimento de onda)", fmt_u(r.lambda_m, "m")),
                ("δs (profundidade pelicular)",
                 fmt_u(r.delta_s, "m") if r.delta_s else "não aplicável (σ = 0)"),
            ]),
        ]


# ===========================================================================
# TÓPICO 2 — LT com parâmetros distribuídos
# ===========================================================================

class LTDistribuida(CalculadoraBase):
    """Análise de uma LT dados R', L', G', C', f e l."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="2 · Linha de transmissão com parâmetros distribuídos",
            descricao="",
            campos=[
                Campo("R", "Resistência série R'", "Ω/m", "real", "0.1"),
                Campo("L", "Indutância L'", "H/m", "real", "250e-9"),
                Campo("G", "Condutância em derivação G'", "S/m", "real", "1e-6"),
                Campo("C", "Capacitância C'", "F/m", "real", "100e-12"),
                Campo("f", "Frequência f", "Hz", "real", "1e6"),
                Campo("l", "Comprimento físico l", "m", "real", "50"),
            ],
            exemplo={"R": "0.1", "L": "250e-9", "G": "1e-6", "C": "100e-12", "f": "1e6", "l": "50"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        R, L, G, C = (self.real(valores, k) for k in ("R", "L", "G", "C"))
        f = self.real(valores, "f")
        l_m = self.real(valores, "l")
        r = u1.analisar_lt_parametros_distribuidos(R, L, G, C, f, l_m)
        omega = u1.frequencia_angular(f)
        return [
            ("1. Impedâncias por metro", [
                ("ω", fmt_u(omega, "rad/s")),
                ("Z' = R' + jωL'", fmt_c(complex(R, omega * L)) + " Ω/m"),
                ("Y' = G' + jωC'", fmt_c(complex(G, omega * C)) + " S/m"),
            ]),
            ("2. Propagação e impedância característica", [
                ("γ = √(Z'·Y') = α + jβ", fmt_c(r.gamma) + " (1/m)"),
                ("Z₀ = √(Z'/Y')", fmt_c(r.z0) + " Ω"),
                ("Y₀ = 1/Z₀", fmt_c(r.y0) + " S"),
                ("α", f"{fmt_u(r.alpha_np_m, 'Np/m')}  =  {fmt_u(r.alpha_db_m, 'dB/m')}"),
                ("β", fmt_u(r.beta, "rad/m")),
                ("v_p = ω/β", fmt_u(r.vp, "m/s")),
                ("λ = 2π/β", fmt_u(r.lambda_m, "m")),
            ]),
            ("3. Critério de linha longa", [
                ("l / λ", f"{r.l_lambda:.4g}"),
                ("Linha eletricamente longa?",
                 "Sim (l ≥ λ/10): reflexões e fase devem ser consideradas"
                 if r.eletricamente_longa else
                 "Não (l < λ/10): pode ser tratada como curta"),
            ]),
        ]


# ===========================================================================
# TÓPICO 3 — Coaxial e bifilar
# ===========================================================================

class CoaxialBifilar(CalculadoraBase):
    """Geometria → parâmetros primários (R', L', G', C') → γ, Z₀, v_p, λ."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="3 · Linhas coaxiais e bifilares",
            descricao="",
            campos=[
                Campo("tipo", "Tipo de linha", "", "opcoes", opcoes=("Coaxial", "Bifilar")),
                Campo("a", "Raio a (condutor interno ou fio)", "m", "real", "0.0005"),
                Campo("b", "Raio b (coaxial) ou separação D (bifilar)", "m", "real", "0.002"),
                Campo("sigma_c", "Condutividade dos condutores σc", "S/m", "real", "5.8e7"),
                Campo("eps_r", "Permissividade relativa εr", "adim.", "real", "2.25"),
                Campo("mu_r", "Permeabilidade relativa μr", "adim.", "real", "1"),
                Campo("sigma_d", "Condutividade do dielétrico σd", "S/m", "real", "1e-7"),
                Campo("tan_delta", "tan δ do dielétrico (opcional)", "adim.", "real", ""),
                Campo("f", "Frequência f", "Hz", "real", "1e8"),
                Campo("l", "Comprimento físico l", "m", "real", "10"),
            ],
            exemplo={"tipo": "Coaxial", "a": "0.0005", "b": "0.002", "sigma_c": "5.8e7",
                     "eps_r": "2.25", "mu_r": "1", "sigma_d": "1e-7", "tan_delta": "",
                     "f": "1e8", "l": "10"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        tipo = self.opcao(valores, "tipo")
        a = self.real(valores, "a")
        b = self.real(valores, "b")
        sigma_c = self.real(valores, "sigma_c")
        eps_r = self.real(valores, "eps_r")
        mu_r = self.real(valores, "mu_r")
        f = self.real(valores, "f")
        l_m = self.real(valores, "l")
        texto_tan = valores.get("tan_delta", "").strip()
        tan_delta = self.real(valores, "tan_delta") if texto_tan else None
        sigma_d = None if tan_delta is not None else self.real(valores, "sigma_d")

        if tipo == "Coaxial":
            p, lt = u1.analisar_coaxial(a, b, sigma_c, eps_r, mu_r, f, l_m, sigma_d, tan_delta)
            fator = ("ln(b/a)", math.log(b / a))
        else:
            p, lt = u1.analisar_bifilar(a, b, sigma_c, eps_r, mu_r, f, l_m, sigma_d, tan_delta)
            fator = ("arccosh(D/2a)", math.acosh(b / (2 * a)))

        return [
            ("1. Parâmetros primários por metro", [
                (fator[0], f"{fator[1]:.6g}"),
                ("R_s (resistência superficial)", fmt_u(p.rs, "Ω/□")),
                ("R' (série)", fmt_u(p.R, "Ω/m")),
                ("L' (indutância)", fmt_u(p.L, "H/m")),
                ("G' (condutância)", fmt_u(p.G, "S/m")),
                ("C' (capacitância)", fmt_u(p.C, "F/m")),
            ]),
            ("2. Análise da linha (encadeada com o tópico 2)", [
                ("Z₀", fmt_c(lt.z0) + " Ω"),
                ("γ = α + jβ", fmt_c(lt.gamma) + " (1/m)"),
                ("α", f"{fmt_u(lt.alpha_np_m, 'Np/m')}  =  {fmt_u(lt.alpha_db_m, 'dB/m')}"),
                ("v_p", fmt_u(lt.vp, "m/s")),
                ("λ", fmt_u(lt.lambda_m, "m")),
                ("l / λ", f"{lt.l_lambda:.4g}"),
            ]),
        ]


# ===========================================================================
# TÓPICO 4 — Fasores e instantâneos
# ===========================================================================

class Fasores(CalculadoraBase):
    """V(d), I(d) fasoriais e v(t), i(t) instantâneos em qualquer ponto da linha."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="4 · Ondas harmônicas no tempo em uma LT",
            descricao="",
            campos=[
                Campo("V0p", "Onda incidente V₀⁺ (amplitude na carga)", "V", "complexo", "10<0"),
                Campo("GL", "Coeficiente de reflexão Γ_L", "adim.", "complexo", "0.3<120"),
                Campo("alpha", "Atenuação α", "Np/m", "real", "0.02"),
                Campo("beta", "Constante de fase β", "rad/m", "real", "2.0"),
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("ref", "Referência da posição", "", "opcoes",
                      opcoes=("d — a partir da carga", "z — a partir do gerador")),
                Campo("pos", "Posição", "m", "real", "1.2"),
                Campo("l", "Comprimento l (só se usar z)", "m", "real", "5"),
                Campo("f", "Frequência f", "Hz", "real", "1e6"),
                Campo("t", "Instante t", "s", "real", "2.5e-7"),
            ],
            exemplo={"V0p": "10<0", "GL": "0.3<120", "alpha": "0.02", "beta": "2.0",
                     "Z0": "50", "ref": "d — a partir da carga", "pos": "1.2", "l": "5",
                     "f": "1e6", "t": "2.5e-7"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        V0p = self.complexo(valores, "V0p")
        GL = self.complexo(valores, "GL")
        alpha = self.real(valores, "alpha")
        beta = self.real(valores, "beta")
        Z0 = self.complexo(valores, "Z0")
        pos = self.real(valores, "pos")
        f = self.real(valores, "f")
        t = self.real(valores, "t")

        if self.opcao(valores, "ref").startswith("z"):
            l_m = self.real(valores, "l")
            d = u1.distancia_gerador_para_carga(l_m, pos)
        else:
            d = pos
            if d < 0:
                raise ValueError("A posição d não pode ser negativa.")

        gamma = complex(alpha, beta)
        V0m = GL * V0p
        Y0 = 1.0 / Z0
        V = u1.tensao_fasorial(V0p, V0m, gamma, d)
        I = u1.corrente_fasorial(V0p, V0m, Y0, gamma, d)
        omega = u1.frequencia_angular(f)
        vt = u1.valor_instantaneo(V, omega, t)
        it = u1.valor_instantaneo(I, omega, t)
        fase_v = math.degrees(np.angle(V))
        fase_i = math.degrees(np.angle(I))
        return [
            ("1. Fasores na posição escolhida", [
                ("d (a partir da carga)", fmt_u(d, "m")),
                ("V₀⁻ = Γ_L·V₀⁺", fmt_c(V0m) + " V"),
                ("V(d)", fmt_c(V) + " V"),
                ("I(d) = Y₀(V₀⁺e^{γd} − V₀⁻e^{−γd})", fmt_c(I) + " A"),
                ("Impedância local V/I", fmt_c(V / I) + " Ω"),
            ]),
            ("2. Expressões instantâneas (ω = 2πf)", [
                ("ω", fmt_u(omega, "rad/s")),
                ("v(d,t)", f"{fmt(abs(V))}·cos(ωt {fase_v:+.2f}°)  →  v(t) = {fmt(vt)} V"),
                ("i(d,t)", f"{fmt(abs(I))}·cos(ωt {fase_i:+.2f}°)  →  i(t) = {fmt(it)} A"),
            ]),
        ]


# ===========================================================================
# TÓPICO 5 — Sem perdas, baixas perdas e distorção mínima
# ===========================================================================

class SemPerdasDistorcaoMinima(CalculadoraBase):
    """Modos de linha sem perdas, aproximação de baixas perdas e distorção mínima."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="5 · Linhas sem perdas, baixas perdas e distorção mínima",
            descricao="",
            campos=[
                Campo("R", "Resistência série R'", "Ω/m", "real", "0.2"),
                Campo("L", "Indutância L'", "H/m", "real", "1e-6"),
                Campo("G", "Condutância G'", "S/m", "real", "2e-4"),
                Campo("C", "Capacitância C'", "F/m", "real", "1e-9"),
                Campo("f", "Frequência f", "Hz", "real", "1e6"),
            ],
            exemplo={"R": "0.2", "L": "1e-6", "G": "2e-4", "C": "1e-9", "f": "1e6"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        R, L, G, C = (self.real(valores, k) for k in ("R", "L", "G", "C"))
        f = self.real(valores, "f")
        if R == 0 and G == 0:
            # Linha sem perdas: fórmulas diretas, sem necessidade de γ complexa.
            Z0 = u1.impedancia_caracteristica_sem_perdas(L, C)
            vp = u1.velocidade_fase_sem_perdas(L, C)
            beta = u1.beta_sem_perdas(f, vp)
            return [("1. Linha sem perdas (R' = G' = 0)", [
                ("Z₀ = √(L'/C')", fmt_u(Z0, "Ω")),
                ("v_p = 1/√(L'C')", fmt_u(vp, "m/s")),
                ("β = ω/v_p", fmt_u(beta, "rad/m")),
                ("λ = v_p/f", fmt_u(vp / f, "m")),
                ("α", "0 Np/m (sem perdas)"),
            ])]

        ok = u1.verificar_heaviside(R, L, G, C)
        R_req = u1.r_para_heaviside(L, C, G)
        G_req = u1.g_para_heaviside(R, L, C)
        gamma = u1.gamma_linha(R, L, G, C, f)
        z0 = u1.impedancia_caracteristica(R, L, G, C, f)
        alpha_exata = gamma.real
        alpha_aprox = u1.atenuacao_baixas_perdas(R, G, z0.real)
        secoes: list[Secao] = [
            ("1. Condição de distorção mínima (R'C' = G'L')", [
                ("Situação", "SATISFEITA — distorção mínima" if ok else "NÃO satisfeita — há distorção"),
                ("R' necessário (com G', L', C')", fmt_u(R_req, "Ω/m")),
                ("G' necessário (com R', L', C')", fmt_u(G_req, "S/m")),
            ]),
            ("2. Atenuação", [
                ("α exata = Re{γ}", fmt_u(alpha_exata, "Np/m")),
                ("α aprox. baixas perdas = R'/2Z₀ + G'Z₀/2", fmt_u(alpha_aprox, "Np/m")),
            ]),
        ]
        if ok:
            secoes.append(("3. Distorção mínima (exata)", [
                ("α = √(R'G')", fmt_u(u1.atenuacao_heaviside_exata(R, G), "Np/m")),
                ("Z₀ = √(L'/C')", fmt_c(z0) + " Ω"),
            ]))
        return secoes


# ===========================================================================
# TÓPICO 6 — Transmissão de potência
# ===========================================================================

class Potencia(CalculadoraBase):
    """Potências incidente, refletida e na carga; perdas de retorno e de descasamento."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="6 · Transmissão de potência",
            descricao="",
            campos=[
                Campo("V0p", "Módulo da onda incidente |V₀⁺|", "V", "real", "5"),
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("GL", "Coeficiente de reflexão Γ_L", "adim.", "complexo", "0.3333"),
            ],
            exemplo={"V0p": "5", "Z0": "50", "GL": "0.3333"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        V0p = self.real(valores, "V0p")
        Z0 = self.complexo(valores, "Z0")
        GL = self.complexo(valores, "GL")
        p_inc = u1.potencia_incidente(V0p, Z0)
        p_ref = u1.potencia_refletida(p_inc, GL)
        p_L = p_inc - p_ref
        secoes: list[Secao] = [
            ("1. Potências médias na carga", [
                ("P_inc = |V₀⁺|²/(2Z₀)", fmt_u(p_inc, "W")),
                ("P_ref = P_inc·|Γ_L|²", fmt_u(p_ref, "W")),
                ("P_L = P_inc − P_ref", fmt_u(p_L, "W")),
            ]),
            ("2. Perdas", [
                ("Perda de retorno RL = −20·log|Γ_L|", f"{u1.perda_de_retorno_db(GL):.4g} dB"),
                ("Perda por descasamento ML = −10·log(1−|Γ_L|²)",
                 f"{u1.perda_por_descasamento_db(GL):.4g} dB"),
            ]),
        ]
        return secoes


# ===========================================================================
# TÓPICO 7 — Linha terminada: circuito completo
# ===========================================================================

class CircuitoCompleto(CalculadoraBase):
    """Gerador (Vg, Zg) + linha (Z₀, γl) + carga Z_L: todas as tensões, correntes e potências."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="7 · Linha terminada e circuito completo (gerador + LT + carga)",
            descricao="",
            campos=[
                Campo("Vg", "Tensão do gerador Vg", "V", "real", "10"),
                Campo("tipo_v", "Vg é valor de", "", "opcoes", opcoes=("pico", "RMS")),
                Campo("Zg", "Impedância do gerador Zg", "Ω", "complexo", "50"),
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("l_lambda", "Comprimento elétrico l/λ", "", "real", "0.3"),
                Campo("alpha_l", "Atenuação total α·l", "Np", "real", "0"),
                Campo("ZL", "Impedância de carga Z_L", "Ω", "complexo", "40+30j"),
            ],
            exemplo={"Vg": "10", "tipo_v": "pico", "Zg": "50", "Z0": "50",
                     "l_lambda": "0.3", "alpha_l": "0", "ZL": "40+30j"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        Vg = self.real(valores, "Vg")
        Zg = self.complexo(valores, "Zg")
        Z0 = self.complexo(valores, "Z0")
        l_lam = self.real(valores, "l_lambda")
        alpha_l = self.real(valores, "alpha_l")
        ZL = self.complexo(valores, "ZL")
        gamma_l = complex(alpha_l, 2.0 * math.pi * l_lam)  # γl = αl + j·2π·(l/λ)
        c = u1.circuito_linha_terminada(
            Vg, Zg, Z0, gamma_l, ZL, valor_pico=(self.opcao(valores, "tipo_v") == "pico"),
        )
        return [
            ("1. Reflexão", [
                ("γl = αl + j2π(l/λ)", fmt_c(gamma_l)),
                ("Γ_L = (Z_L − Z₀)/(Z_L + Z₀)", fmt_c(c.gamma_L)),
                ("Γ_in = Γ_L·e^{−2γl}", fmt_c(c.gamma_in)),
            ]),
            ("2. Impedâncias", [
                ("Z_in (vista pelo gerador)", fmt_c(c.Z_in) + " Ω"),
            ]),
            ("3. Tensões e correntes (pico)", [
                ("V_in", fmt_c(c.V_in) + " V"),
                ("I_in", fmt_c(c.I_in) + " A"),
                ("V₀⁺ (incidente na carga)", fmt_c(c.V0_mais) + " V"),
                ("V_L (na carga)", fmt_c(c.V_L) + " V"),
                ("I_L (na carga)", fmt_c(c.I_L) + " A"),
            ]),
            ("4. Potências médias", [
                ("P_inc (na carga)", fmt_u(c.P_inc, "W")),
                ("P_in (entrada)", fmt_u(c.P_in, "W")),
                ("P_L (carga)", fmt_u(c.P_L, "W")),
                ("Eficiência η_P", f"{c.eficiencia:.4g} %"),
            ]),
        ]


# ===========================================================================
# TÓPICO 8 — ROE, problema inverso e terminações especiais (sub-abas)
# ===========================================================================

class ROEPosicoes(CalculadoraBase):
    """COE, envoltórias, impedâncias e posições de máximos e mínimos de tensão."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="8a · Razão de onda estacionária (ROE/COE) e posições",
            descricao="",
            campos=[
                Campo("Z0", "Impedância característica Z₀ (real)", "Ω", "real", "50"),
                Campo("ZL", "Impedância de carga Z_L", "Ω", "complexo", "100"),
                Campo("V0", "Módulo de V₀⁺", "V", "real", "5"),
                Campo("lam", "Comprimento de onda λ", "m", "real", "1"),
                Campo("l", "Comprimento da linha l", "m", "real", "2"),
            ],
            exemplo={"Z0": "50", "ZL": "100", "V0": "5", "lam": "1", "l": "2"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        Z0 = self.real(valores, "Z0")
        ZL = self.complexo(valores, "ZL")
        V0 = self.real(valores, "V0")
        lam = self.real(valores, "lam")
        l_m = self.real(valores, "l")
        GL = u1.coeficiente_reflexao(ZL, Z0)
        modulo = abs(GL)
        if modulo >= 1.0 - 1e-12:
            raise ValueError("|Γ_L| = 1 (carga reativa pura, sem perdas): COE infinito, "
                             "a onda estacionária é total.")
        coe = u1.coe_de_gamma(modulo)
        pos = u1.posicoes_maximos_minimos(GL, lam)
        zmax, zmin = u1.impedancias_max_min(Z0, coe)
        env = u1.extremos_de_tensao_e_corrente(V0, GL, Z0)
        z_in = u1.max_entrada_a_partir_do_gerador(pos.d_max_m, l_m, lam)
        return [
            ("1. Coeficiente de reflexão", [
                ("Γ_L", fmt_c(GL)),
                ("|Γ_L|", f"{modulo:.6g}"),
            ]),
            ("2. Razão de onda estacionária", [
                ("COE = (1+|Γ|)/(1−|Γ|)", f"{coe:.6g}"),
                ("ROE (SWR)", f"{coe:.6g}"),
            ]),
            ("3. Envoltórias de tensão e corrente", [
                ("|V|_max", fmt_u(env["V_max"], "V")),
                ("|V|_min", fmt_u(env["V_min"], "V")),
                ("|I|_max", fmt_u(env["I_max"], "A")),
                ("|I|_min", fmt_u(env["I_min"], "A")),
            ]),
            ("4. Impedâncias nos extremos", [
                ("Z_max = Z₀·COE", fmt_u(zmax, "Ω")),
                ("Z_min = Z₀/COE", fmt_u(zmin, "Ω")),
            ]),
            ("5. Posições a partir da carga", [
                ("d_max (1º máximo de V)", f"{fmt_u(pos.d_max_m, 'm')}  =  {pos.d_max_lambda:.5g} λ"),
                ("d_min (1º mínimo de V)", f"{fmt_u(pos.d_min_m, 'm')}  =  {pos.d_min_lambda:.5g} λ"),
            ]),
            ("6. Posição a partir da entrada (gerador)", [
                ("z_max,in (1º máximo visto do gerador)", fmt_u(z_in, "m")),
            ]),
        ]


class InversoMetodo1(CalculadoraBase):
    """Problema inverso: obtém Z_L a partir de Z_in, Z₀ e γl."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="8b · Problema inverso — Método 1 (a partir de Z_in)",
            descricao="",
            campos=[
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("Zin", "Impedância de entrada Z_in medida", "Ω", "complexo", _ZIN_EXEMPLO),
                Campo("l_lambda", "Comprimento elétrico l/λ", "", "real", "0.3"),
                Campo("alpha_l", "Atenuação total α·l", "Np", "real", "0"),
            ],
            exemplo={"Z0": "50", "Zin": _ZIN_EXEMPLO, "l_lambda": "0.3", "alpha_l": "0"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        Z0 = self.complexo(valores, "Z0")
        Zin = self.complexo(valores, "Zin")
        gamma_l = complex(self.real(valores, "alpha_l"),
                          2.0 * math.pi * self.real(valores, "l_lambda"))
        ZL = u1.zl_a_partir_de_zin(Zin, Z0, gamma_l)
        GL = u1.coeficiente_reflexao(ZL, Z0)
        return [("Carga recuperada", [
            ("Z_L = Z₀(Z_in − Z₀t)/(Z₀ − Z_in·t),  t = tanh γl", fmt_c(ZL) + " Ω"),
            ("Γ_L correspondente", fmt_c(GL)),
            ("|Γ_L| / COE", f"{abs(GL):.6g}  /  {u1.coe_de_gamma(abs(GL)):.6g}"
             if abs(GL) < 1 else f"{abs(GL):.6g}  /  ∞"),
        ])]


class InversoMetodo2(CalculadoraBase):
    """Problema inverso: linha com fenda (COE + posição do 1º mínimo)."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="8c · Problema inverso — Método 2 (linha com fenda)",
            descricao="",
            campos=[
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("coe", "COE medido", "", "real", "2"),
                Campo("d_min", "Distância da carga ao 1º mínimo d_min", "m", "real", "0.25"),
                Campo("lam", "Comprimento de onda λ", "m", "real", "1"),
            ],
            exemplo={"Z0": "50", "coe": "2", "d_min": "0.25", "lam": "1"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        Z0 = self.complexo(valores, "Z0")
        coe = self.real(valores, "coe")
        d_min = self.real(valores, "d_min")
        lam = self.real(valores, "lam")
        GL = u1.gamma_L_slotted_line(coe, d_min, lam)
        ZL = u1.zl_a_partir_de_gamma(GL, Z0)
        return [("Carga recuperada", [
            ("|Γ_L| = (COE−1)/(COE+1)", f"{u1.gamma_de_coe(coe):.6g}"),
            ("Γ_L = |Γ|·e^{jθ}", fmt_c(GL)),
            ("Z_L = Z₀(1+Γ_L)/(1−Γ_L)", fmt_c(ZL) + " Ω"),
        ])]


class TerminacoesEspeciais(CalculadoraBase):
    """Simulador rápido: curto, aberto, casada, λ/2 e transformador de λ/4."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="8d · Simulador de terminações especiais",
            descricao="",
            campos=[
                Campo("tipo", "Terminação", "", "opcoes", opcoes=tuple(_TIPOS_TERMINACAO)),
                Campo("Z0", "Impedância característica Z₀", "Ω", "real", "50"),
                Campo("l_lambda", "Comprimento elétrico l/λ (curto, aberto, casada)", "", "real", "0.125"),
                Campo("ZL", "Carga Z_L (λ/2 e λ/4)", "Ω", "complexo", "100"),
            ],
            exemplo={"tipo": "Curto-circuito", "Z0": "50", "l_lambda": "0.125", "ZL": "100"},
        )

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        nome = self.opcao(valores, "tipo")
        codigo = _TIPOS_TERMINACAO[nome]
        Z0 = self.real(valores, "Z0")
        # O comprimento já está definido pelo nome da terminação em λ/2 e λ/4;
        # só curto, aberto e casada usam o l/λ digitado.
        l_lam = 0.5 if codigo == "meia_onda" else (
            0.25 if codigo == "quarto_onda" else self.real(valores, "l_lambda"))
        ZL = self.complexo(valores, "ZL") if codigo in ("meia_onda", "quarto_onda") else None
        r = u1.simular_terminacao_especial(codigo, Z0, l_lam, ZL)
        return [("Resultado", [
            ("Terminação", nome),
            ("Z_L", fmt_c(r["Z_L"]) if not math.isinf(r["Z_L"].real) else "∞ (aberto)"),
            ("Z_in = Z_entrada", fmt_c(r["Z_in"]) + " Ω"),
            ("Γ_L", fmt_c(r["Gamma_L"])),
        ])]


class Topico8(ctk.CTkFrame):
    """Agrupa as quatro calculadoras do tópico 8 em sub-abas."""

    def __init__(self, master):
        super().__init__(master, fg_color=FUNDO)
        abas = ctk.CTkTabview(
            self, fg_color=CARD, segmented_button_fg_color=CARD_CLARO,
            segmented_button_selected_color=DESTAQUE,
            segmented_button_selected_hover_color=DESTAQUE_HOVER,
            segmented_button_unselected_color=CARD_CLARO,
            text_color=TEXTO, corner_radius=14,
        )
        abas.pack(fill="both", expand=True, padx=8, pady=8)
        for nome, classe in (
            ("ROE e posições", ROEPosicoes),
            ("Inverso (Método 1)", InversoMetodo1),
            ("Inverso (Método 2)", InversoMetodo2),
            ("Terminações especiais", TerminacoesEspeciais),
        ):
            aba = abas.add(nome)
            classe(aba).pack(fill="both", expand=True)


# ===========================================================================
# TÓPICO 9 — Gráfico integrado da envoltória ao longo da linha
# ===========================================================================

class GraficoEnvoltoria(CalculadoraBase):
    """Gráfico interativo de |V(d)| e |I(d)| para 0 ≤ d ≤ l, com marcações."""

    def __init__(self, master):
        super().__init__(
            master,
            titulo="9 · Visualização gráfica da envoltória ao longo da linha",
            descricao="",
            campos=[
                Campo("Z0", "Impedância característica Z₀", "Ω", "complexo", "50"),
                Campo("ZL", "Impedância de carga Z_L", "Ω", "complexo", "80+40j"),
                Campo("V0", "Módulo de V₀⁺", "V", "real", "10"),
                Campo("alpha", "Atenuação α", "Np/m", "real", "0.01"),
                Campo("lam", "Comprimento de onda λ", "m", "real", "1"),
                Campo("l", "Comprimento da linha l", "m", "real", "2.5"),
            ],
            exemplo={"Z0": "50", "ZL": "80+40j", "V0": "10", "alpha": "0.01",
                     "lam": "1", "l": "2.5"},
            com_grafico=True,
        )
        self._perfil: tuple | None = None

    def executar(self, valores: dict[str, str]) -> list[Secao]:
        Z0 = self.complexo(valores, "Z0")
        ZL = self.complexo(valores, "ZL")
        V0 = self.real(valores, "V0")
        alpha = self.real(valores, "alpha")
        lam = self.real(valores, "lam")
        l_m = self.real(valores, "l")
        GL = u1.coeficiente_reflexao(ZL, Z0)
        gamma = complex(alpha, 2.0 * math.pi / lam)
        d, v, i = u1.perfil_envoltoria(complex(V0), GL, gamma, 1.0 / Z0, l_m)
        self._perfil = (d, v, i, l_m)
        iv_max, iv_min = int(np.argmax(v)), int(np.argmin(v))
        ii_max, ii_min = int(np.argmax(i)), int(np.argmin(i))
        return [("Valores numéricos sobre a linha (malha de 400 pontos)", [
            ("Γ_L", fmt_c(GL)),
            ("|V|_max em d", f"{v[iv_max]:.6g} V  em  d = {d[iv_max]:.4g} m"),
            ("|V|_min em d", f"{v[iv_min]:.6g} V  em  d = {d[iv_min]:.4g} m"),
            ("|I|_max em d", f"{i[ii_max]:.6g} A  em  d = {d[ii_max]:.4g} m"),
            ("|I|_min em d", f"{i[ii_min]:.6g} A  em  d = {d[ii_min]:.4g} m"),
        ])]

    def desenhar(self, valores: dict[str, str]) -> None:
        if self._perfil is None or self.figura is None:
            return
        d, v, i, l_m = self._perfil
        fig = self.figura
        fig.clear()
        ax_v = fig.add_subplot(211)
        ax_i = fig.add_subplot(212, sharex=ax_v)
        self.estilizar_eixo(ax_v, "Envoltória de tensão |V(d)|", "|V| (V)")
        self.estilizar_eixo(ax_i, "Envoltória de corrente |I(d)|", "|I| (A)")
        ax_i.set_xlabel("d a partir da carga (m)", color=TEXTO_SUAVE)
        ax_v.plot(d, v, color=DESTAQUE, linewidth=1.8)
        ax_i.plot(d, i, color="#F59E0B", linewidth=1.8)

        marcas = (
            (ax_v, v, np.argmax, "V max", "#4ADE80"),
            (ax_v, v, np.argmin, "V min", "#FF6B6B"),
            (ax_i, i, np.argmax, "I max", "#4ADE80"),
            (ax_i, i, np.argmin, "I min", "#FF6B6B"),
        )
        for ax, curva, escolha, rotulo, cor in marcas:
            k = int(escolha(curva))
            ax.plot(d[k], curva[k], "o", color=cor, markersize=6)
            ax.annotate(rotulo, (d[k], curva[k]), textcoords="offset points",
                        xytext=(6, 6), color=cor, fontsize=8)
        for ax in (ax_v, ax_i):
            ax.axvline(0.0, color=TEXTO_SUAVE, linestyle="--", linewidth=0.8)
            ax.axvline(l_m, color=TEXTO_SUAVE, linestyle=":", linewidth=0.8)
        ax_v.text(0.0, ax_v.get_ylim()[0], " carga (d=0)", color=TEXTO_SUAVE, fontsize=8, va="bottom")
        ax_v.text(l_m, ax_v.get_ylim()[0], "gerador (d=l) ", color=TEXTO_SUAVE, fontsize=8,
                  va="bottom", ha="right")
        fig.tight_layout()
        fig.patch.set_facecolor(CARD)
        self.redesenhar_canvas()


# ===========================================================================
# Menu lateral + container da Unidade 1
# ===========================================================================

_ZIN_EXEMPLO: str = _texto_complexo(
    u1.impedancia_entrada(50.0, complex(30, 20), 2.0 * math.pi * 0.3 * 1j)
)

TOPICOS_UNIDADE_1: tuple[tuple[str, type], ...] = (
    ("1 · Propagação em meios", PropagacaoMeio),
    ("2 · LT com parâmetros distribuídos", LTDistribuida),
    ("3 · Coaxial e bifilar", CoaxialBifilar),
    ("4 · Fasores e instantâneos", Fasores),
    ("5 · Sem perdas e distorção mínima", SemPerdasDistorcaoMinima),
    ("6 · Transmissão de potência", Potencia),
    ("7 · Circuito completo", CircuitoCompleto),
    ("8 · ROE, inverso e terminações", Topico8),
    ("9 · Gráfico da envoltória", GraficoEnvoltoria),
)


class Unidade1Frame(ctk.CTkFrame):
    """Container da Unidade 1: menu lateral à esquerda, calculadora à direita."""

    def __init__(self, master):
        super().__init__(master, fg_color=FUNDO)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        menu = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=14, width=230)
        menu.grid(row=0, column=0, sticky="nsw", padx=(12, 6), pady=12)
        ctk.CTkLabel(menu, text="Tópicos de transmissão", text_color=TEXTO_SUAVE,
                     font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=10, pady=(8, 6))

        self._conteudo = ctk.CTkFrame(self, fg_color="transparent")
        self._conteudo.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        self._conteudo.grid_rowconfigure(0, weight=1)
        self._conteudo.grid_columnconfigure(0, weight=1)

        self._classes = dict(TOPICOS_UNIDADE_1)
        self._telas: dict[str, ctk.CTkFrame] = {}
        self._botoes: dict[str, ctk.CTkButton] = {}
        for rotulo, _classe in TOPICOS_UNIDADE_1:
            botao = ctk.CTkButton(
                menu, text=rotulo, anchor="w", height=36, fg_color="transparent",
                hover_color=CARD_CLARO, text_color=TEXTO,
                command=lambda r=rotulo: self.selecionar(r),
            )
            botao.pack(fill="x", padx=8, pady=2)
            self._botoes[rotulo] = botao

        self.selecionar(TOPICOS_UNIDADE_1[0][0])

    def selecionar(self, rotulo: str) -> None:
        """Cria sob demanda e mostra o tópico escolhido no menu."""
        if rotulo not in self._classes:
            raise KeyError(f"Tópico desconhecido: {rotulo}")
        tela = self._telas.get(rotulo)
        if tela is None:
            tela = self._classes[rotulo](self._conteudo)
            tela.grid(row=0, column=0, sticky="nsew")
            self._telas[rotulo] = tela
        for nome, botao in self._botoes.items():
            botao.configure(fg_color=DESTAQUE if nome == rotulo else "transparent",
                            text_color="#0B0F16" if nome == rotulo else TEXTO)
        tela.tkraise()
