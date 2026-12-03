import math
import unittest

import numpy as np

from core import unidade2_calculos as u2

class TestCartaSmith(unittest.TestCase):
    def test_carga_casada(self):
        r=u2.parametros_smith(50,50)
        self.assertAlmostEqual(abs(r["gamma_l"]),0)
        self.assertAlmostEqual(r["roe"],1)
    def test_carga_curto_e_aberto(self):
        curto=u2.parametros_smith(0,50)
        aberto=u2.parametros_smith(complex(1e30),50)
        self.assertAlmostEqual(curto["gamma_l"].real,-1)
        self.assertAlmostEqual(aberto["gamma_l"].real,1)
    def test_exemplo_slide_z_18_j60_z0_60(self):
        r=u2.parametros_smith(18+60j,60)
        self.assertAlmostEqual(r["modulo_gamma"],0.7442468312,places=8)
    def test_quarto_de_onda(self):
        r=u2.transformador_quarto_onda(50,170)
        self.assertAlmostEqual(r["z_transformador"],math.sqrt(8500))
    def test_quarto_onda_rejeita_carga_complexa(self):
        with self.assertRaises(ValueError): u2.transformador_quarto_onda(50,100+10j)
    def test_rotacao_quarto_de_onda(self):
        z=u2.impedancia_ao_longo_da_linha(100,50,.25)
        self.assertAlmostEqual(z.real,25,places=9)
        self.assertAlmostEqual(z.imag,0,places=9)
    def test_casamento_serie_tem_duas_solucao(self):
        r=u2.casamento_elemento_serie(35-50j,100)
        self.assertGreaterEqual(len(r),1)
        for x in r:
            self.assertAlmostEqual(x["z_no_ponto"].real,1,places=7)
            self.assertAlmostEqual(x["z_no_ponto"].imag+x["reatancia_normalizada"],0,places=7)
    def test_toco_simples_cancela_susceptancia(self):
        sols=u2.casamento_toco_simples(200+160j,100,"curto")
        self.assertEqual(len(sols),2)
        for s in sols:
            self.assertAlmostEqual(s["y_ponto"].real,1,places=7)
            self.assertAlmostEqual(s["y_ponto"].imag+s["b_stub"],0,places=7)
    def test_toco_aberto(self):
        sols=u2.casamento_toco_simples(25+90j,50,"aberto")
        self.assertEqual(len(sols),2)
        self.assertTrue(all(0<=s["l_lambda"]<.5 for s in sols))
    def test_toco_serie_simples(self):
        sols=u2.casamento_toco_serie_simples(200+160j,100,"curto")
        self.assertEqual(len(sols),2)
        for r in sols:
            self.assertAlmostEqual(r["z_ponto"].real,1,places=7)
            self.assertAlmostEqual(r["z_ponto"].imag+r["x_stub"],0,places=7)
    def test_toco_duplo(self):
        sols=u2.casamento_toco_duplo(50+20j,50,.125,"curto")
        self.assertEqual(len(sols),2)
        for r in sols:
            self.assertAlmostEqual(r["y_apos_espacamento"].real,1,places=7)
            self.assertAlmostEqual(r["y_apos_espacamento"].imag+r["b2"],0,places=7)
    def test_gamma_medida_por_roe(self):
        g=u2.gamma_por_roe_e_minimo(3,.0)
        self.assertAlmostEqual(abs(g),.5)
        self.assertAlmostEqual(g.real,-.5,places=7)
    def test_medicao_exemplo_slotted_line(self):
        # Slide: ROE=3, Δl=40 cm (λ=80 cm), Imin=12 cm.
        g=u2.gamma_por_roe_e_minimo(3,.12/.80,"corrente")
        self.assertAlmostEqual(abs(g),.5)
        self.assertAlmostEqual(math.degrees(math.atan2(g.imag,g.real)), 108, places=6)
        gv=u2.gamma_por_roe_e_minimo(3,.12/.80,"tensao")
        self.assertAlmostEqual(math.degrees(math.atan2(gv.imag,gv.real)), -72, places=6)
    def test_transitorio_reflexao_carga(self):
        r=u2.simular_transitorio(50,50,100,1e-6,1,"degrau",tempo_final_s=4e-6)
        self.assertAlmostEqual(r.gamma_gerador,0)
        self.assertAlmostEqual(r.gamma_carga,1/3)
        self.assertAlmostEqual(r.tensao_carga[100],2/3,places=5)
    def test_transitorio_entrada_so_ve_reflexao_apos_ida_e_volta(self):
        # Zg=Z0, ZL=3Z0 -> ΓL=0,5; entrada: 0,5 V até 2τ, depois 0,75 V.
        r=u2.simular_transitorio(50,50,150,1e-6,1,"degrau",tempo_final_s=6e-6)
        self.assertAlmostEqual(r.tensao_entrada[150],0.5,places=6)
        self.assertAlmostEqual(r.tensao_entrada[250],0.75,places=6)
    def test_transitorio_valor_final_com_gamma_gerador_nao_nulo(self):
        r=u2.simular_transitorio(50,150,25,1e-6,1,"degrau",tempo_final_s=40e-6)
        self.assertAlmostEqual(r.tensao_entrada[-1],25/175,places=3)
        self.assertAlmostEqual(r.tensao_carga[-1],25/175,places=3)
    def test_abcd_linha_sem_comprimento(self):
        A,B,C,D=u2.parametro_abcd_linha(50,0+2j,0)
        self.assertEqual((A,B,C,D),(1+0j,0j,0j,1+0j))
    def test_matriz_y_sinais_de_portas(self):
        # Para uma linha recíproca com B != 0, y12 = y21 = -1/B.
        y=u2.matriz_y_de_abcd(2,50,0.06,2)
        self.assertAlmostEqual(y[1].real,-0.02)
        self.assertAlmostEqual(y[2].real,-0.02)
    def test_rede_dos_exercicios_11_a_13(self):
        r=u2.analisar_rede_serie_shunt(25,50,50)
        self.assertTrue(r["reciproca"])
        self.assertFalse(r["sem_perdas"])
        self.assertAlmostEqual(r["s"][2].real,.5,places=8)
        self.assertAlmostEqual(r["il_db"],6.020599913,places=6)
        self.assertTrue(math.isinf(r["rl1_db"]))
        self.assertAlmostEqual(r["rl2_db"],12.0411998,places=6)



