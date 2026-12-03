"""
Testes unitários da Unidade 1 (Linhas de Transmissão e Ondas — UFRN/DEE).

Cobre os 9 tópicos da Unidade 1, casos especiais (curto, aberto, linha casada,
λ/4, λ/2) e problemas diretos e inversos.

Execução (a partir da pasta raiz do projeto):
    python -m unittest discover -v
ou:
    python -m pytest -v
"""

from __future__ import annotations

import cmath
import math
import unittest

from core import unidade1_calculos as u1
from core.unidade1_calculos import C0, EPS0, ETA0, MU0
from core.utils_complexos import (
    db_por_m_para_np_por_m,
    formatar_polar,
    formatar_retangular,
    graus_para_radianos,
    lambdas_em_metros,
    np_por_m_para_db_por_m,
    parse_complexo,
    radianos_para_graus,
)

# Tolerância padrão para comparações de ponto flutuante.
TOL = 1e-6


def perto(a: complex, b: complex, tol: float = TOL) -> bool:
    """Compara dois complexos com tolerância relativa ao maior módulo."""
    escala = max(abs(a), abs(b), 1.0)
    return abs(a - b) <= tol * escala


# ===========================================================================
# utils_complexos
# ===========================================================================

class TestParseComplexo(unittest.TestCase):

    def test_formas_retangulares(self):
        self.assertTrue(perto(parse_complexo("50-j25"), complex(50, -25)))
        self.assertTrue(perto(parse_complexo("50-25j"), complex(50, -25)))
        self.assertTrue(perto(parse_complexo("50+j50"), complex(50, 50)))
        self.assertTrue(perto(parse_complexo("j50"), complex(0, 50)))
        self.assertTrue(perto(parse_complexo("-j25"), complex(0, -25)))
        self.assertTrue(perto(parse_complexo("75"), complex(75, 0)))

    def test_forma_polar(self):
        z = parse_complexo("55.9<-26.57")
        self.assertAlmostEqual(abs(z), 55.9, places=6)
        self.assertAlmostEqual(math.degrees(cmath.phase(z)), -26.57, places=6)

    def test_polar_com_simbolo_de_angulo(self):
        self.assertTrue(perto(parse_complexo("10∠90°"), complex(0, 10)))

    def test_virgula_decimal(self):
        self.assertTrue(perto(parse_complexo("50,5+j2,5"), complex(50.5, 2.5)))

    def test_entrada_invalida_levanta_erro(self):
        with self.assertRaises(ValueError):
            parse_complexo("abc")
        with self.assertRaises(ValueError):
            parse_complexo("")

    def test_formatacao_retangular_e_polar(self):
        z = complex(50, -25)
        self.assertEqual(formatar_retangular(z), "50 - j25")
        self.assertIn("∠", formatar_polar(z))
        self.assertIn("55.9", formatar_polar(parse_complexo("55.9<-26.57")))


class TestConversoes(unittest.TestCase):

    def test_np_para_db(self):
        # 1 Np = 8.686 dB (20·log10(e))
        self.assertAlmostEqual(np_por_m_para_db_por_m(1.0), 8.685889638, places=6)

    def test_db_para_np_inverso(self):
        self.assertAlmostEqual(db_por_m_para_np_por_m(np_por_m_para_db_por_m(0.37)), 0.37, places=12)

    def test_graus_radianos(self):
        self.assertAlmostEqual(graus_para_radianos(180.0), math.pi, places=12)
        self.assertAlmostEqual(radianos_para_graus(math.pi / 2), 90.0, places=12)

    def test_lambdas_em_metros(self):
        self.assertAlmostEqual(lambdas_em_metros(0.25, 2.0), 0.5)


# ===========================================================================
# Tópico 1 — Propagação em meios
# ===========================================================================

