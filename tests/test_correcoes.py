"""
Testes de regressão das correções da auditoria.

Cada teste reproduz um defeito que a suíte anterior não detectava (a maior parte vivia na
camada de interface ou em casos de borda do núcleo) e falharia no código original.
Os testes de interface são pulados quando não há display (use ``xvfb-run -a`` no Linux).
"""
from __future__ import annotations

import math
import unittest

from core import unidade2_calculos as u2
from core import unidade3_calculos as u3

try:
    import tkinter
    import customtkinter as ctk
    from ui import unidade1 as U1, unidade2 as U2, unidade3_frame as U3
    _TK = True
except ImportError:  # pragma: no cover
    _TK = False


class TestNucleoUnidade2(unittest.TestCase):
    def test_carga_casada_tem_uma_unica_solucao(self):
        # Antes: ~4000 "soluções" (a função r(d) - 1 é identicamente nula).
        self.assertEqual(len(u2.casamento_toco_simples(50, 50)), 1)
        self.assertEqual(len(u2.casamento_elemento_serie(50, 50)), 1)
        self.assertEqual(len(u2.casamento_toco_serie_simples(50, 50)), 1)

    def test_carga_casada_toco_nao_cria_susceptancia(self):
        for tipo in ("curto", "aberto"):
            sol = u2.casamento_toco_simples(75, 75, tipo)[0]
            self.assertEqual(sol["b_stub"], 0.0)
            l = sol["l_lambda"]
            self.assertFalse(math.copysign(1.0, l) < 0)      # sem "-0.0"
            t = math.tan(2 * math.pi * l)
            y = (-1j / t if tipo == "curto" else 1j * t) if abs(t) > 1e-9 else 0j
            self.assertAlmostEqual(abs(y), 0.0, places=6)

    def test_sem_solucao_duplicada_em_d0_e_meio_lambda(self):
        sols = u2.casamento_elemento_serie(50 + 50j, 50)
        ds = [s["d_lambda"] for s in sols]
        self.assertEqual(len(ds), 2)
        self.assertFalse(any(abs(d - 0.5) < 1e-4 for d in ds))

    def test_transitorio_rejeita_janela_gigante(self):
        with self.assertRaises(ValueError):
            u2.simular_transitorio(50, 50, 100, 1e-9, tempo_final_s=1.0)
        with self.assertRaises(ValueError):
            u2.simular_transitorio(50, 50, 100, 1e-6, tempo_final_s=-1.0)

    def test_matriz_y_tolerancia_relativa_com_z0_100(self):
        # βl = π, Z0 = 100: B ≈ 1.2e-14 passava do limite absoluto antigo (1e-14) e gerava Y ~ 1e16.
        A, B, C, D = u2.parametro_abcd_linha(100, 1j * math.pi, 1.0)
        with self.assertRaises(ValueError):
            u2.matriz_y_de_abcd(A, B, C, D)


class TestNucleoUnidade3(unittest.TestCase):
    def test_primeiros_modos_guia_achatado(self):
        # a = 80 mm, b = 5 mm: TE50 (9.37 GHz) vem antes de TE01 (29.98 GHz).
        modos = [n for n, _ in u3.listar_primeiros_modos_retangular(0.08, 0.005, 1.0, 1.0, 8)]
        self.assertEqual(modos[:6], ["TE10", "TE20", "TE30", "TE40", "TE50", "TE60"])

    def test_primeiros_modos_wr90_iguais_a_lista_ampla(self):
        a, b = 22.86e-3, 10.16e-3
        curto = u3.listar_primeiros_modos_retangular(a, b, 1.0, 1.0, 8)
        longo = u3.listar_modos_retangular(a, b, 1.0, 1.0, 40)[:8]
        self.assertEqual([n for n, _ in curto], [n for n, _ in longo])

    def test_modos_propagantes_nao_truncam_em_indice_8(self):
        a, b, f = 22.86e-3, 10.16e-3, 100e9
        esperado = [n for n, fc in u3.listar_modos_retangular(a, b, 1.0, 1.0, 60) if fc < f]
        obtido = u3.modos_propagantes_retangular(f, a, b)
        self.assertEqual(set(obtido), set(esperado))
        self.assertIn("TE150", obtido)           # m = 15 > 8