# ===========================================================================
# Carta de Smith interativa (core/smith_chart.py)
# Executam com pytest e com unittest (python -m unittest discover).
# ===========================================================================
import cmath
import random

from core import smith_chart as sc


def _cargas_aleatorias(n=60, semente=7):
    rng = random.Random(semente)
    return [complex(rng.uniform(0.02, 20), rng.uniform(-20, 20)) for _ in range(n)]


class TestConversoesSmith(unittest.TestCase):
    def test_z_gamma_z_ida_e_volta(self):
        for z in _cargas_aleatorias() + [1, 0.0, 1j, -1j, 0.2 + 5j]:
            with self.subTest(z=z):
                self.assertAlmostEqual(abs(sc.gamma_para_z(sc.z_para_gamma(z)) - z), 0, places=9)

    def test_gamma_z_gamma_ida_e_volta(self):
        rng = random.Random(3)
        for _ in range(60):
            g = cmath.rect(rng.uniform(0, 0.99), rng.uniform(-math.pi, math.pi))
            with self.subTest(g=g):
                self.assertAlmostEqual(abs(sc.z_para_gamma(sc.gamma_para_z(g)) - g), 0, places=12)

    def test_pontos_notaveis(self):
        self.assertAlmostEqual(abs(sc.z_para_gamma(1)), 0)
        self.assertAlmostEqual(sc.z_para_gamma(0), -1)
        self.assertAlmostEqual(sc.z_para_gamma(complex(math.inf, 0)), 1)
        self.assertAlmostEqual(abs(sc.z_para_gamma(1j) - 1j), 0)
        self.assertAlmostEqual(sc.z_para_gamma(2), 1 / 3)
        self.assertTrue(math.isinf(sc.gamma_para_z(1).real))

    def test_admitancia_e_oposta_na_carta(self):
        for z in _cargas_aleatorias(20):
            g = sc.z_para_gamma(z)
            y = sc.z_para_y(z)
            self.assertAlmostEqual(abs(y - 1 / z), 0, places=12)
            self.assertAlmostEqual(abs(sc.gamma_plot(y) + g), 0, places=10)
            self.assertAlmostEqual(abs(sc.gamma_para_y(g) - y), 0, places=9)
            self.assertAlmostEqual(abs(sc.y_para_gamma(y) - g), 0, places=10)

    def test_normalizacao_e_singularidade(self):
        self.assertEqual(sc.normalizar(100 + 50j, 50), 2 + 1j)
        self.assertEqual(sc.desnormalizar(2 + 1j, 50), 100 + 50j)
        with self.assertRaises(ValueError): sc.z_para_gamma(-1)
        with self.assertRaises(ValueError): sc.normalizar(50, 0)