class TestPropagacaoMeio(unittest.TestCase):

    def test_espaco_livre_1ghz(self):
        r = u1.analisar_propagacao_meio(eps_r=1, mu_r=1, sigma=0, f_hz=1e9)
        self.assertEqual(r.classificacao, "Espaço livre")
        self.assertAlmostEqual(r.alpha_np_m, 0.0, places=12)
        self.assertAlmostEqual(r.beta, 2 * math.pi * 1e9 / C0, places=6)
        self.assertAlmostEqual(r.vp / C0, 1.0, places=9)
        self.assertAlmostEqual(r.eta.real, ETA0, places=3)
        self.assertAlmostEqual(r.lambda_m, C0 / 1e9, places=9)

    def test_dieletrico_sem_perdas_eps4(self):
        # Em dielétrico com ε_r = 4 a velocidade cai pela metade: v_p = c/2.
        r = u1.analisar_propagacao_meio(eps_r=4, mu_r=1, sigma=0, f_hz=1e8)
        self.assertEqual(r.classificacao, "Dielétrico sem perdas")
        self.assertAlmostEqual(r.vp / C0, 0.5, places=9)
        self.assertAlmostEqual(r.eta.real, ETA0 / 2, places=3)  # η = η₀/√εr

    def test_bom_condutor_cobre_60hz(self):
        # Cobre: σ = 5.8e7 S/m. A 60 Hz, δs ≈ 8.5 mm e α ≈ β.
        r = u1.analisar_propagacao_meio(eps_r=1, mu_r=1, sigma=5.8e7, f_hz=60)
        self.assertEqual(r.classificacao, "Bom condutor")
        self.assertAlmostEqual(r.delta_s, 8.53e-3, delta=0.02e-3)
        self.assertAlmostEqual(r.alpha_np_m, r.beta, delta=1e-6 * r.beta)
        self.assertAlmostEqual(r.alpha_np_m, 1 / r.delta_s, delta=1e-6 * r.beta)

    def test_impedancia_intrinseca_bom_condutor(self):
        # Em bom condutor η ≈ (1 + j)·R_s, com R_s = √(πfμ/σ).
        f, sig = 1e6, 5.8e7
        rs = math.sqrt(math.pi * f * MU0 / sig)
        r = u1.analisar_propagacao_meio(1, 1, sig, f)
        self.assertTrue(perto(r.eta, complex(rs, rs), tol=1e-3))

    def test_classificacao_dieletrico_baixas_perdas(self):
        # tan δ = σ/(ωε) ≈ 1e-3 → dielétrico com baixas perdas.
        f = 1e9
        sigma = 1e-3 * 2 * math.pi * f * EPS0 * 2.25
        r = u1.analisar_propagacao_meio(eps_r=2.25, mu_r=1, sigma=sigma, f_hz=f)
        self.assertAlmostEqual(r.tan_delta, 1e-3, places=9)
        self.assertEqual(r.classificacao, "Dielétrico com baixas perdas")

    def test_profundidade_pelicular_dieletrico_com_perdas(self):
        r = u1.analisar_propagacao_meio(
            eps_r=2.25, mu_r=1, sigma=1e-5, f_hz=1e9
        )
        self.assertAlmostEqual(r.delta_s, 796.32561925, places=6)
        self.assertAlmostEqual(r.delta_s, 1 / r.alpha_np_m, places=12)

    def test_profundidade_pelicular_dieletrico_ideal_e_infinita(self):
        r = u1.analisar_propagacao_meio(eps_r=2.25, mu_r=1, sigma=0, f_hz=1e9)
        self.assertTrue(math.isinf(r.delta_s))

    def test_gamma_tem_alpha_e_beta_positivos(self):
        r = u1.analisar_propagacao_meio(eps_r=2.1, mu_r=1, sigma=0.01, f_hz=1e8)
        self.assertGreaterEqual(r.alpha_np_m, 0.0)
        self.assertGreater(r.beta, 0.0)

    def test_frequencia_nula_levanta_erro(self):
        with self.assertRaises(ValueError):
            u1.frequencia_angular(0)

    def test_profundidade_pelicular_formula_equivalente(self):
        # δs = √(2/(ωμσ)) = 1/√(πfμσ)
        f, sig = 1e7, 1e6
        omega = 2 * math.pi * f
        self.assertAlmostEqual(
            u1.profundidade_pelicular(f, sig),
            math.sqrt(2 / (omega * MU0 * sig)),
            places=12,
        )


# ===========================================================================
# Tópico 2 — LT com parâmetros distribuídos
# ===========================================================================

