"""
Testes de fumaça da interface gráfica (Unidade 1 e navegação).

Verificam que, para cada calculadora, o botão "Preencher Exemplo" seguido de
"Calcular" produz resultados (e não mensagens de erro), que entradas inválidas
geram mensagens amigáveis e que a navegação entre telas funciona.

Os testes são pulados automaticamente se não houver display gráfico disponível
(ex.: servidor sem tela). Em Linux sem display use:  xvfb-run -a python -m unittest
"""

from __future__ import annotations

import unittest

try:
    import customtkinter as ctk
    import tkinter
    from ui.app import App
    from ui.componentes import CalculadoraBase
    from ui.unidade1 import Unidade1Frame
    from ui.unidade2 import Unidade2Frame

    _TK_IMPORTADO = True
except ImportError:  # tkinter ausente no Python atual
    _TK_IMPORTADO = False


def _coletar_calculadoras(widget) -> list[CalculadoraBase]:
    """Percorre recursivamente a árvore de widgets e devolve todas as calculadoras."""
    achados: list[CalculadoraBase] = []
    for filho in widget.winfo_children():
        if isinstance(filho, CalculadoraBase):
            achados.append(filho)
        achados.extend(_coletar_calculadoras(filho))
    return achados


def _coletar_widgets(widget, tipo):
    achados = []
    for filho in widget.winfo_children():
        if isinstance(filho, tipo):
            achados.append(filho)
        achados.extend(_coletar_widgets(filho, tipo))
    return achados


def _materializar_topicos(unidade) -> None:
    for rotulo in unidade._classes:
        unidade.selecionar(rotulo)