class TestGeometriaSmith(unittest.TestCase):
    def test_circulos_de_resistencia(self):
        for r in (0, 0.2, 0.5, 1, 2, 5):
            c = sc.circulo_resistencia(r)
            self.assertAlmostEqual(c.cx, r / (r + 1)); self.assertAlmostEqual(c.cy, 0)
            self.assertAlmostEqual(c.raio, 1 / (r + 1))
            # todos os pontos do círculo têm Re{z} = r (e passam por Γ = 1)
            for g in sc.pontos_circulo(c, 73)[:-1]:
                if abs(g - 1) > 1e-6:
                    self.assertAlmostEqual(sc.gamma_para_z(g).real, r, places=6)

    def test_circulos_de_reatancia(self):
        for x in (0.2, 0.5, 1, 2, 5, -0.2, -0.5, -1, -2, -5):
            c = sc.circulo_reatancia(x)
            self.assertAlmostEqual(c.cx, 1.0); self.assertAlmostEqual(c.cy, 1 / x)
            self.assertAlmostEqual(c.raio, 1 / abs(x))
            arco = sc.pontos_arco_reatancia(x)
            self.assertLessEqual(np_max_abs(arco), 1 + 1e-12)
            for g in arco:    # pontos do arco estão sobre o círculo e têm Im{z} = x
                self.assertAlmostEqual(abs(g - complex(c.cx, c.cy)), c.raio, places=9)
                if abs(g - 1) > 1e-6:
                    self.assertAlmostEqual(sc.gamma_para_z(g).imag, x, places=5)

    def test_invalidos(self):
        with self.assertRaises(ValueError): sc.circulo_reatancia(0)
        with self.assertRaises(ValueError): sc.circulo_resistencia(-1)
        with self.assertRaises(ValueError): sc.circulo_roe(0.5)

    def test_circulo_roe(self):
        c = sc.circulo_roe(3)
        self.assertEqual((c.cx, c.cy), (0.0, 0.0)); self.assertAlmostEqual(c.raio, 0.5)
        for roe in (1, 1.5, 3, 10):
            self.assertAlmostEqual(u2.roe(sc.circulo_roe(roe).raio), roe, places=9)
        # a ROE do círculo que passa pela carga é a ROE da carga
        zl = 18 + 60j
        r = sc.estado_carga(zl, 60).roe
        self.assertAlmostEqual(sc.circulo_roe(r).raio, abs(u2.coeficiente_reflexao(zl, 60)))


def np_max_abs(a):
    return float(max(abs(x) for x in a))