class TestParametrosDistribuidos(unittest.TestCase):

    def test_linha_sem_perdas_z0_e_vp(self):
        L, C, f = 250e-9, 100e-12, 1e6
        r = u1.analisar_lt_parametros_distribuidos(0, L, 0, C, f, l_m=10)
        self.assertAlmostEqual(r.z0.real, math.sqrt(L / C), places=9)
        self.assertAlmostEqual(r.z0.imag, 0.0, places=12)
        self.assertAlmostEqual(r.vp, 1 / math.sqrt(L * C), places=3)
        self.assertAlmostEqual(r.alpha_np_m, 0.0, places=12)

    def test_identidades_gamma_e_z0(self):
        # γ² = Z'·Y' e Z₀² = Z'/Y' devem valer para qualquer linha.
        R, L, G, C, f = 0.5, 300e-9, 1e-5, 80e-12, 5e6
        r = u1.analisar_lt_parametros_distribuidos(R, L, G, C, f, l_m=100)
        zp = complex(R, 2 * math.pi * f * L)
        yp = complex(G, 2 * math.pi * f * C)
        self.assertTrue(perto(r.gamma ** 2, zp * yp))
        self.assertTrue(perto(r.z0 ** 2, zp / yp))
        self.assertTrue(perto(r.z0 * r.y0, 1 + 0j))

    def test_criterio_linha_longa(self):
        # λ ≈ 300 m em 1 MHz sem perdas; l = 1 m é curta; l = 50 m é longa.
        L, C = 250e-9, 100e-12
        curta = u1.analisar_lt_parametros_distribuidos(0, L, 0, C, 1e6, l_m=1)
        longa = u1.analisar_lt_parametros_distribuidos(0, L, 0, C, 1e6, l_m=50)
        self.assertFalse(curta.eletricamente_longa)
        self.assertTrue(longa.eletricamente_longa)

    def test_entrada_negativa_levanta_erro(self):
        with self.assertRaises(ValueError):
            u1.analisar_lt_parametros_distribuidos(-1, 1e-6, 0, 1e-10, 1e6, 10)


# ===========================================================================
# Tópico 3 — Coaxial e bifilar
# ===========================================================================

class TestCoaxialBifilar(unittest.TestCase):

    def test_coaxial_ar_b_sobre_a_igual_e(self):
        # Z₀ = (η₀/2π)·ln(b/a). Para ar e b/a = e: Z₀ = η₀/2π ≈ 59.96 Ω
        # (o valor de livro "60 Ω" é a aproximação de η₀/2π).
        p, lt = u1.analisar_coaxial(1e-3, 1e-3 * math.e, 1e30, 1, 1, 1e6, 1.0)
        self.assertAlmostEqual(lt.z0.real, ETA0 / (2 * math.pi), places=3)

    def test_coaxial_dieletrico_eps_2_25(self):
        # Com ε_r = 2.25: Z₀ = (η₀/2π)·ln(b/a)/√εr = 2/3 da versão no ar.
        p, lt = u1.analisar_coaxial(1e-3, 1e-3 * math.e, 1e30, 2.25, 1, 1e6, 1.0)
        self.assertAlmostEqual(lt.z0.real, ETA0 / (2 * math.pi) / 1.5, places=3)

    def test_coaxial_indutancia_e_capacitancia(self):
        a, b = 1e-3, 3.5e-3
        p = u1.parametros_coaxial(a, b, 5.8e7, 2.25, 1, 1e6)
        self.assertAlmostEqual(p.L, MU0 / (2 * math.pi) * math.log(b / a), places=15)
        self.assertAlmostEqual(p.C, 2 * math.pi * 2.25 * EPS0 / math.log(b / a), places=18)

    def test_coaxial_perdas_de_dieletrico_tan_delta_equivale_a_sigma(self):
        f, eps_r, tan_d = 1e8, 2.2, 2e-4
        sigma_d = 2 * math.pi * f * eps_r * EPS0 * tan_d
        p1 = u1.parametros_coaxial(1e-3, 4e-3, 5.8e7, eps_r, 1, f, tan_delta=tan_d)
        p2 = u1.parametros_coaxial(1e-3, 4e-3, 5.8e7, eps_r, 1, f, sigma_d=sigma_d)
        self.assertAlmostEqual(p1.G, p2.G, places=12)
        self.assertGreater(p1.G, 0)

    def test_coaxial_geometria_invalida(self):
        with self.assertRaises(ValueError):
            u1.parametros_coaxial(2e-3, 1e-3, 5.8e7, 1, 1, 1e6)

    def test_bifilar_ar_usa_eta0_sobre_pi(self):
        # Z₀ = (η₀/π)·arccosh(D/2a) para fios sem perdas em ar (≈120·arccosh).
        p, lt = u1.analisar_bifilar(1e-3, 0.1, 1e30, 1, 1, 1e6, 1.0)
        self.assertAlmostEqual(lt.z0.real, ETA0 / math.pi * math.acosh(50), places=3)

    def test_bifilar_geometria_invalida(self):
        with self.assertRaises(ValueError):
            u1.parametros_bifilar(1e-3, 1.5e-3, 5.8e7, 1, 1, 1e6)  # D < 2a