@unittest.skipUnless(_TK_IMPORTADO, "tkinter não disponível neste Python")
class TestInterface(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        try:
            cls.app = App()
        except tkinter.TclError as erro:
            raise unittest.SkipTest(f"Sem display gráfico: {erro}")
        cls.app.update()

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "app"):
            cls.app.destroy()

    def _texto(self, calc: CalculadoraBase) -> str:
        return calc.painel.get("1.0", "end")

    def test_calculadoras_sob_demanda(self):
        unidade1 = self.app._telas["Unidade 1"]
        unidade2 = self.app._telas["Unidade 2"]
        self.assertEqual(len(unidade1._telas), 1)
        self.assertEqual(len(unidade2._telas), 1)

        novo_topico1 = next(nome for nome in unidade1._classes if nome not in unidade1._telas)
        unidade1.selecionar(novo_topico1)
        tela1 = unidade1._telas[novo_topico1]
        unidade1.selecionar(novo_topico1)
        self.assertIs(unidade1._telas[novo_topico1], tela1)

        novo_topico2 = next(nome for nome in unidade2._classes if nome not in unidade2._telas)
        unidade2.selecionar(novo_topico2)
        tela2 = unidade2._telas[novo_topico2]
        unidade2.selecionar(novo_topico2)
        self.assertIs(unidade2._telas[novo_topico2], tela2)

    def test_home_sem_rotulos_de_unidade_e_subtitulo_reduzido(self):
        home = self.app._telas["Home"]
        textos = [
            str(widget.cget("text"))
            for widget in _coletar_widgets(home, ctk.CTkLabel)
        ]
        botoes = [str(botao.cget("text")) for botao in self.app._botoes.values()]

        self.assertIn("Calculadora & Simulador", textos)
        self.assertNotIn("Linhas de Transmissão e Ondas — Calculadora & Simulador", textos)
        self.assertFalse(any("Disciplina UFRN" in texto for texto in textos))
        self.assertFalse(any("UNIDADE " in texto for texto in textos))
        self.assertFalse(any("Unidade " in texto for texto in botoes))
        self.assertEqual(
            botoes,
            ["🏠 Home", "Linhas de Transmissão", "Carta de Smith", "Guias de Onda"],
        )

        topicos = [texto for texto in textos if texto.startswith("•")]
        self.assertTrue(topicos)
        self.assertFalse(any(texto[1:].lstrip()[0].isdigit() for texto in topicos))

    def test_dez_calculadoras_na_unidade_1(self):
        # 9 tópicos; o tópico 8 contém 4 calculadoras em sub-abas → 12 no total.
        _materializar_topicos(self.app._telas["Unidade 1"])
        calculadoras = _coletar_calculadoras(self.app._telas["Unidade 1"])
        self.assertEqual(len(calculadoras), 12)

    def test_unidade_1_sem_subtitulos(self):
        unidade = self.app._telas["Unidade 1"]
        _materializar_topicos(unidade)
        for calculadora in _coletar_calculadoras(unidade):
            direita = calculadora.winfo_children()[1]
            cabecalho = direita.winfo_children()[0]
            rotulos = [
                filho for filho in cabecalho.winfo_children()
                if isinstance(filho, ctk.CTkLabel)
            ]
            self.assertEqual(len(rotulos), 1, msg=calculadora.winfo_name())

    def test_topico_distorcao_minima_sem_nomes_heaviside_validade_ou_erro(self):
        unidade = self.app._telas["Unidade 1"]
        self.assertTrue(all("heaviside" not in nome.lower() for nome in unidade._classes))
        unidade.selecionar("5 · Sem perdas e distorção mínima")
        calculadora = _coletar_calculadoras(unidade)[0]
        calculadora.preencher_exemplo()
        calculadora.calcular()
        texto = self._texto(calculadora).lower()
        self.assertNotIn("heaviside", texto)
        self.assertNotIn("validade", texto)
        self.assertNotIn("erro relativo", texto)

    def test_topico_potencia_nao_solicita_p_in(self):
        unidade = self.app._telas["Unidade 1"]
        unidade.selecionar("6 · Transmissão de potência")
        calculadora = _coletar_calculadoras(unidade)[0]
        self.assertNotIn("Pin", calculadora._campos)
        calculadora.preencher_exemplo()
        calculadora.calcular()
        self.assertNotIn("3. Eficiência", self._texto(calculadora))

    def test_exemplos_produzem_resultados_sem_erro(self):
        _materializar_topicos(self.app._telas["Unidade 1"])
        for calc in _coletar_calculadoras(self.app._telas["Unidade 1"]):
            with self.subTest(calculadora=calc.winfo_name()):
                calc.preencher_exemplo()
                calc.calcular()
                texto = self._texto(calc)
                self.assertNotIn("Não foi possível calcular", texto, msg=texto)
                self.assertNotIn("Operação numérica inválida", texto, msg=texto)

    def test_entrada_invalida_mostra_mensagem_amigavel(self):
        self.app._telas["Unidade 1"].selecionar("1 · Propagação em meios")
        propagacao = next(c for c in _coletar_calculadoras(self.app._telas["Unidade 1"])
                          if c._rotulos.get("eps_r") == "Permissividade relativa εr")
        propagacao.preencher_exemplo()
        propagacao._campos["eps_r"].definir("abc")
        propagacao.calcular()
        self.assertIn("Não foi possível calcular", self._texto(propagacao))
        self.assertIn("Permissividade relativa", self._texto(propagacao))

    def test_coaxial_com_geometria_invalida(self):
        self.app._telas["Unidade 1"].selecionar("3 · Coaxial e bifilar")
        coaxial = next(c for c in _coletar_calculadoras(self.app._telas["Unidade 1"])
                       if "b" in c._campos and c._rotulos.get("b", "").startswith("Raio b"))
        coaxial.preencher_exemplo()
        coaxial._campos["b"].definir("0.0001")  # b < a → inválido
        coaxial.calcular()
        self.assertIn("raio b", self._texto(coaxial).lower())

    def test_navegacao_entre_telas(self):
        for chave in ("Home", "Unidade 1", "Unidade 2", "Unidade 3", "Home"):
            self.app.abrir(chave)
            self.app.update()
        self.assertEqual(set(self.app._telas), {"Home", "Unidade 1", "Unidade 2", "Unidade 3"})

    def test_unidade_2_tem_dez_topicos(self):
        unidade = self.app._telas["Unidade 2"]
        self.assertIsInstance(unidade, Unidade2Frame)
        self.assertEqual(len(unidade._classes), 10)
        _materializar_topicos(unidade)
        self.assertEqual(len(unidade._telas), 10)
        for calc in _coletar_calculadoras(unidade):
            with self.subTest(calculadora=calc.winfo_name()):
                calc.preencher_exemplo()
                calc.calcular()
                texto = self._texto(calc)
                self.assertNotIn("Não foi possível calcular", texto, msg=texto)

    def test_unidade_2_sem_subtitulos(self):
        unidade = self.app._telas["Unidade 2"]
        _materializar_topicos(unidade)
        for calculadora in _coletar_calculadoras(unidade):
            direita = calculadora.winfo_children()[1]
            cabecalho = direita.winfo_children()[0]
            rotulos = [
                filho for filho in cabecalho.winfo_children()
                if isinstance(filho, ctk.CTkLabel)
            ]
            self.assertEqual(len(rotulos), 1, msg=calculadora.winfo_name())

    def test_introducao_smith_nao_exibe_carta(self):
        unidade = self.app._telas["Unidade 2"]
        unidade.selecionar("1 · Introdução à Carta de Smith")
        calculadora = unidade._telas["1 · Introdução à Carta de Smith"]
        self.assertIsNone(calculadora.figura)
        self.assertIsNone(calculadora._area_grafico)
        calculadora.preencher_exemplo()
        calculadora.calcular()
        self.assertIsNone(calculadora.figura)
        self.assertIn("ΓL", self._texto(calculadora))

    def test_revisao_unidade2_omite_resolucao_do_exercicio(self):
        unidade = self.app._telas["Unidade 2"]
        unidade.selecionar("9 · Implementação e revisão geral")
        calculadora = unidade._telas["9 · Implementação e revisão geral"]
        self.assertNotIn("rs", calculadora._campos)
        self.assertNotIn("rp", calculadora._campos)
        calculadora.preencher_exemplo()
        calculadora.calcular()
        texto = self._texto(calculadora)
        self.assertNotIn("Exercícios 11–13", texto)
        self.assertNotIn("ABCD da rede", texto)
        self.assertIn("Linha sem perdas", texto)
        self.assertIn("Parâmetros S", texto)

    def test_menu_da_unidade_1_troca_topico(self):
        unidade = self.app._telas["Unidade 1"]
        self.assertIsInstance(unidade, Unidade1Frame)
        unidade.selecionar("7 · Circuito completo")
        self.app.update()

    def _carta(self):
        from ui.unidade2_frame import CartaSmithInterativa
        unidade = self.app._telas["Unidade 2"]
        unidade.selecionar("10 · Carta de Smith interativa")
        self.app.update()
        carta = unidade._telas["10 · Carta de Smith interativa"]
        self.assertIsInstance(carta, CartaSmithInterativa)
        return carta

    def test_carta_smith_solucao_e_tooltip(self):
        carta = self._carta()
        self.assertFalse(carta._var_adm.get())
        self.assertFalse(carta._var_escala.get())
        self.assertFalse(carta._var_yd.get())
        self.assertEqual(carta._p_rl._rotulo, "RL")
        self.assertEqual(carta._p_xl._rotulo, "XL")
        self.assertEqual(carta.winfo_children()[0].cget("width"), 480)
        caixas = [
            filho for filho in carta._aba_carga.winfo_children()
            if isinstance(filho, ctk.CTkCheckBox)
        ]
        self.assertEqual(len(caixas), 3)
        textos = [caixa.cget("text") for caixa in caixas]
        self.assertEqual(textos[0], "Grade de admitância")
        self.assertNotIn("tracejada", textos[0].lower())
        self.assertEqual(textos[1], "Escalas de λ\nWTG interna\nWTL externa")
        self.assertEqual(textos[2], "Mostrar y(d)\nno ponto da linha")
        self.assertEqual(carta._lbl_d.cget("wraplength"), 240)
        self.assertEqual(carta._p_v._rotulo_widget.cget("text"), "Velocidade de propagação v")
        self.assertEqual(carta._p_v._rotulo_widget.cget("wraplength"), 240)
        linha_valor = carta._p_v.winfo_children()[1]
        unidades = [
            filho.cget("text") for filho in linha_valor.winfo_children()
            if isinstance(filho, ctk.CTkLabel)
        ]
        self.assertEqual(unidades, ["m/s"])
        botoes = [
            filho for filho in carta._aba_carga.winfo_children()
            if isinstance(filho, ctk.CTkButton)
        ]
        self.assertEqual(
            [botao.cget("text") for botao in botoes],
            ["Preencher exemplo", "▶ Varrer d"],
        )
        carta.preencher_exemplo()
        carta.solucionar()
        self.app.update()
        self.assertEqual(len(carta._solucoes), 2)
        for s in carta._solucoes:
            from core import smith_chart as sc
            self.assertLess(abs(sc.gamma_apos_toco(s)), 1e-8)
        self.assertIn("Solução 2", carta.painel.get("1.0", "end"))
        # hover com evento simulado sobre a carta
        class Ev:  # evento mínimo do Matplotlib
            inaxes = carta.ax; xdata = 0.3; ydata = 0.2; button = 1
        carta._t_hover = 0.0
        carta._ao_mover(Ev())
        self.assertTrue(carta._tooltip.get_visible())
        self.assertIn("ROE", carta._tooltip.get_text())
        carta._ao_clicar(Ev())
        self.assertTrue(carta._tooltip_fixo.get_visible())
        carta.canvas.draw()                     # renderização completa sem exceções
        for i in (1, 2):
            carta._animar(i)
            self.assertFalse(carta._tx_zd.get_visible())
            carta._parar_animacao()
            self.assertTrue(carta._tx_zd.get_visible())
        # todas as combinações toco paralelo/série × curto/aberto
        for topo in ("Paralelo (shunt)", "Série"):
            for term in ("Curto-circuito", "Circuito aberto"):
                carta._om_topo.set(topo); carta._om_term.set(term)
                carta.solucionar()
                self.assertEqual(len(carta._solucoes), 2, msg=(topo, term))

    def test_carta_smith_atualiza_sem_redesenho_completo(self):
        carta = self._carta()
        self.app.update_idletasks()
        self.assertTrue(carta.canvas.supports_blit)
        self.assertIsNotNone(carta._background)
        chamadas = 0
        desenhar_original = carta.canvas.draw

        def contar_desenhos(*args, **kwargs):
            nonlocal chamadas
            chamadas += 1
            return desenhar_original(*args, **kwargs)

        carta.canvas.draw = contar_desenhos
        try:
            for d in (0.05, 0.1, 0.2, 0.35):
                carta._p_d.definir(d, notificar=False)
                carta._atualizar_agora()
                self.app.update_idletasks()
            self.assertEqual(chamadas, 0)
        finally:
            carta.canvas.draw = desenhar_original

    def test_carta_smith_entrada_invalida_e_carga_reativa(self):
        carta = self._carta()
        carta.preencher_exemplo()
        carta._p_z0._var.set("abc")
        carta._atualizar_agora()
        self.assertIn("Z0", carta._lbl_status.cget("text"))
        carta._p_z0.definir(50, notificar=False)
        carta._p_rl.definir(0, notificar=False); carta._p_xl.definir(50, notificar=False)
        carta.solucionar()
        self.assertIn("Não foi possível calcular", carta.painel.get("1.0", "end"))
        carta.preencher_exemplo()
        carta._limpar_casamento()


if __name__ == "__main__":
    unittest.main(verbosity=2)