class TestEscalasEPontos(unittest.TestCase):
    def test_escalas_wtg_wtl(self):
        self.assertAlmostEqual(sc.wtg_lambda(-1), 0.0)
        self.assertAlmostEqual(sc.wtg_lambda(1), 0.25)
        self.assertAlmostEqual(sc.wtg_lambda(1j), 0.125)
        for g in (0.3 + 0.2j, -0.5j, -0.4 + 0.1j):
            self.assertAlmostEqual((sc.wtg_lambda(g) + sc.wtl_lambda(g)) % 0.5, 0.0, places=9)

    def test_rotacao_e_distancia(self):
        gl = u2.coeficiente_reflexao(30 + 60j, 50)
        for d in (0.0, 0.05, 0.1, 0.33, 0.49):
            gd = sc.gamma_na_distancia(gl, d)
            self.assertAlmostEqual(abs(gd), abs(gl))
            self.assertAlmostEqual(sc.distancia_desde_carga(gl, gd), d, places=9)
            self.assertAlmostEqual(sc.wtg_lambda(gd) % 0.5, (sc.wtg_lambda(gl) + d) % 0.5, places=9)
        # d = λ/2 volta ao ponto de partida
        self.assertAlmostEqual(abs(sc.gamma_na_distancia(gl, 0.5) - gl), 0, places=9)
        # λ/4 inverte a impedância normalizada
        z = sc.gamma_para_z(sc.gamma_na_distancia(sc.z_para_gamma(2 + 1j), 0.25))
        self.assertAlmostEqual(abs(z - 1 / (2 + 1j)), 0, places=9)

    def test_arco_de_rotacao_horario(self):
        arco = sc.arco_rotacao(0.5, 0.1)
        self.assertAlmostEqual(abs(arco[0] - 0.5), 0)
        self.assertAlmostEqual(abs(arco[-1] - 0.5 * cmath.exp(-1j * 0.4 * math.pi)), 0, places=12)
        self.assertTrue(all(abs(abs(g) - 0.5) < 1e-12 for g in arco))
        fases = [cmath.phase(g) for g in arco]
        self.assertTrue(all(b < a for a, b in zip(fases, fases[1:])))

    def test_analisar_ponto(self):
        gl = sc.z_para_gamma(2 + 1j)
        p = sc.analisar_ponto(gl, gl)
        self.assertAlmostEqual(abs(p.z - (2 + 1j)), 0, places=12)
        self.assertAlmostEqual(abs(p.y - 1 / (2 + 1j)), 0, places=12)
        self.assertAlmostEqual(p.roe, (1 + abs(gl)) / (1 - abs(gl)))
        self.assertAlmostEqual(p.d_desde_carga, 0.0, places=9)
        self.assertTrue(math.isnan(sc.analisar_ponto(0).wtg))

    def test_estado_carga(self):
        e = sc.estado_carga(100 + 50j, 50, 0.125)
        self.assertAlmostEqual(abs(e.z_d_n - u2.impedancia_ao_longo_da_linha(2 + 1j, 1.0, 0.125)), 0, places=9)
        self.assertAlmostEqual(abs(e.y_d_n * e.z_d_n - 1), 0, places=9)


def _toco_pozar(zl_n, topologia, terminacao):
    """Fórmulas clássicas (Pozar, eqs. 5.4–5.9), independentes do módulo testado.

    Toco paralelo: t em função de ZL. Toco série: o mesmo equacionamento na admitância YL.
    Retorna lista [(d/λ, ℓ/λ), ...] ordenada por d.
    """
    r, x = (zl_n.real, zl_n.imag) if topologia == "paralelo" else ((1 / zl_n).real, (1 / zl_n).imag)
    if abs(r - 1) < 1e-12:
        ts = [-x / 2]
    else:
        raiz = math.sqrt(r * ((1 - r) ** 2 + x * x))
        ts = [(x + raiz) / (r - 1), (x - raiz) / (r - 1)]
    out = []
    for t in ts:
        d = math.atan(t) / (2 * math.pi)
        if t < 0:
            d += 0.5
        # Reatância/susceptância da linha na junção (eq. 5.5 / 5.9): o toco fornece o oposto.
        B = (r * r * t - (1 - x * t) * (x + t)) / (r * r + (x + t) ** 2)
        valor = -B
        tipo_tan = terminacao == "aberto" if topologia == "paralelo" else terminacao == "curto"
        if tipo_tan:      # aberto (paralelo) / curto (série): ℓ = atan(valor)/2π
            l = (math.atan(valor) / (2 * math.pi)) % 0.5
        else:             # curto (paralelo) / aberto (série): ℓ = −atan(1/valor)/2π
            l = (-math.atan(1 / valor) / (2 * math.pi)) % 0.5
        out.append((d, l))
    return sorted(out)