# ===========================================================================
# Tópico 4 — Fasores e instantâneos
# ===========================================================================

class TestFasores(unittest.TestCase):

    def setUp(self):
        self.Z0 = 50.0
        self.Y0 = 1 / self.Z0
        self.gamma = 0.01 + 2.0j
        self.V0p = 10 * cmath.exp(1j * 0.3)
        self.GL = 0.2 - 0.1j
        self.V0m = self.GL * self.V0p

    def test_condicoes_na_carga(self):
        V = u1.tensao_fasorial(self.V0p, self.V0m, self.gamma, 0.0)
        I = u1.corrente_fasorial(self.V0p, self.V0m, self.Y0, self.gamma, 0.0)
        self.assertTrue(perto(V, self.V0p * (1 + self.GL)))
        self.assertTrue(perto(I, self.Y0 * self.V0p * (1 - self.GL)))

    def test_relacao_tensao_corrente_onda_incidente(self):
        # Só a onda incidente: V/I = Z₀ em qualquer ponto.
        V = u1.tensao_fasorial(self.V0p, 0j, self.gamma, 3.0)
        I = u1.corrente_fasorial(self.V0p, 0j, self.Y0, self.gamma, 3.0)
        self.assertTrue(perto(V / I, complex(self.Z0)))

    def test_instantaneo_amplitude_igual_modulo_do_fasor(self):
        V = u1.tensao_fasorial(self.V0p, self.V0m, 0 + 2j, 0.7)  # linha sem perdas
        omega = 2.0
        ts = [k * 2 * math.pi / omega / 2000 for k in range(2000)]
        pico = max(abs(u1.valor_instantaneo(V, omega, t)) for t in ts)
        self.assertAlmostEqual(pico, abs(V), places=3)

    def test_conversao_gerador_carga(self):
        self.assertAlmostEqual(u1.distancia_gerador_para_carga(10, 3), 7)
        with self.assertRaises(ValueError):
            u1.distancia_gerador_para_carga(10, 12)


# ===========================================================================
# Tópico 5 — Sem perdas, baixas perdas e Heaviside
# ===========================================================================

class TestSemPerdasHeaviside(unittest.TestCase):

    def test_z0_e_vp_sem_perdas(self):
        L, C = 4e-7, 1e-10
        self.assertAlmostEqual(u1.impedancia_caracteristica_sem_perdas(L, C), math.sqrt(L / C))
        self.assertAlmostEqual(u1.velocidade_fase_sem_perdas(L, C), 1 / math.sqrt(L * C))

    def test_heaviside_verdadeiro_e_falso(self):
        # Heaviside: R/L = G/C  ⇔  R·C = G·L
        self.assertTrue(u1.verificar_heaviside(R=2.0, L=1e-6, G=2e-3, C=1e-9))
        self.assertFalse(u1.verificar_heaviside(R=2.0, L=1e-6, G=1e-3, C=1e-9))

    def test_calculo_de_r_e_g_para_heaviside(self):
        L, C, G = 1e-6, 1e-9, 2e-3
        R = u1.r_para_heaviside(L, C, G)
        self.assertTrue(u1.verificar_heaviside(R, L, G, C))
        G2 = u1.g_para_heaviside(R, L, C)
        self.assertAlmostEqual(G2, G, places=12)

    def test_heaviside_atenuacao_exata_independe_de_omega(self):
        # Em Heaviside α = √(RG) para qualquer frequência.
        # Heaviside: R/L = G/C → G = R·C/L = 3·6e-10/2e-6 = 9e-4 S/m
        R, L, C = 3.0, 2e-6, 6e-10
        G = u1.g_para_heaviside(R, L, C)
        self.assertTrue(u1.verificar_heaviside(R, L, G, C))
        alpha_teste = u1.atenuacao_heaviside_exata(R, G)
        for f in (1e4, 1e6):
            r = u1.analisar_lt_parametros_distribuidos(R, L, G, C, f, 10)
            self.assertAlmostEqual(r.alpha_np_m, alpha_teste, places=9)

    def test_aproximacao_baixas_perdas_proxima_do_exato(self):
        # Para perdas pequenas, α ≈ R/(2Z₀) + GZ₀/2 deve ser muito próximo do exato.
        R, L, G, C, f = 0.01, 250e-9, 1e-7, 100e-12, 1e6
        r = u1.analisar_lt_parametros_distribuidos(R, L, G, C, f, 10)
        aprox = u1.atenuacao_baixas_perdas(R, G, r.z0.real)
        self.assertAlmostEqual(aprox, r.alpha_np_m, delta=1e-3 * r.alpha_np_m)


