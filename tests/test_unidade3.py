"""
Testes da Unidade 3 (pytest) — Guias de onda, cavidades ressonantes e fibras ópticas.

Parte 1: núcleo matemático (``core/unidade3_calculos.py``), incluindo conferências
físicas independentes (Helmholtz por diferenças finitas, condições de contorno,
potência por integração numérica do vetor de Poynting).
Parte 2: testes de fumaça da interface (pulados se não houver display/tkinter).

Execução (a partir da pasta ``lt_ondas``):  python -m pytest tests/test_unidade3.py -v
Em Linux sem tela:  xvfb-run -a python -m pytest tests/test_unidade3.py -v
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from core import unidade3_calculos as u3
from core.unidade1_calculos import C0, ETA0

GHZ = 1e9
WR90 = u3.GUIAS_PADRAO["WR-90"]
A90, B90 = WR90.a, WR90.b  # 22.86 mm × 10.16 mm


# ---------------------------------------------------------------------------
# Guias padrão
# ---------------------------------------------------------------------------

class TestGuiasPadrao:
    def test_tabela_vai_de_wr430_a_wr28(self):
        nomes = list(u3.GUIAS_PADRAO)
        assert len(nomes) == 15
        assert nomes[0] == "WR-430" and nomes[-1] == "WR-28"
        assert "WR-90" in nomes and "WR-187" in nomes

    def test_dimensoes_wr90(self):
        assert WR90.a_mm == pytest.approx(22.86)
        assert WR90.b_mm == pytest.approx(10.16)
        assert WR90.a == pytest.approx(0.02286)

    def test_dimensoes_decrescem_e_a_maior_que_b(self):
        guias = list(u3.GUIAS_PADRAO.values())
        for maior, menor in zip(guias, guias[1:]):
            assert maior.a_mm > menor.a_mm
        assert all(g.a_mm > g.b_mm for g in guias)

    def test_banda_recomendada_contem_somente_te10(self):
        # A faixa recomendada deve ficar entre fc10 e o corte do 2º modo.
        for g in u3.GUIAS_PADRAO.values():
            fc10, fc2 = u3.faixa_monomodo_retangular(g.a, g.b)
            assert fc10 < g.f_min_ghz * GHZ and g.f_max_ghz * GHZ < fc2, g.nome

    @pytest.mark.parametrize("texto", ["WR-90", "wr-90", "wr90", "WR 90"])
    def test_busca_tolerante(self, texto):
        assert u3.obter_guia_padrao(texto).nome == "WR-90"

    def test_busca_inexistente(self):
        with pytest.raises(ValueError, match="não encontrado"):
            u3.obter_guia_padrao("WR-999")


# ---------------------------------------------------------------------------
# Frequências de corte retangulares
# ---------------------------------------------------------------------------

class TestCorteRetangular:
    def test_wr90_te10(self):
        fc = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)
        assert fc == pytest.approx(C0 / (2 * A90), rel=1e-12)
        assert fc / GHZ == pytest.approx(6.557, abs=1e-3)

    def test_wr90_te20_te01_te11(self):
        assert u3.frequencia_corte_retangular("TE", 2, 0, A90, B90) / GHZ == pytest.approx(13.114, abs=1e-3)
        assert u3.frequencia_corte_retangular("TE", 0, 1, A90, B90) / GHZ == pytest.approx(14.754, abs=1e-3)
        assert u3.frequencia_corte_retangular("TE", 1, 1, A90, B90) / GHZ == pytest.approx(16.145, abs=1e-3)

    def test_te11_e_tm11_sao_degenerados(self):
        te = u3.frequencia_corte_retangular("TE", 1, 1, A90, B90)
        tm = u3.frequencia_corte_retangular("TM", 1, 1, A90, B90)
        assert te == pytest.approx(tm, rel=1e-14)

    def test_formula_geral(self):
        a, b, m, n = 0.03, 0.02, 3, 2
        esperado = C0 / 2 * math.sqrt((m / a) ** 2 + (n / b) ** 2)
        assert u3.frequencia_corte_retangular("TM", m, n, a, b) == pytest.approx(esperado, rel=1e-12)

    def test_preenchimento_dieletrico_reduz_fc(self):
        ar = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)
        die = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90, eps_r=2.25)
        assert die == pytest.approx(ar / 1.5, rel=1e-12)

    @pytest.mark.parametrize("tipo,m,n", [("TE", 0, 0), ("TM", 1, 0), ("TM", 0, 1), ("TM", 0, 0)])
    def test_modos_inexistentes(self, tipo, m, n):
        with pytest.raises(ValueError):
            u3.frequencia_corte_retangular(tipo, m, n, A90, B90)

    def test_entradas_invalidas(self):
        with pytest.raises(ValueError):
            u3.frequencia_corte_retangular("TX", 1, 0, A90, B90)
        with pytest.raises(ValueError):
            u3.frequencia_corte_retangular("TE", 1, 0, -1, B90)
        with pytest.raises(ValueError):
            u3.frequencia_corte_retangular("TE", 1.5, 0, A90, B90)

    def test_lista_de_modos_ordenada_com_te10_dominante(self):
        modos = u3.listar_modos_retangular(A90, B90)
        assert modos[0][0] == "TE10"
        assert [nm for nm, _ in modos[:3]] == ["TE10", "TE20", "TE01"]
        fcs = [fc for _, fc in modos]
        assert fcs == sorted(fcs)

    def test_modos_propagantes(self):
        assert u3.modos_propagantes_retangular(10 * GHZ, A90, B90) == ["TE10"]
        em_15 = u3.modos_propagantes_retangular(15 * GHZ, A90, B90)
        assert set(em_15) == {"TE10", "TE20", "TE01"}
        assert u3.modos_propagantes_retangular(5 * GHZ, A90, B90) == []

    def test_faixa_monomodo_wr90(self):
        fc10, fc2 = u3.faixa_monomodo_retangular(A90, B90)
        assert fc10 / GHZ == pytest.approx(6.557, abs=1e-3)
        assert fc2 / GHZ == pytest.approx(13.114, abs=1e-3)  # TE20 (a > 2b)


# ---------------------------------------------------------------------------
# Classificação e parâmetros de propagação
# ---------------------------------------------------------------------------

class TestPropagacao:
    FC = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)

    def test_classificacao_tres_regimes(self):
        assert u3.classificar_propagacao(5 * GHZ, self.FC) == "Evanescente"
        assert u3.classificar_propagacao(self.FC, self.FC) == "Corte"
        assert u3.classificar_propagacao(10 * GHZ, self.FC) == "Propagante"

    def test_transicao_propagante_evanescente(self):
        assert u3.classificar_propagacao(self.FC * (1 + 1e-6), self.FC) == "Propagante"
        assert u3.classificar_propagacao(self.FC * (1 - 1e-6), self.FC) == "Evanescente"

    def test_wr90_a_10ghz(self):
        r = u3.analisar_modo("TE", 10 * GHZ, self.FC)
        s = math.sqrt(1 - (self.FC / (10 * GHZ)) ** 2)
        assert r.estado == "Propagante"
        assert s == pytest.approx(0.7550, abs=1e-4)
        assert r.beta == pytest.approx(2 * math.pi * 10 * GHZ / C0 * s, rel=1e-12)
        assert r.beta == pytest.approx(158.24, abs=0.01)
        assert r.lambda_g == pytest.approx(r.lambda_0 / s, rel=1e-12)
        assert r.lambda_g * 1e3 == pytest.approx(39.71, abs=0.01)
        assert r.v_fase == pytest.approx(C0 / s, rel=1e-12)
        assert r.v_grupo == pytest.approx(C0 * s, rel=1e-12)
        assert r.z_onda.real == pytest.approx(ETA0 / s, rel=1e-12)
        assert r.z_onda.real == pytest.approx(498.97, abs=0.01)
        assert r.z_onda.imag == 0.0

    def test_vf_vezes_vg_igual_v_quadrado(self):
        r = u3.analisar_modo("TE", 9 * GHZ, self.FC, eps_r=2.1)
        v = u3.velocidade_no_meio(2.1)
        assert r.v_fase * r.v_grupo == pytest.approx(v * v, rel=1e-12)
        assert r.v_fase > v > r.v_grupo

    def test_zte_vezes_ztm_igual_eta_quadrado(self):
        te = u3.analisar_modo("TE", 10 * GHZ, self.FC)
        tm = u3.analisar_modo("TM", 10 * GHZ, self.FC)
        assert te.z_onda.real * tm.z_onda.real == pytest.approx(ETA0 ** 2, rel=1e-12)
        assert tm.z_onda.real < ETA0 < te.z_onda.real

    def test_impedancia_aproxima_eta_longe_do_corte(self):
        assert u3.impedancia_onda("TE", 1000 * GHZ, self.FC).real == pytest.approx(ETA0, rel=1e-4)

    def test_evanescente(self):
        f = 5 * GHZ
        r = u3.analisar_modo("TE", f, self.FC)
        k = 2 * math.pi * f / C0
        assert r.estado == "Evanescente"
        assert r.beta == 0.0 and math.isinf(r.lambda_g)
        assert r.alpha == pytest.approx(k * math.sqrt((self.FC / f) ** 2 - 1), rel=1e-12)
        assert r.z_onda.real == 0.0 and r.z_onda.imag > 0          # Z_TE indutiva
        assert u3.analisar_modo("TM", f, self.FC).z_onda.imag < 0   # Z_TM capacitiva

    def test_no_corte(self):
        te = u3.analisar_modo("TE", self.FC, self.FC)
        tm = u3.analisar_modo("TM", self.FC, self.FC)
        assert te.estado == "Corte" and te.beta == 0.0
        assert math.isinf(te.z_onda.real) and tm.z_onda == 0
        assert te.v_grupo == 0.0 and math.isinf(te.v_fase)

    def test_dispersao_beta_cresce_com_f(self):
        betas = [u3.analisar_modo("TE", f * GHZ, self.FC).beta for f in (7, 8, 9, 10, 11)]
        assert betas == sorted(betas)


# ---------------------------------------------------------------------------
# Campos transversais (Helmholtz, contorno, relações de impedância)
# ---------------------------------------------------------------------------

class TestCamposRetangulares:
    A, B, F = 0.03, 0.015, 15 * GHZ

    def _modo(self, tipo, m, n, x, y, amp=1.0):
        return u3.campos_retangular(tipo, m, n, self.A, self.B, self.F, x, y, amp)

    @pytest.mark.parametrize("tipo,m,n", [("TE", 2, 1), ("TE", 1, 0), ("TM", 1, 1), ("TM", 2, 1)])
    def test_equacao_de_helmholtz_por_diferencas_finitas(self, tipo, m, n):
        h = 1e-5
        x0, y0 = 0.0113, 0.0047
        chave = "Hz" if tipo == "TE" else "Ez"
        f = lambda x, y: self._modo(tipo, m, n, x, y)[chave].real
        lap = (f(x0 + h, y0) + f(x0 - h, y0) + f(x0, y0 + h) + f(x0, y0 - h) - 4 * f(x0, y0)) / h ** 2
        kc2 = u3.kc_retangular(m, n, self.A, self.B) ** 2
        assert lap + kc2 * f(x0, y0) == pytest.approx(0.0, abs=1e-3 * kc2)

    def test_te_campo_eletrico_tangencial_nulo_nas_paredes(self):
        ys = np.linspace(0, self.B, 7)
        xs = np.linspace(0, self.A, 7)
        c = u3.campos_retangular("TE", 2, 1, self.A, self.B, self.F, 0.0, ys)
        assert np.allclose(c["Ey"], 0, atol=1e-9)          # parede x = 0
        c = u3.campos_retangular("TE", 2, 1, self.A, self.B, self.F, self.A, ys)
        assert np.allclose(c["Ey"], 0, atol=1e-6)          # parede x = a
        c = u3.campos_retangular("TE", 2, 1, self.A, self.B, self.F, xs, 0.0)
        assert np.allclose(c["Ex"], 0, atol=1e-9)          # parede y = 0
        c = u3.campos_retangular("TE", 2, 1, self.A, self.B, self.F, xs, self.B)
        assert np.allclose(c["Ex"], 0, atol=1e-6)          # parede y = b

    def test_tm_ez_nulo_nas_paredes(self):
        xs = np.linspace(0, self.A, 5)
        for y in (0.0, self.B):
            c = u3.campos_retangular("TM", 1, 1, self.A, self.B, self.F, xs, y)
            assert np.allclose(c["Ez"], 0, atol=1e-9)

    @pytest.mark.parametrize("tipo,m,n", [("TE", 2, 1), ("TM", 1, 1), ("TM", 2, 1)])
    def test_relacao_et_ht_via_impedancia_de_onda(self, tipo, m, n):
        x, y = np.array([0.0071, 0.0123]), np.array([0.0034, 0.0099])
        c = self._modo(tipo, m, n, x, y)
        fc = u3.frequencia_corte_retangular(tipo, m, n, self.A, self.B)
        z = u3.impedancia_onda(tipo, self.F, fc).real
        assert np.allclose(c["Ex"], z * c["Hy"], rtol=1e-9)
        assert np.allclose(c["Ey"], -z * c["Hx"], rtol=1e-9)

    def test_te10_perfil_senoidal(self):
        x = np.linspace(0, A90, 50)
        ey = u3.campo_ey_te10(x, A90, E0=7.0)
        assert ey.max() == pytest.approx(7.0, rel=1e-3)
        assert ey[0] == pytest.approx(0.0, abs=1e-12) and ey[-1] == pytest.approx(0.0, abs=1e-9)
        assert u3.campo_ey_te10(A90 / 2, A90, 7.0) == pytest.approx(7.0)

    def test_te10_grade_2d_uniforme_em_y(self):
        x, y = np.linspace(0, A90, 40), np.linspace(0, B90, 20)
        g = u3.campo_ey_te10_xy(x, y, A90, 3.0)
        assert g.shape == (20, 40)
        assert np.allclose(g, g[0])

    def test_ey_do_gerador_geral_bate_com_perfil_te10(self):
        f = 10 * GHZ
        x = np.linspace(0, A90, 30)
        h0 = 1.0
        c = u3.campos_retangular("TE", 1, 0, A90, B90, f, x, B90 / 2, h0)
        e0 = 2 * math.pi * f * 4e-7 * math.pi * A90 * h0 / math.pi
        assert np.abs(c["Ey"]).max() == pytest.approx(e0, rel=2e-3)
        assert np.allclose(np.abs(c["Ey"]), u3.campo_ey_te10(x, A90, e0), rtol=1e-9, atol=1e-6)

    def test_evanescente_decai_com_ramo_correto(self):
        # Abaixo do corte β = −jα: e^{−jβz} = e^{−αz}.
        c = u3.campos_retangular("TE", 1, 0, A90, B90, 5 * GHZ, A90 / 2, 0.0)
        assert np.isfinite(c["Hx"]).all()


# ---------------------------------------------------------------------------
# TE10: potência, E0 e perdas
# ---------------------------------------------------------------------------

class TestTE10:
    F = 10 * GHZ

    def test_potencia_formula_fechada(self):
        e0 = 5e4
        z = ETA0 / math.sqrt(1 - (6.557140376e9 / self.F) ** 2)
        assert u3.potencia_te10(e0, A90, B90, self.F) == pytest.approx(e0 ** 2 * A90 * B90 / (4 * z), rel=1e-6)

    def test_potencia_por_integracao_do_vetor_de_poynting(self):
        h0 = 1.0
        x, y = np.linspace(0, A90, 401), np.linspace(0, B90, 201)
        X, Y = np.meshgrid(x, y)
        c = u3.campos_retangular("TE", 1, 0, A90, B90, self.F, X, Y, h0)
        sz = 0.5 * np.real(c["Ex"] * np.conj(c["Hy"]) - c["Ey"] * np.conj(c["Hx"]))
        p_num = np.trapezoid(np.trapezoid(sz, x, axis=1), y)
        e0 = float(np.abs(c["Ey"]).max())
        assert p_num == pytest.approx(u3.potencia_te10(e0, A90, B90, self.F), rel=1e-4)

    def test_ida_e_volta_p_e0(self):
        for p in (1e-3, 1.0, 250.0, 5e5):
            e0 = u3.amplitude_e0_te10(p, A90, B90, self.F)
            assert u3.potencia_te10(e0, A90, B90, self.F) == pytest.approx(p, rel=1e-12)
        for e0 in (1.0, 1e3, 8e4):
            p = u3.potencia_te10(e0, A90, B90, self.F)
            assert u3.amplitude_e0_te10(p, A90, B90, self.F) == pytest.approx(e0, rel=1e-12)

    def test_1kw_em_wr90_10ghz(self):
        assert u3.amplitude_e0_te10(1000.0, A90, B90, self.F) == pytest.approx(9.27e4, rel=2e-3)

    def test_potencia_escala_com_e0_ao_quadrado(self):
        p1 = u3.potencia_te10(1e4, A90, B90, self.F)
        assert u3.potencia_te10(3e4, A90, B90, self.F) == pytest.approx(9 * p1, rel=1e-12)

    def test_potencia_zero_com_e0_zero(self):
        assert u3.potencia_te10(0.0, A90, B90, self.F) == 0.0
        assert u3.amplitude_e0_te10(0.0, A90, B90, self.F) == 0.0

    def test_sem_potencia_abaixo_do_corte(self):
        with pytest.raises(ValueError, match="não transporta"):
            u3.potencia_te10(1e3, A90, B90, 5 * GHZ)
        with pytest.raises(ValueError, match="não transporta"):
            u3.amplitude_e0_te10(1.0, A90, B90, 5 * GHZ)

    def test_potencia_negativa_rejeitada(self):
        with pytest.raises(ValueError):
            u3.amplitude_e0_te10(-1.0, A90, B90, self.F)

    def test_potencia_maxima_de_ruptura_wr90(self):
        pmax = u3.potencia_maxima_te10(A90, B90, self.F)
        assert 0.9e6 < pmax < 1.2e6  # ≈ 1 MW em ar seco
        assert pmax == pytest.approx(u3.potencia_te10(u3.E_RUPTURA_AR, A90, B90, self.F))

    def test_atenuacao_condutor_cobre_wr90(self):
        a_c = u3.atenuacao_condutor_te10(self.F, A90, B90, 5.8e7)
        a_db = u3.atenuacao_np_para_db(a_c)
        assert a_db == pytest.approx(0.1084, abs=2e-3)   # ≈ 0.11 dB/m (Pozar/Collin)

    def test_atenuacao_condutor_formula_independente(self):
        f, sigma = self.F, 5.8e7
        rs = math.sqrt(math.pi * f * 4e-7 * math.pi / sigma)
        k = 2 * math.pi * f / C0
        beta = math.sqrt(k ** 2 - (math.pi / A90) ** 2)
        esperado = rs / (A90 ** 3 * B90 * beta * k * ETA0) * (2 * B90 * math.pi ** 2 + A90 ** 3 * k ** 2)
        assert u3.atenuacao_condutor_te10(f, A90, B90, sigma) == pytest.approx(esperado, rel=1e-9)

    def test_atenuacao_condutor_diverge_perto_do_corte_e_cai_com_sigma(self):
        perto = u3.atenuacao_condutor_te10(6.7 * GHZ, A90, B90, 5.8e7)
        longe = u3.atenuacao_condutor_te10(10 * GHZ, A90, B90, 5.8e7)
        assert perto > longe
        pior = u3.atenuacao_condutor_te10(self.F, A90, B90, 3.5e7)  # alumínio
        assert pior > u3.atenuacao_condutor_te10(self.F, A90, B90, 5.8e7)

    def test_atenuacao_condutor_exige_modo_propagante(self):
        with pytest.raises(ValueError, match="propagante"):
            u3.atenuacao_condutor_te10(5 * GHZ, A90, B90, 5.8e7)

    def test_atenuacao_dieletrico(self):
        fc = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)
        assert u3.atenuacao_dieletrico(self.F, fc, 0.0) == 0.0
        k = 2 * math.pi * self.F / C0
        beta = k * math.sqrt(1 - (fc / self.F) ** 2)
        assert u3.atenuacao_dieletrico(self.F, fc, 1e-3) == pytest.approx(k ** 2 * 1e-3 / (2 * beta), rel=1e-12)

    def test_atenuacao_dieletrico_dobra_com_tan_delta(self):
        fc = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)
        assert u3.atenuacao_dieletrico(self.F, fc, 2e-3) == pytest.approx(2 * u3.atenuacao_dieletrico(self.F, fc, 1e-3))

    def test_atenuacao_dieletrico_validacoes(self):
        fc = u3.frequencia_corte_retangular("TE", 1, 0, A90, B90)
        with pytest.raises(ValueError):
            u3.atenuacao_dieletrico(self.F, fc, -1e-3)
        with pytest.raises(ValueError):
            u3.atenuacao_dieletrico(5 * GHZ, fc, 1e-3)

    def test_atenuacao_total(self):
        assert u3.atenuacao_total_np(0.01, 0.002) == pytest.approx(0.012)


class TestPerdasCondutorRetangulares:
    @pytest.mark.parametrize(
        "tipo,m,n,esperado",
        [
            ("TE", 1, 0, 0.0111784365),
            ("TE", 0, 1, 0.0218844410),
            ("TE", 1, 1, 0.0368471063),
            ("TM", 1, 1, 0.0296717759),
            ("TM", 2, 1, 0.0904722633),
        ],
    )
    def test_atenuacao_condutor_por_modo(self, tipo, m, n, esperado):
        alfa = u3.atenuacao_condutor_retangular(
            tipo, m, n, 20 * GHZ, A90, B90, 5.8e7
        )
        assert alfa == pytest.approx(esperado, rel=1e-8)

    def test_te10_preserva_resultado_da_api_anterior(self):
        nova = u3.atenuacao_condutor_retangular("TE", 1, 0, 10 * GHZ, A90, B90, 5.8e7)
        antiga = u3.atenuacao_condutor_te10(10 * GHZ, A90, B90, 5.8e7)
        assert nova == pytest.approx(antiga, rel=1e-12)

    def test_rejeita_modo_nao_propagante(self):
        with pytest.raises(ValueError, match="propagante"):
            u3.atenuacao_condutor_retangular("TM", 1, 1, 5 * GHZ, A90, B90, 5.8e7)


# ---------------------------------------------------------------------------
# Bessel e guia circular
# ---------------------------------------------------------------------------

class TestBesselECircular:
    def test_valores_conhecidos_de_j(self):
        assert u3.bessel_j(0, 0.0) == pytest.approx(1.0, abs=1e-14)
        assert u3.bessel_j(1, 0.0) == pytest.approx(0.0, abs=1e-14)
        assert u3.bessel_j(0, 1.0) == pytest.approx(0.7651976865579666, abs=1e-12)
        assert u3.bessel_j(1, 1.0) == pytest.approx(0.4400505857449335, abs=1e-12)
        assert u3.bessel_j(2, 5.0) == pytest.approx(0.04656511627775222, abs=1e-12)

    def test_recorrencia_de_bessel(self):
        x = np.linspace(0.5, 30, 25)
        lado = 2 * 3 / x * u3.bessel_j(3, x)
        assert np.allclose(lado, u3.bessel_j(2, x) + u3.bessel_j(4, x), atol=1e-12)

    def test_derivada(self):
        assert u3.bessel_jp(0, 2.0) == pytest.approx(-u3.bessel_j(1, 2.0), abs=1e-14)
        h = 1e-6
        num = (u3.bessel_j(2, 3.0 + h) - u3.bessel_j(2, 3.0 - h)) / (2 * h)
        assert u3.bessel_jp(2, 3.0) == pytest.approx(num, abs=1e-8)

    @pytest.mark.parametrize("n,m,esperado", [
        (0, 1, 2.404825557695773), (0, 2, 5.520078110286311), (0, 3, 8.653727912911012),
        (1, 1, 3.831705970207512), (1, 2, 7.015586669815619), (2, 1, 5.135622301840683),
    ])
    def test_raizes_de_j(self, n, m, esperado):
        assert u3.raiz_bessel_j(n, m) == pytest.approx(esperado, abs=1e-9)

    @pytest.mark.parametrize("n,m,esperado", [
        (0, 1, 3.831705970207512),   # J'0 = −J1
        (1, 1, 1.841183781340659), (2, 1, 3.054236928227140),
        (3, 1, 4.201188941210485), (1, 2, 5.331442773525032),
    ])
    def test_raizes_de_jp(self, n, m, esperado):
        assert u3.raiz_bessel_jp(n, m) == pytest.approx(esperado, abs=1e-9)

    def test_raiz_invalida(self):
        with pytest.raises(ValueError):
            u3.raiz_bessel_j(0, 0)
        with pytest.raises(ValueError):
            u3.raiz_bessel_jp(-1, 1)

    def test_corte_circular_te11_dominante(self):
        a = 0.01
        fc = u3.frequencia_corte_circular("TE", 1, 1, a)
        assert fc == pytest.approx(1.841183781340659 * C0 / (2 * math.pi * a), rel=1e-9)
        assert fc / GHZ == pytest.approx(8.785, abs=2e-3)
        modos = u3.listar_modos_circular(a)
        assert [nm for nm, _ in modos[:3]] == ["TE11", "TM01", "TE21"]
        assert u3.frequencia_corte_circular("TM", 0, 1, a) / GHZ == pytest.approx(11.474, abs=2e-3)

    def test_te01_e_tm11_degenerados(self):
        te01 = u3.frequencia_corte_circular("TE", 0, 1, 0.02)
        tm11 = u3.frequencia_corte_circular("TM", 1, 1, 0.02)
        assert te01 == pytest.approx(tm11, rel=1e-9)

    def test_corte_circular_dielectrico(self):
        ar = u3.frequencia_corte_circular("TM", 0, 1, 0.01)
        assert u3.frequencia_corte_circular("TM", 0, 1, 0.01, eps_r=4.0) == pytest.approx(ar / 2, rel=1e-12)

    def test_condicoes_de_contorno_circulares(self):
        a, f = 0.02, 12 * GHZ
        phi = np.linspace(0.2, 3.0, 5)
        te = u3.campos_circular("TE", 2, 1, a, f, a, phi)
        assert np.allclose(te["Ephi"], 0, atol=1e-8 * abs(te["Hz"]).max() + 1e-6)   # J'_n(ρ'a) = 0
        tm = u3.campos_circular("TM", 1, 1, a, f, a, phi)
        assert np.allclose(tm["Ez"], 0, atol=1e-9)                                     # J_n(ρa) = 0

    @pytest.mark.parametrize("tipo,n,m", [("TE", 1, 1), ("TE", 2, 1), ("TM", 1, 1), ("TM", 0, 1)])
    def test_relacoes_de_impedancia_circular(self, tipo, n, m):
        a, f = 0.02, 14 * GHZ
        rho, phi = np.array([0.0041, 0.0093]), np.array([0.6, 1.1])
        c = u3.campos_circular(tipo, n, m, a, f, rho, phi)
        fc = u3.frequencia_corte_circular(tipo, n, m, a)
        z = u3.impedancia_onda(tipo, f, fc).real
        mask = np.abs(c["Hphi"]) > 1e-12
        if mask.any():
            assert np.allclose(c["Erho"][mask], z * c["Hphi"][mask], rtol=1e-9)
        mask = np.abs(c["Hrho"]) > 1e-12
        assert np.allclose(c["Ephi"][mask], -z * c["Hrho"][mask], rtol=1e-9)

    def test_campos_circulares_rejeitam_rho_zero(self):
        with pytest.raises(ValueError):
            u3.campos_circular("TE", 1, 1, 0.02, 12 * GHZ, 0.0, 0.0)


# ---------------------------------------------------------------------------
# Cavidades ressonantes
# ---------------------------------------------------------------------------

class TestCavidades:
    def test_cavidade_cubica_te101(self):
        a = 0.1
        fr = u3.frequencia_ressonancia(1, 0, 1, a, a, a)
        assert fr == pytest.approx(C0 / (2 * a) * math.sqrt(2), rel=1e-12)
        assert fr / GHZ == pytest.approx(2.1199, abs=1e-3)

    def test_formula_geral(self):
        a, b, c = 0.05, 0.03, 0.04
        esperado = C0 / 2 * math.sqrt((1 / a) ** 2 + (2 / b) ** 2 + (3 / c) ** 2)
        assert u3.frequencia_ressonancia(1, 2, 3, a, b, c) == pytest.approx(esperado, rel=1e-12)

    def test_comprimento_de_onda_ressonante(self):
        fr = u3.frequencia_ressonancia(1, 0, 1, 0.05, 0.03, 0.04)
        assert u3.comprimento_onda_ressonante(fr) == pytest.approx(C0 / fr)
        assert u3.comprimento_onda_ressonante(fr, eps_r=4.0) == pytest.approx(C0 / (2 * fr))

    def test_preenchimento_dieletrico(self):
        ar = u3.frequencia_ressonancia(1, 0, 1, 0.05, 0.03, 0.04)
        assert u3.frequencia_ressonancia(1, 0, 1, 0.05, 0.03, 0.04, eps_r=9.0) == pytest.approx(ar / 3)

    def test_degenerescencia_do_cubo(self):
        modos = dict(u3.listar_modos_cavidade(0.1, 0.1, 0.1))
        assert modos["TE101"] == pytest.approx(modos["TM110"], rel=1e-12)
        assert modos["TE011"] == pytest.approx(modos["TE101"], rel=1e-12)

    def test_modo_dominante_depende_das_dimensoes(self):
        # c > a > b: dominante TE101 (m=1, p=1).
        assert u3.listar_modos_cavidade(0.05, 0.03, 0.08)[0][0] == "TE101"
        # b > a (e c grande): o modo TE011 passa a ser o de menor fr.
        assert u3.listar_modos_cavidade(0.03, 0.05, 0.08)[0][0] == "TE011"

    def test_lista_ordenada_e_truncada(self):
        modos = u3.listar_modos_cavidade(0.05, 0.03, 0.04, quantidade=6)
        assert len(modos) == 6
        frs = [f for _, f in modos]
        assert frs == sorted(frs)

    @pytest.mark.parametrize("tipo,m,n,p", [
        ("TE", 1, 1, 0), ("TE", 0, 0, 1), ("TM", 1, 0, 1), ("TM", 0, 1, 1), ("TM", 0, 0, 0),
    ])
    def test_modos_invalidos(self, tipo, m, n, p):
        with pytest.raises(ValueError):
            u3.validar_modo_cavidade(tipo, m, n, p)

    @pytest.mark.parametrize("tipo,m,n,p", [("TE", 1, 0, 1), ("TM", 1, 1, 0), ("TM", 1, 1, 1), ("TE", 0, 1, 1)])
    def test_modos_validos(self, tipo, m, n, p):
        assert u3.validar_modo_cavidade(tipo, m, n, p) == tipo

    def test_entradas_invalidas(self):
        with pytest.raises(ValueError):
            u3.frequencia_ressonancia(0, 0, 0, 0.1, 0.1, 0.1)
        with pytest.raises(ValueError):
            u3.frequencia_ressonancia(1, 0, 1, 0.1, -0.1, 0.1)
        with pytest.raises(ValueError):
            u3.comprimento_onda_ressonante(0.0)


# ---------------------------------------------------------------------------
# Fibras ópticas
# ---------------------------------------------------------------------------

class TestFibras:
    N1, N2 = 1.48, 1.46

    def test_ngulo_critico(self):
        assert u3.angulo_critico_graus(self.N1, self.N2) == pytest.approx(
            math.degrees(math.asin(self.N2 / self.N1)), rel=1e-12)
        assert u3.angulo_critico_graus(self.N1, self.N2) == pytest.approx(80.57, abs=0.01)

    def test_abertura_numerica_e_aceitacao(self):
        na = u3.abertura_numerica(self.N1, self.N2)
        assert na == pytest.approx(math.sqrt(self.N1 ** 2 - self.N2 ** 2), rel=1e-12)
        assert na == pytest.approx(0.2425, abs=1e-4)
        assert u3.angulo_aceitacao_graus(self.N1, self.N2) == pytest.approx(14.03, abs=0.01)

    def test_aceitacao_com_meio_externo(self):
        na = u3.abertura_numerica(self.N1, self.N2)
        th = u3.angulo_aceitacao_graus(self.N1, self.N2, n0=1.33)
        assert 1.33 * math.sin(math.radians(th)) == pytest.approx(na, rel=1e-12)

    def test_aceitacao_total_quando_na_maior_que_n0(self):
        assert u3.angulo_aceitacao_graus(1.6, 1.0, n0=1.0) == 90.0

    def test_na_pelo_angulo_critico(self):
        # NA = n1·cos θc  (θc medido da normal)
        na = u3.abertura_numerica(self.N1, self.N2)
        assert na == pytest.approx(self.N1 * math.cos(math.radians(u3.angulo_critico_graus(self.N1, self.N2))), rel=1e-12)

    def test_inverter_na_para_n2(self):
        # n2 = √(n1² − NA²): ida e volta deve recuperar o n2 original
        na = u3.abertura_numerica(self.N1, self.N2)
        assert u3.na_para_n2(self.N1, na) == pytest.approx(self.N2, rel=1e-12)

    def test_inverter_na_para_n2_exemplo_pratico(self):
        # Fibra típica: n1 = 1.45, NA = 0.1 → n2 ≈ 1.44655
        n2 = u3.na_para_n2(1.45, 0.1)
        assert n2 == pytest.approx(math.sqrt(1.45 ** 2 - 0.1 ** 2), rel=1e-12)
        assert n2 == pytest.approx(1.44655, abs=1e-5)
        # O resultado deve satisfazer n1 > n2 (guiamento)
        assert 1.0 < n2 < 1.45

    def test_na_para_n2_invalido(self):
        with pytest.raises(ValueError, match="NA deve ser menor que n1"):
            u3.na_para_n2(1.45, 1.45)
        with pytest.raises(ValueError, match="NA deve ser menor que n1"):
            u3.na_para_n2(1.45, 2.0)
        with pytest.raises(ValueError):
            u3.na_para_n2(1.45, -0.1)
        with pytest.raises(ValueError):
            u3.na_para_n2(0.0, 0.1)

    def test_na_zero_recupera_n1(self):
        # NA = 0 ⟹ n2 = n1 (sem guiamento, mas matematicamente consistente)
        assert u3.na_para_n2(1.45, 0.0) == pytest.approx(1.45, rel=1e-12)

    def test_delta(self):
        assert u3.diferenca_relativa_indices(self.N1, self.N2) == pytest.approx((self.N1 ** 2 - self.N2 ** 2) / (2 * self.N1 ** 2))

    def test_indices_invalidos(self):
        with pytest.raises(ValueError, match="n1 > n2"):
            u3.abertura_numerica(1.45, 1.46)
        with pytest.raises(ValueError):
            u3.angulo_critico_graus(1.46, 1.46)
        with pytest.raises(ValueError):
            u3.abertura_numerica(-1.0, 1.0)

    def test_frequencia_normalizada(self):
        na = 0.1273
        v = u3.frequencia_normalizada(4.1e-6, 1550e-9, na)
        assert v == pytest.approx(2 * math.pi * 4.1e-6 / 1550e-9 * na, rel=1e-12)
        assert v == pytest.approx(2.116, abs=2e-3)

    def test_regime_monomodo_na_fronteira(self):
        assert u3.V_CORTE_MONOMODO == pytest.approx(2.4048, abs=1e-4)
        assert u3.V_CORTE_MONOMODO == pytest.approx(u3.raiz_bessel_j(0, 1), abs=1e-9)
        assert u3.e_monomodo(2.40) is True
        assert u3.e_monomodo(2.41) is False
        assert u3.e_monomodo(u3.V_CORTE_MONOMODO) is False  # V = 2.4048 já admite o 2º modo

    def test_raio_maximo_e_lambda_de_corte_sao_consistentes(self):
        na, lam = 0.13, 1310e-9
        a_max = u3.raio_maximo_monomodo(lam, na)
        assert u3.frequencia_normalizada(a_max, lam, na) == pytest.approx(u3.V_CORTE_MONOMODO, rel=1e-12)
        assert u3.lambda_corte_monomodo(a_max, na) == pytest.approx(lam, rel=1e-12)
        assert u3.e_monomodo(u3.frequencia_normalizada(0.9 * a_max, lam, na))
        assert not u3.e_monomodo(u3.frequencia_normalizada(1.1 * a_max, lam, na))

    def test_numero_de_modos_multimodo(self):
        v = u3.frequencia_normalizada(25e-6, 850e-9, 0.2425)
        assert v == pytest.approx(44.9, abs=0.1)
        assert u3.numero_modos_degrau(v) == round(v ** 2 / 2)
        assert u3.numero_modos_degrau(0.5) == 1

    def test_entradas_invalidas_v(self):
        with pytest.raises(ValueError):
            u3.frequencia_normalizada(0.0, 1550e-9, 0.1)
        with pytest.raises(ValueError):
            u3.raio_maximo_monomodo(1550e-9, 0.0)


# ---------------------------------------------------------------------------
# Orçamento de enlace
# ---------------------------------------------------------------------------

class TestEnlace:
    def test_conversoes_dbm_mw(self):
        assert u3.mw_para_dbm(1.0) == pytest.approx(0.0)
        assert u3.dbm_para_mw(0.0) == pytest.approx(1.0)
        assert u3.dbm_para_mw(10.0) == pytest.approx(10.0)
        assert u3.dbm_para_mw(-30.0) == pytest.approx(1e-3)
        assert u3.mw_para_dbm(u3.dbm_para_mw(-17.3)) == pytest.approx(-17.3)
        with pytest.raises(ValueError):
            u3.mw_para_dbm(0.0)

    def test_atenuacao_de_enlace(self):
        e = u3.orcamento_enlace(0.0, 0.35, 20.0, 2, 0.5, 4, 0.1, -28.0)
        assert e.perda_fibra == pytest.approx(7.0)
        assert e.perda_conectores == pytest.approx(1.0)
        assert e.perda_emendas == pytest.approx(0.4)
        assert e.perda_total == pytest.approx(8.4)
        assert e.p_saida_dbm == pytest.approx(-8.4)
        assert e.p_saida_mw == pytest.approx(10 ** (-0.84))
        assert e.p_entrada_mw == pytest.approx(1.0)

    def test_margem_e_alcance_maximo(self):
        e = u3.orcamento_enlace(0.0, 0.35, 20.0, 2, 0.5, 4, 0.1, -28.0)
        assert e.margem_db == pytest.approx(-8.4 + 28.0)
        assert e.comprimento_max_km == pytest.approx((28.0 - 1.4) / 0.35)
        # Em L = Lmax a margem é nula.
        no_limite = u3.orcamento_enlace(0.0, 0.35, e.comprimento_max_km, 2, 0.5, 4, 0.1, -28.0)
        assert no_limite.margem_db == pytest.approx(0.0, abs=1e-9)

    def test_potencia_em_mw_consistente_com_perda_linear(self):
        e = u3.orcamento_enlace(3.0, 0.2, 10.0)
        assert e.p_saida_mw == pytest.approx(e.p_entrada_mw * 10 ** (-e.perda_total / 10))

    def test_enlace_inviavel_tem_margem_negativa(self):
        e = u3.orcamento_enlace(0.0, 0.5, 100.0, sensibilidade_dbm=-30.0)
        assert e.p_saida_dbm == pytest.approx(-50.0)
        assert e.margem_db < 0

    def test_sem_atenuacao_alcance_infinito_se_cabe(self):
        assert math.isinf(u3.orcamento_enlace(0.0, 0.0, 10.0, sensibilidade_dbm=-30).comprimento_max_km)
        assert u3.orcamento_enlace(0.0, 0.0, 10.0, 3, 20.0, sensibilidade_dbm=-30).comprimento_max_km == 0.0

    def test_atenuacao_linear_com_distancia(self):
        p10 = u3.orcamento_enlace(0.0, 0.2, 10.0).p_saida_dbm
        p20 = u3.orcamento_enlace(0.0, 0.2, 20.0).p_saida_dbm
        assert p10 - p20 == pytest.approx(2.0)

    @pytest.mark.parametrize("kwargs", [
        dict(alpha_db_km=-0.1), dict(comprimento_km=-1.0), dict(n_conectores=1.5),
        dict(perda_conector_db=-0.5), dict(n_emendas=-1),
    ])
    def test_entradas_invalidas(self, kwargs):
        base = dict(p_entrada_dbm=0.0, alpha_db_km=0.2, comprimento_km=10.0)
        base.update(kwargs)
        with pytest.raises(ValueError):
            u3.orcamento_enlace(**base)


# ---------------------------------------------------------------------------
# Interface (testes de fumaça; pulados sem tkinter / display)
# ---------------------------------------------------------------------------

def _coletar(widget, tipo):
    achados = []
    for filho in widget.winfo_children():
        if isinstance(filho, tipo):
            achados.append(filho)
        achados.extend(_coletar(filho, tipo))
    return achados


@pytest.fixture(scope="module")
def app():
    pytest.importorskip("tkinter")
    pytest.importorskip("customtkinter")
    from ui.app import App
    try:
        janela = App()
    except Exception as erro:  # TclError sem display
        pytest.skip(f"Sem display gráfico: {erro}")
    janela.update()
    yield janela
    janela.destroy()


class TestInterfaceUnidade3:
    @staticmethod
    def _texto(calc):
        return calc.painel.get("1.0", "end")

    def _calculadoras(self, app):
        from ui.componentes import CalculadoraBase
        quadro = app._telas["Unidade 3"]
        for rotulo in quadro._classes:
            quadro.selecionar(rotulo)
        return _coletar(quadro, CalculadoraBase)

    def test_unidade3_e_o_frame_novo_com_tres_subabas(self, app):
        from ui.unidade3_frame import Unidade3Frame
        quadro = app._telas["Unidade 3"]
        assert isinstance(quadro, Unidade3Frame)
        assert set(quadro._telas) == {"Guias Retangulares", "Cavidades Ressonantes", "Fibras Ópticas"}
        assert len(self._calculadoras(app)) == 3

    def test_subabas_criadas_sob_demanda(self, app):
        from ui.unidade3_frame import Unidade3Frame
        quadro = Unidade3Frame(app)
        try:
            assert quadro._telas["Guias Retangulares"] is not None
            assert quadro._telas["Cavidades Ressonantes"] is None
            assert quadro._telas["Fibras Ópticas"] is None

            quadro.abas._segmented_button_callback("Cavidades Ressonantes")
            cavidade = quadro._telas["Cavidades Ressonantes"]
            quadro.selecionar("Cavidades Ressonantes")
            assert quadro._telas["Cavidades Ressonantes"] is cavidade
        finally:
            quadro.destroy()

    def test_guia_retangular_nao_cria_graficos_te(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        assert guia.figura is None
        assert guia.canvas is None
        assert guia._area_grafico is None

    def test_guias_e_cavidades_sem_subtitulos(self, app):
        import customtkinter as ctk

        quadro = app._telas["Unidade 3"]
        textos_antigos = (
            "Resolve Helmholtz transversal",
            "fr = (v/2)",
            "Eixo de referência z",
        )
        for aba, nome in (
            ("Guias Retangulares", "Guias Retangulares"),
            ("Cavidades Ressonantes", "Cavidades Ressonantes"),
        ):
            quadro.selecionar(aba)
            calculadora = quadro._telas[nome]
            textos = " ".join(
                str(label.cget("text"))
                for label in _coletar(calculadora, ctk.CTkLabel)
            )
            assert all(texto not in textos for texto in textos_antigos)

    def test_fibras_nao_exibe_grafico_ou_campos_de_perdas_fixadas(self, app):
        import customtkinter as ctk

        quadro = app._telas["Unidade 3"]
        quadro.selecionar("Fibras Ópticas")
        fibra = quadro._telas["Fibras Ópticas"]
        assert fibra.figura is None
        assert fibra._area_grafico is None
        assert set(fibra._campos) == {"n1", "n2", "n0", "a", "lam", "pin", "alfa", "L"}
        fibra.preencher_exemplo()
        fibra.calcular()
        assert fibra.figura is None
        assert fibra.canvas is None
        texto = self._texto(fibra)
        assert "Perda na fibra" in texto and "Pout entregue" in texto
        assert "conector" not in texto.lower()
        assert "emenda" not in texto.lower()
        assert "sensibilidade" not in texto.lower()
        assert "margem" not in texto.lower()
        assert "Alcance máximo" not in texto
        assert "Modos guiados" not in texto
        assert "Fibra degrau" not in " ".join(
            str(label.cget("text"))
            for label in _coletar(fibra, ctk.CTkLabel)
        )

    def test_exemplos_calculam_sem_erro(self, app):
        for calc in self._calculadoras(app):
            calc.preencher_exemplo()
            calc.calcular()
            texto = self._texto(calc)
            assert "Não foi possível calcular" not in texto, texto
            assert "Operação numérica inválida" not in texto, texto

    def test_exemplo_wr90_mostra_fc_e_te10(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        guia.preencher_exemplo()
        guia.calcular()
        texto = self._texto(guia)
        assert "6.55714" in texto and "Propagante" in texto
        assert "αc" in texto
        assert "E0 =" not in texto
        assert "Z_TE" not in texto
        assert "Conferência vf·vg" not in texto
        assert "Equação de Helmholtz" not in texto
        assert "Perda em L" not in texto
        assert "Potência restante em L" not in texto
        assert {"dir_pot", "val_pot"}.isdisjoint(guia._campos)
        valores = {chave: campo.obter() for chave, campo in guia._campos.items()}
        secoes = guia.executar(valores)
        modos = next(linhas for titulo, linhas in secoes if titulo == "4. Modos do guia")
        assert len(modos[0][1].split(",  ")) == 8
        modo_dominante = next(linhas for titulo, linhas in secoes if titulo == "5. Modo dominante TE10")
        assert {nome for nome, _ in modo_dominante} == {
            "fc(TE10)", "Faixa monomodo (TE10 apenas)", "Regime do TE10 em f",
        }
        assert any(titulo == "6. Perdas (TE10)" for titulo, _ in secoes)

    @pytest.mark.parametrize(("tipo", "m", "n"), [("TE", 0, 1), ("TE", 1, 1), ("TM", 1, 1)])
    def test_perdas_do_modo_retangular_selecionado(self, app, tipo, m, n):
        quadro = app._telas["Unidade 3"]
        quadro.selecionar("Guias Retangulares")
        guia = quadro._telas["Guias Retangulares"]
        guia.preencher_exemplo()
        guia._campos["tipo"].definir(tipo)
        guia._campos["m"].definir(str(m))
        guia._campos["n"].definir(str(n))
        guia._campos["f"].definir("20")
        valores = {chave: campo.obter() for chave, campo in guia._campos.items()}
        guia.calcular()
        assert f"6. Perdas ({tipo}{m}{n})" in self._texto(guia)
        assert "Não foi possível calcular" not in self._texto(guia)
        secoes = guia.executar(valores)
        titulo, perdas = next(
            (titulo, linhas) for titulo, linhas in secoes if titulo == f"6. Perdas ({tipo}{m}{n})"
        )
        alfa_c = next(valor for nome, valor in perdas if nome.startswith("αc"))
        assert "Np/m" in alfa_c
        assert float(alfa_c.split(" ")[0].replace(",", ".")) > 0

    def test_perdas_indisponiveis_se_modo_nao_propaga(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        guia.preencher_exemplo()
        guia._campos["tipo"].definir("TE")
        guia._campos["m"].definir("2")
        guia._campos["n"].definir("0")
        guia._campos["f"].definir("10")
        secoes = guia.executar({chave: campo.obter() for chave, campo in guia._campos.items()})
        _, perdas = next(
            (titulo, linhas) for titulo, linhas in secoes if titulo == "6. Perdas (TE20)"
        )
        assert any("não propaga" in valor for _, valor in perdas)

    def test_dropdown_wr_preenche_dimensoes(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        guia._campos["guia"].definir("WR-187 (47.55 × 22.15 mm)")
        guia._ao_escolher_guia("WR-187 (47.55 × 22.15 mm)")
        assert float(guia._campos["a"].obter()) == pytest.approx(47.5488, abs=1e-3)
        assert float(guia._campos["b"].obter()) == pytest.approx(22.1488, abs=1e-3)

    def test_frequencia_abaixo_do_corte_nao_falha(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        guia.preencher_exemplo()
        guia._campos["f"].definir("5")
        guia.calcular()
        texto = self._texto(guia)
        assert "Evanescente" in texto and "Não foi possível" not in texto

    def test_entrada_invalida_gera_mensagem_amigavel(self, app):
        guia = app._telas["Unidade 3"]._telas["Guias Retangulares"]
        guia.preencher_exemplo()
        guia._campos["m"].definir("1.5")
        guia.calcular()
        assert "Não foi possível calcular" in self._texto(guia)
        guia._campos["m"].definir("0")
        guia._campos["n"].definir("0")
        guia.calcular()
        assert "TE00" in self._texto(guia)

    def test_cavidade_modo_invalido(self, app):
        quadro = app._telas["Unidade 3"]
        quadro.selecionar("Cavidades Ressonantes")
        cav = quadro._telas["Cavidades Ressonantes"]
        cav.preencher_exemplo()
        cav._campos["p"].definir("0")      # TE101 → TE100 não existe
        cav.calcular()
        assert "Não foi possível calcular" in self._texto(cav)

    def test_fibra_indices_invalidos(self, app):
        quadro = app._telas["Unidade 3"]
        quadro.selecionar("Fibras Ópticas")
        fibra = quadro._telas["Fibras Ópticas"]
        fibra.preencher_exemplo()
        fibra._campos["n2"].definir("1.50")
        fibra.calcular()
        assert "n1 > n2" in self._texto(fibra)

    def test_navegacao_para_unidade3(self, app):
        for chave in ("Home", "Unidade 3", "Unidade 1", "Unidade 3"):
            app.abrir(chave)
            app.update()