class TestCasamentoTocoSimples(unittest.TestCase):
    CASOS = [(200 + 160j, 100), (15 + 10j, 50), (25 + 90j, 50), (100 - 80j, 50), (35 - 50j, 100),
             (170, 50), (10, 50), (50 + 1e-3j, 50.0001)]

    def _imitancia_toco(self, l, topologia, terminacao):
        """Imitância do toco escrita à parte (tan/cot), sem usar o módulo."""
        bl = 2 * math.pi * l
        tipo_tan = (topologia, terminacao) in (("paralelo", "aberto"), ("serie", "curto"))
        return 1j * math.tan(bl) if tipo_tan else -1j / math.tan(bl)

    def test_duas_solucoes_casam_fisicamente(self):
        """Propaga a carga por d, soma o toco de comprimento ℓ e exige Γ = 0."""
        for zl, z0 in self.CASOS:
            for top in ("paralelo", "serie"):
                for term in ("curto", "aberto"):
                    with self.subTest(zl=zl, z0=z0, top=top, term=term):
                        sols = sc.resolver_toco_simples(zl, z0, top, term)
                        if abs(zl - z0) < 1e-2:
                            continue
                        self.assertEqual(len(sols), 2)
                        self.assertLess(sols[0].d_lambda, sols[1].d_lambda)
                        for s in sols:
                            self.assertTrue(0 <= s.d_lambda < 0.5 and 0 <= s.l_lambda < 0.5)
                            w = u2.impedancia_ao_longo_da_linha(1 / (zl / z0) if top == "paralelo" else zl / z0, 1.0, s.d_lambda)
                            self.assertAlmostEqual(w.real, 1.0, places=8)
                            tot = w + self._imitancia_toco(s.l_lambda, top, term)
                            self.assertAlmostEqual(abs(tot - 1), 0, places=7)
                            self.assertLess(abs(sc.gamma_apos_toco(s)), 1e-8)

    def test_compara_com_formulas_classicas_de_pozar(self):
        for zl, z0 in self.CASOS[:5]:
            for top in ("paralelo", "serie"):
                for term in ("curto", "aberto"):
                    with self.subTest(zl=zl, top=top, term=term):
                        ref = _toco_pozar(zl / z0, top, term)
                        got = [(s.d_lambda, s.l_lambda) for s in sc.resolver_toco_simples(zl, z0, top, term)]
                        for (d1, l1), (d2, l2) in zip(ref, got):
                            self.assertAlmostEqual(d1, d2, places=8)
                            self.assertAlmostEqual(l1, l2, places=8)

    def test_concorda_com_solvers_numericos_existentes(self):
        for zl, z0 in ((200 + 160j, 100), (25 + 90j, 50), (150 + 100j, 50)):
            for term in ("curto", "aberto"):
                novo = sorted((s.d_lambda, s.l_lambda) for s in sc.resolver_toco_simples(zl, z0, "paralelo", term))
                velho = sorted((r["d_lambda"], r["l_lambda"]) for r in u2.casamento_toco_simples(zl, z0, term))
                novo_s = sorted((s.d_lambda, s.l_lambda) for s in sc.resolver_toco_simples(zl, z0, "serie", term))
                velho_s = sorted((r["d_lambda"], r["l_lambda"]) for r in u2.casamento_toco_serie_simples(zl, z0, term))
                for a, b in list(zip(novo, velho)) + list(zip(novo_s, velho_s)):
                    self.assertAlmostEqual(a[0], b[0], places=6)
                    self.assertAlmostEqual(a[1], b[1], places=6)

    def test_exemplo_resistivo_resolucao_analitica(self):
        # zL = 2 (resistiva), toco paralelo: t² = 2 → d = atan(√2)/2π e atan(√2)/2π + 0,5·(…)
        s = sc.resolver_toco_simples(100, 50, "paralelo", "aberto")
        d1 = math.atan(math.sqrt(2)) / (2 * math.pi)
        d2 = (math.atan(-math.sqrt(2)) + math.pi) / (2 * math.pi)
        self.assertAlmostEqual(s[0].d_lambda, d1, places=10)
        self.assertAlmostEqual(s[1].d_lambda, d2, places=10)
        # b do toco = ±(zL−1)/√zL = ±1/√2 (normalizado)
        self.assertAlmostEqual(abs(s[0].valor_toco), 1 / math.sqrt(2), places=10)
        self.assertAlmostEqual(s[0].valor_toco, -s[1].valor_toco, places=10)

    def test_simetria_curto_aberto(self):
        """ℓ_curto = ℓ_aberto ± λ/4 (mesmo valor de susceptância)."""
        a = sc.resolver_toco_simples(200 + 160j, 100, "paralelo", "aberto")
        c = sc.resolver_toco_simples(200 + 160j, 100, "paralelo", "curto")
        for x, y in zip(a, c):
            self.assertAlmostEqual(x.d_lambda, y.d_lambda, places=10)
            self.assertAlmostEqual(abs(x.l_lambda - y.l_lambda), 0.25, places=9)

    def test_carga_casada_e_cargas_invalidas(self):
        s = sc.resolver_toco_simples(50, 50, "paralelo", "curto")
        self.assertEqual(len(s), 1); self.assertEqual((s[0].d_lambda, s[0].l_lambda), (0.0, 0.0))
        for zl in (0, 50j, -20j, 0 + 0j):
            with self.assertRaises(ValueError): sc.resolver_toco_simples(zl, 50, "paralelo", "curto")
        with self.assertRaises(ValueError): sc.resolver_toco_simples(100, 0, "paralelo", "curto")
        with self.assertRaises(ValueError): sc.resolver_toco_simples(100, 50, "estrela", "curto")
        with self.assertRaises(ValueError): sc.resolver_toco_simples(100, 50, "serie", "meio")

    def test_aliases_de_topologia_e_terminacao(self):
        a = sc.resolver_toco_simples(100 + 40j, 50, "Paralelo (shunt)", "Curto-circuito")
        b = sc.resolver_toco_simples(100 + 40j, 50, "paralelo", "curto")
        self.assertEqual([(s.d_lambda, s.l_lambda) for s in a], [(s.d_lambda, s.l_lambda) for s in b])
        self.assertEqual(sc.resolver_toco_simples(100 + 40j, 50, "Série", "Circuito aberto")[0].terminacao, "aberto")

    def test_caso_degenerado_denominador_zero(self):
        # zL = 1 + j√... com u² + v² − u = 0: yL sobre o círculo |w − 1/2| = 1/2 (série: zL = (1+j)/2 normalizado)
        zl = 50 * (0.5 + 0.5j)
        s = sc.resolver_toco_simples(zl, 50, "serie", "curto")
        self.assertEqual(len(s), 2)
        self.assertTrue(any(math.isinf(x.t) and abs(x.d_lambda - 0.25) < 1e-12 for x in s))
        for x in s:
            self.assertLess(abs(sc.gamma_apos_toco(x)), 1e-8)