# ===========================================================================
# Tópico 6 — Potência
# ===========================================================================

class TestPotencia(unittest.TestCase):

    def test_potencia_incidente_e_refletida_linha_sem_perdas(self):
        V0p = 5.0
        Z0 = 50.0
        GL = 1 / 3
        Pinc = u1.potencia_incidente(V0p, Z0)
        self.assertAlmostEqual(Pinc, V0p ** 2 / (2 * Z0), places=12)
        self.assertAlmostEqual(u1.potencia_refletida(Pinc, GL), Pinc / 9, places=12)

    def test_perda_de_retorno_e_descasamento(self):
        g = 0.5
        self.assertAlmostEqual(u1.perda_de_retorno_db(g), 6.0206, places=3)
        self.assertAlmostEqual(u1.perda_por_descasamento_db(g), 1.2494, places=3)

    def test_casamento_perfeito_rl_infinita(self):
        self.assertEqual(u1.perda_de_retorno_db(0j), math.inf)
        self.assertAlmostEqual(u1.perda_por_descasamento_db(0j), 0.0, places=12)

    def test_eficiencia(self):
        self.assertAlmostEqual(u1.eficiencia_transmissao(P_L=8.0, P_in=10.0), 80.0)
        with self.assertRaises(ValueError):
            u1.eficiencia_transmissao(1.0, 0.0)


# ===========================================================================
# Tópico 7 — Circuito completo gerador + LT + carga
# ===========================================================================

class TestCircuitoCompleto(unittest.TestCase):

    def test_casamento_total_potencia_maxima(self):
        # Z_g = Z₀ = Z_L: metade de V_g aparece na entrada e P_L = V_g²/(8 Z₀).
        Vg, Z0 = 10.0, 50.0
        c = u1.circuito_linha_terminada(Vg, Z0, Z0, 1j * 2 * math.pi * 0.3, Z0)
        self.assertTrue(perto(c.V_in, complex(Vg / 2)))
        self.assertAlmostEqual(c.P_L, Vg ** 2 / (8 * Z0), places=9)
        self.assertAlmostEqual(c.P_in, c.P_L, places=9)  # sem perdas

    def test_lambda_quarto_transformador(self):
        # λ/4 com Z_L = 100 Ω e Z₀ = 50 Ω: Z_in = Z₀²/Z_L = 25 Ω.
        c = u1.circuito_linha_terminada(10, 50, 50, 1j * 2 * math.pi * 0.25, 100)
        self.assertTrue(perto(c.Z_in, complex(25, 0)))

    def test_lambda_meio_repete_carga(self):
        c = u1.circuito_linha_terminada(10, 50, 50, 1j * 2 * math.pi * 0.5, 80 + 30j)
        self.assertTrue(perto(c.Z_in, complex(80, 30)))

    def test_consistencia_z_in_com_gamma_in(self):
        # Z_in = Z₀(1 + Γ_in)/(1 − Γ_in) deve bater com a fórmula de tanh.
        gl = 0.02 + 1.3j
        c = u1.circuito_linha_terminada(12, 75, 50, gl, 120 - 40j)
        z_via_gamma = 50 * (1 + c.gamma_in) / (1 - c.gamma_in)
        self.assertTrue(perto(c.Z_in, z_via_gamma, tol=1e-9))

    def test_lossy_potencia_decresce_ao_longo_da_linha(self):
        # Com perdas (α > 0), a potência de entrada deve ser maior que a da carga.
        gl = 0.1 + 1.0j
        c = u1.circuito_linha_terminada(10, 50, 50, gl, 150)
        self.assertGreater(c.P_in, c.P_L)
        self.assertGreater(c.P_L, 0)
        self.assertLess(c.eficiencia, 100.0)

    def test_tensao_rms_convertida_para_pico(self):
        c_rms = u1.circuito_linha_terminada(10, 50, 50, 1j, 100, valor_pico=False)
        c_pk = u1.circuito_linha_terminada(10 * math.sqrt(2), 50, 50, 1j, 100, valor_pico=True)
        self.assertTrue(perto(c_rms.V_in, c_pk.V_in))

    def test_coeficiente_reflexao_na_entrada(self):
        c = u1.circuito_linha_terminada(10, 50, 50, 1j * math.pi, 100)
        GL = u1.coeficiente_reflexao(100, 50)
        self.assertTrue(perto(c.gamma_in, GL * cmath.exp(-2j * math.pi)))