@unittest.skipUnless(_TK, "tkinter não disponível")
class TestInterfaceCorrecoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.raiz = ctk.CTk()
        except tkinter.TclError as erro:
            raise unittest.SkipTest(f"sem display: {erro}")

    @classmethod
    def tearDownClass(cls):
        cls.raiz.destroy()

    def _executar(self, classe, **alterados):
        w = classe(self.raiz)
        v = dict(w.exemplo)
        v.update(alterados)
        return w, {t: dict(ls) for t, ls in w.executar(v)}

    @staticmethod
    def _achatar(secoes):
        return {rot: val for ls in secoes.values() for rot, val in ls.items()}

    def test_indutor_serie_usa_L_igual_X_sobre_omega(self):
        w = U2.CasamentoSerie(self.raiz)                 # ZL = 35−j50, Z0 = 100, 1 GHz
        secoes = w.executar(dict(w.exemplo))
        comp = [val for _, ls in secoes for rot, val in ls if rot == "Componente ideal"]
        self.assertEqual(len(comp), 2)
        capacitor = next(c for c in comp if c.startswith("capacitor"))
        indutor = next(c for c in comp if c.startswith("indutor"))
        self.assertAlmostEqual(float(capacitor.split()[1]), 1.14817e-12, delta=1e-16)
        self.assertTrue(indutor.endswith("H"))
        self.assertAlmostEqual(float(indutor.split()[1]), 22.0612e-9, delta=1e-12)   # 22,06 nH

    def test_quarto_de_onda_f_e_vp_sao_opcionais(self):
        _, sec = self._executar(U2.QuartoOnda, f="", vp="")
        r = self._achatar(sec)
        self.assertIn("Zm = √(Z0·ZL)", r)
        self.assertNotIn("Comprimento físico", r)

    def test_quarto_de_onda_exige_f_e_vp_juntos(self):
        with self.assertRaises(ValueError):
            self._executar(U2.QuartoOnda, f="1e9", vp="")

    def test_revisao_com_l_zero_nao_perde_o_painel(self):
        _, sec = self._executar(U2.RevisaoUnidade2, l="0")
        self.assertIn("Indefinida", sec["Parâmetros Z"])
        self.assertIn("Indefinida", sec["Parâmetros Y"])
        self.assertIn("S11", sec["Parâmetros S (referência Z0)"])

    def test_terminacao_meia_onda_ignora_l_digitado(self):
        _, sec = self._executar(U1.TerminacoesEspeciais, tipo="Trecho de λ/2", l_lambda="0.125", ZL="100")
        zin = sec["Resultado"]["Z_in = Z_entrada"]
        self.assertTrue(zin.startswith("100"), zin)       # Zin = ZL em λ/2

    def test_nan_e_inf_sao_rejeitados_nos_campos_reais(self):
        w = U2.IntroducaoSmith(self.raiz)
        for ruim in ("nan", "inf", "-inf", "1e999", "1_000"):
            with self.assertRaises(ValueError, msg=ruim):
                w.real({"z0": ruim}, "z0")
        with self.assertRaises(ValueError):
            w.complexo({"zl": "1e999"}, "zl")

    def test_calcular_mostra_erro_inesperado_no_painel(self):
        w = U2.IntroducaoSmith(self.raiz)

        def quebra(_v):
            raise KeyError("x")
        w.executar = quebra                               # type: ignore[assignment]
        w.calcular()
        texto = w.painel.get("1.0", "end")
        self.assertIn("Erro inesperado", texto)

    def test_guia_achatado_nao_pula_modos_te_m0(self):
        _, sec = self._executar(U3.GuiasRetangulares, a="80", b="5", f="10")
        primeiros = sec["4. Modos do guia"]["Primeiros modos (fc em GHz)"]
        self.assertIn("TE50", primeiros)       # antes: lista pulava de TE40 para TE01
        self.assertIn("TE80", primeiros)
        self.assertNotIn("TE01", primeiros)    # TE01 (29,98 GHz) só aparece depois de TE_m0 até m = 15

    def test_fibra_mostra_numero_de_modos_e_potencia_percentual(self):
        _, sec = self._executar(U3.FibrasOpticas, n1="1.62", n2="1.604", n0="1", a="25",
                                lam="1300", alfa="0.4", L="5", pin="0")
        r = self._achatar(sec)
        self.assertEqual(r["Nº aproximado de modos (M ≈ V²/2)"], "377")
        self.assertTrue(r["Potência recebida / Pin"].startswith("63.0957"))

    def test_cavidade_degenerados_inclui_o_proprio_modo_com_indice_alto(self):
        _, sec = self._executar(U3.CavidadesRessonantes, m="5", n="0", p="1")
        deg = self._achatar(sec)["Modos com esta mesma fr"]
        self.assertIn("TE501", deg)
        self.assertIn("TE031", deg)


if __name__ == "__main__":
    unittest.main()