class TestTrajetoriaToco(unittest.TestCase):
    def test_trajetoria_pontos_chave_e_fechamento(self):
        for top in ("paralelo", "serie"):
            for term in ("curto", "aberto"):
                for s in sc.resolver_toco_simples(200 + 160j, 100, top, term):
                    with self.subTest(top=top, term=term, i=s.indice):
                        tr = sc.trajetoria_toco(s)
                        # início: posição da carga (z_L ou y_L = −Γ_L)
                        g_l = sc.z_para_gamma((200 + 160j) / 100)
                        esperado0 = -g_l if top == "paralelo" else g_l
                        self.assertAlmostEqual(abs(tr.linha[0] - esperado0), 0, places=10)
                        self.assertAlmostEqual(abs(tr.p_carga_z - g_l), 0, places=10)
                        # raio |Γ| constante, giro horário de 4πd
                        self.assertTrue(all(abs(abs(g) - abs(g_l)) < 1e-10 for g in tr.linha))
                        self.assertAlmostEqual(abs(tr.linha[-1] - esperado0 * cmath.exp(-4j * math.pi * s.d_lambda)), 0, places=10)
                        # fim da linha: sobre o círculo g = 1 / r = 1 (Re{w} = 1)
                        self.assertAlmostEqual(sc.gamma_para_z(tr.linha[-1]).real, 1.0, places=8)
                        self.assertAlmostEqual(abs(tr.linha[-1] - tr.p_juncao), 0, places=10)
                        # toco: continua em 1+jv, fica no círculo r=1 e termina no centro
                        self.assertAlmostEqual(abs(tr.toco[0] - tr.p_juncao), 0, places=10)
                        self.assertAlmostEqual(abs(tr.toco[-1]), 0, places=12)
                        c = sc.circulo_resistencia(1.0)
                        for g in tr.toco:
                            self.assertAlmostEqual(abs(g - complex(c.cx, c.cy)), c.raio, places=10)
                        # arco periférico: comprimento do toco termina na imitância de entrada do toco
                        self.assertAlmostEqual(abs(tr.arco_terminacao[-1] - tr.p_toco_in), 0, places=9)
                        self.assertAlmostEqual(abs(tr.p_centro), 0)