# ===========================================================================
# Tópico 8 — COE, máximos/mínimos, problema inverso e terminações
# ===========================================================================

class TestOndaEstacionariaEInverso(unittest.TestCase):

    def test_coe_e_gamma_ida_e_volta(self):
        self.assertAlmostEqual(u1.coe_de_gamma(1 / 3), 2.0, places=12)
        self.assertAlmostEqual(u1.gamma_de_coe(2.0), 1 / 3, places=12)
        self.assertAlmostEqual(u1.gamma_de_coe(u1.coe_de_gamma(0.6)), 0.6, places=12)

    def test_coe_invalido(self):
        with self.assertRaises(ValueError):
            u1.coe_de_gamma(1.0)
        with self.assertRaises(ValueError):
            u1.gamma_de_coe(0.5)

    def test_impedancias_max_min(self):
        zmax, zmin = u1.impedancias_max_min(50, 2.0)
        self.assertAlmostEqual(zmax, 100.0)
        self.assertAlmostEqual(zmin, 25.0)

    def test_posicoes_carga_resistiva_maior_que_z0(self):
        # Z_L = 100 Ω, Z₀ = 50 Ω → Γ = 1/3 > 0: máximo na carga, mínimo em λ/4.
        GL = u1.coeficiente_reflexao(100, 50)
        pos = u1.posicoes_maximos_minimos(GL, lambda_m=1.0)
        self.assertAlmostEqual(pos.d_max_m, 0.0, places=9)
        self.assertAlmostEqual(pos.d_min_m, 0.25, places=9)

    def test_posicoes_carga_resistiva_menor_que_z0(self):
        # Z_L = 25 Ω → Γ = −1/3: mínimo na carga, máximo em λ/4.
        GL = u1.coeficiente_reflexao(25, 50)
        pos = u1.posicoes_maximos_minimos(GL, lambda_m=1.0)
        self.assertAlmostEqual(pos.d_min_m, 0.0, places=9)
        self.assertAlmostEqual(pos.d_max_m, 0.25, places=9)

    def test_posicoes_carga_reativa_indutiva(self):
        # Z_L = j50 → Γ = (j50−50)/(j50+50) = j → θ = 90°: máximo em λ/8.
        GL = u1.coeficiente_reflexao(1j * 50, 50)
        pos = u1.posicoes_maximos_minimos(GL, lambda_m=2.0)
        self.assertAlmostEqual(pos.d_max_lambda, 0.125, places=9)

    def test_linha_casada_sem_maximos(self):
        with self.assertRaises(ValueError):
            u1.posicoes_maximos_minimos(0j, 1.0)

    def test_max_na_entrada_dentro_de_meio_lambda(self):
        lam, l = 1.0, 2.37
        z = u1.max_entrada_a_partir_do_gerador(d_max_m=0.1, l_m=l, lambda_m=lam)
        self.assertGreaterEqual(z, 0.0)
        self.assertLess(z, lam / 2)
        self.assertAlmostEqual(z, (l - 0.1) % 0.5, places=12)

    def test_envoltorias_max_min(self):
        GL = u1.coeficiente_reflexao(100, 50)
        env = u1.extremos_de_tensao_e_corrente(V0_mais_mod=5.0, gamma_L=GL, Z0=50)
        self.assertAlmostEqual(env["V_max"], 5 * (1 + 1 / 3))
        self.assertAlmostEqual(env["V_min"], 5 * (1 - 1 / 3))

    # ----- Problema inverso -----

    def test_inverso_metodo1_recupera_carga(self):
        Z0, ZL = 50.0, 30 + 20j
        for gl in (1j * 2 * math.pi * 0.3, 0.02 + 0.9j):  # sem perdas e com perdas
            Zin = u1.impedancia_entrada(Z0, ZL, gl)
            ZL_rec = u1.zl_a_partir_de_zin(Zin, Z0, gl)
            self.assertTrue(perto(ZL_rec, ZL, tol=1e-9))

    def test_inverso_metodo2_slotted_line_recupera_carga(self):
        # Método da linha com fenda: COE + posição do 1º mínimo → Z_L.
        Z0, ZL, lam = 50.0, 30 + 20j, 1.0
        GL = u1.coeficiente_reflexao(ZL, Z0)
        coe = u1.coe_de_gamma(abs(GL))
        pos = u1.posicoes_maximos_minimos(GL, lam)
        GL_rec = u1.gamma_L_slotted_line(coe, pos.d_min_m, lam)
        self.assertTrue(perto(GL_rec, GL, tol=1e-9))
        self.assertTrue(perto(u1.zl_a_partir_de_gamma(GL_rec, Z0), ZL, tol=1e-9))

    def test_zl_a_partir_de_gamma_carga_aberta(self):
        with self.assertRaises(ValueError):
            u1.zl_a_partir_de_gamma(1 + 0j, 50)

    # ----- Terminações especiais -----

    def test_curto_circuito_lambda_oitavo(self):
        r = u1.simular_terminacao_especial("curto", Z0=50, l_lambda=0.125)
        self.assertTrue(perto(r["Z_in"], complex(0, 50)))   # jZ₀·tan(π/4) = j50
        self.assertTrue(perto(r["Gamma_L"], complex(-1, 0)))

    def test_circuito_aberto_quarto_de_onda_e_curto_na_entrada(self):
        r = u1.simular_terminacao_especial("aberto", Z0=50, l_lambda=0.25)
        self.assertAlmostEqual(abs(r["Z_in"]), 0.0, places=9)
        self.assertTrue(perto(r["Gamma_L"], complex(1, 0)))

    def test_carga_casada(self):
        r = u1.simular_terminacao_especial("casada", Z0=50, l_lambda=0.3)
        self.assertTrue(perto(r["Z_in"], complex(50, 0)))
        self.assertTrue(perto(r["Gamma_L"], complex(0, 0)))

    def test_trecho_meia_onda_repete_carga(self):
        r = u1.simular_terminacao_especial("meia_onda", Z0=50, l_lambda=0.5, ZL=73 + 12j)
        self.assertTrue(perto(r["Z_in"], complex(73, 12)))

    def test_transformador_quarto_onda(self):
        r = u1.simular_terminacao_especial("quarto_onda", Z0=50, l_lambda=0.25, ZL=100)
        self.assertTrue(perto(r["Z_in"], complex(25, 0)))

    def test_terminacao_invalida(self):
        with self.assertRaises(ValueError):
            u1.simular_terminacao_especial("inexistente", Z0=50, l_lambda=0.1)