class TestTransitoriosExtremos(unittest.TestCase):
    """Regressão para casos extremos do simulador de transitórios (Unidade 2)."""

    def test_zg_zero_curto_circuito_no_gerador(self):
        # Zg = 0 → Γg = -1; em regime permanente V = 0 em toda a linha.
        r = u2.simular_transitorio(50, 0, 100, 1e-6, 1, "degrau", tempo_final_s=40e-6)
        self.assertAlmostEqual(r.gamma_gerador, -1.0)
        self.assertAlmostEqual(r.tensao_entrada[-1], 0.0, places=6)
        self.assertAlmostEqual(r.tensao_carga[-1], 0.0, places=6)

    def test_pulso_curto_menor_que_atraso(self):
        # Pulso com duração menor que o atraso de ida: a carga vê apenas
        # a frente incidente atenuada; após o pulso acabar na entrada da
        # linha (índice ~delay), nada mais chega à carga.
        tau = 1e-6
        dur = 0.3 * tau  # T < τ
        r = u2.simular_transitorio(50, 50, 150, tau, 1, "pulso",
                                   duracao_s=dur, tempo_final_s=6 * tau)
        # Em t = τ (índice 100) a frente do pulso acaba de chegar à carga:
        # V_L = 1 + ΓL = 1.5 × (Z0/(Zg+Z0)) = 1.5 × 0.5 = 0.75
        self.assertAlmostEqual(r.gamma_carga, 0.5)
        self.assertAlmostEqual(r.tensao_carga[100], 0.75, places=6)
        # Muito depois (t > 2τ + dur), todo o pulso já passou: V_L = 0
        self.assertAlmostEqual(r.tensao_carga[-1], 0.0, places=9)
        # A entrada também retorna a zero após o pulso e sua reflexão
        self.assertAlmostEqual(r.tensao_entrada[-1], 0.0, places=9)

    def test_degrau_carga_aberta_reflexao_total(self):
        # ZL → ∞ (aberto): ΓL = +1. Primeiro platô em V_L = 2·V_inc = 1.
        # Com Zg = Z0 (Γg = 0), não há re-reflexão: V_L permanece 1.
        r = u2.simular_transitorio(50, 50, float("inf"), 1e-6, 1, "degrau",
                                   tempo_final_s=8e-6)
        self.assertAlmostEqual(r.gamma_carga, 1.0)
        self.assertAlmostEqual(r.tensao_carga[150], 1.0, places=6)
        self.assertAlmostEqual(r.tensao_carga[-1], 1.0, places=6)
        # Na entrada, antes de 2τ só a onda incidente (0.5); depois chega a
        # reflexão total: V_in = 0.5 + 1.0×0.5 = 1.0
        self.assertAlmostEqual(r.tensao_entrada[150], 0.5, places=6)
        self.assertAlmostEqual(r.tensao_entrada[250], 1.0, places=6)

    def test_rampa_carga_aberta(self):
        # Rampa com ZL aberto: V_L(t) = 2 × V_inc(t - τ), onde
        # V_inc = amplitude·min(t/rise, 1) · Z0/(Zg+Z0).
        tau = 1e-6
        rise = 0.5 * tau
        amp = 2.0
        r = u2.simular_transitorio(50, 50, float("inf"), tau, amp, "rampa",
                                   subida_s=rise, tempo_final_s=5 * tau)
        self.assertAlmostEqual(r.gamma_carga, 1.0)
        # Antes de τ a carga ainda não vê nada
        self.assertAlmostEqual(r.tensao_carga[50], 0.0, places=12)
        # Em t = τ + rise (índice 150), a rampa incidente já saturou:
        # V_L = 2 × (amp/2) = amp = 2.0
        self.assertAlmostEqual(r.tensao_carga[150], amp, places=6)
        self.assertAlmostEqual(r.tensao_carga[-1], amp, places=6)

    def test_zl_zero_curto_na_carga(self):
        # ZL = 0 → ΓL = -1: V_L é sempre nulo.
        r = u2.simular_transitorio(50, 100, 0, 1e-6, 1, "degrau", tempo_final_s=20e-6)
        self.assertAlmostEqual(r.gamma_carga, -1.0)
        self.assertTrue(np.allclose(r.tensao_carga, 0.0))
        # Regime permanente: divisor puro ZL=0 → V_in = 0 também
        self.assertAlmostEqual(r.tensao_entrada[-1], 0.0, places=6)


if __name__=="__main__": unittest.main()