# ===========================================================================
# Tópico 9 — Perfil para o gráfico
# ===========================================================================

class TestPerfilEnvoltoria(unittest.TestCase):

    def test_linha_casada_envoltoria_constante(self):
        Y0 = 1 / 50
        d, v, i = u1.perfil_envoltoria(10 + 0j, 0j, 0 + 2j, Y0, l_m=3.0, n_pontos=200)
        self.assertTrue((abs(v - 10) < 1e-9).all())
        self.assertTrue((abs(i - 10 / 50) < 1e-9).all())

    def test_maximo_de_tensao_na_carga_para_gamma_positivo(self):
        Y0 = 1 / 50
        GL = 1 / 3
        d, v, _ = u1.perfil_envoltoria(10 + 0j, GL, 0 + 2j, Y0, l_m=1.0, n_pontos=1000)
        self.assertAlmostEqual(v[0], 10 * (1 + GL), places=6)
        self.assertAlmostEqual(v.max(), 10 * (1 + GL), places=3)
        self.assertAlmostEqual(v.min(), 10 * (1 - GL), places=3)


# ===========================================================================
# Validação de entradas
# ===========================================================================

class TestValidacao(unittest.TestCase):

    def test_comprimento_negativo(self):
        with self.assertRaises(ValueError):
            u1.analisar_lt_parametros_distribuidos(0, 1e-6, 0, 1e-10, 1e6, l_m=-1)

    def test_coe_menor_que_um_invalido(self):
        with self.assertRaises(ValueError):
            u1.gamma_de_coe(0.9)

    def test_sigma_negativa(self):
        with self.assertRaises(ValueError):
            u1.tangente_de_perdas(-1.0, 1.0, 1e6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
