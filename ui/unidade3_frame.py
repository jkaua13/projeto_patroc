"""
Interface da Unidade 3 — Guias de Onda, Cavidades Ressonantes e Fibras Ópticas.

``Unidade3Frame`` organiza três calculadoras em sub-abas (``CTkTabview``):

    * Guias Retangulares  — corte, propagação e perdas do modo TE/TM selecionado;
    * Cavidades Ressonantes — frequências e λ de ressonância e lista de modos;
    * Fibras Ópticas — NA, θc, θa, V, monomodo/multimodo e orçamento de enlace.

Somente apresentação: toda a matemática está em ``core/unidade3_calculos.py``.
As telas e figuras são criadas sob demanda para reduzir o custo da navegação.
"""

from __future__ import annotations

import math

import customtkinter as ctk

from core import unidade3_calculos as u3
from core.unidade1_calculos import resistencia_superficial
from ui.componentes import (
    BORDA, CARD, CARD_CLARO, DESTAQUE, DESTAQUE_HOVER, FUNDO, TEXTO,
    Campo, CalculadoraBase, Secao, fmt, fmt_u,
)

TOPICOS_UNIDADE_3: tuple[str, ...] = (
    "Guias Retangulares",
    "Cavidades Ressonantes",
    "Fibras Ópticas",
)

_PERSONALIZADO = "Personalizado"
def _rotulo_guia(g: u3.GuiaPadrao) -> str:
    """Texto do menu de guias padrão, ex.: 'WR-90 (22.86 × 10.16 mm)'."""
    return f"{g.nome} ({g.a_mm:.2f} × {g.b_mm:.2f} mm)"


class _CalcU3(CalculadoraBase):
    """Base das calculadoras da Unidade 3: acrescenta a leitura de índices inteiros."""

    def inteiro(self, valores: dict[str, str], chave: str) -> int:
        """Lê um campo inteiro não negativo (índices de modo, contagens)."""
        x = self.real(valores, chave)
        if x != int(x) or x < 0:
            raise ValueError(f"'{self._rotulos[chave]}' deve ser um inteiro não negativo.")
        return int(x)


# ---------------------------------------------------------------------------
# 1 · Guias retangulares
# ---------------------------------------------------------------------------

class GuiasRetangulares(_CalcU3):
    """Propagação e perdas dos modos TE/TM em guias retangulares."""

    def __init__(self, master):
        opcoes_guia = (_PERSONALIZADO,) + tuple(_rotulo_guia(g) for g in u3.GUIAS_PADRAO.values())
        wr90 = _rotulo_guia(u3.GUIAS_PADRAO["WR-90"])
        super().__init__(
            master,
            "Guias de Onda Retangulares (TE / TM)",
            "",
            [
                Campo("guia", "Guia padrão (preenche a e b)", "", "opcoes", "", opcoes_guia),
                Campo("a", "Dimensão maior a", "mm", "real", "22.86"),
                Campo("b", "Dimensão menor b", "mm", "real", "10.16"),
                Campo("tipo", "Família do modo", "", "opcoes", "", ("TE", "TM")),
                Campo("m", "Índice m", "", "real", "1"),
                Campo("n", "Índice n", "", "real", "0"),
                Campo("f", "Frequência de operação f", "GHz", "real", "10"),
                Campo("eps_r", "Permissividade relativa do preenchimento εr", "", "real", "1"),
                Campo("tan_delta", "Tangente de perdas do dielétrico tan δ", "", "real", "0"),
                Campo("sigma", "Condutividade das paredes σc", "S/m", "real", "5.8e7"),
                Campo("L", "Comprimento do guia L", "m", "real", "1"),
            ],
            {"guia": wr90, "a": "22.86", "b": "10.16", "tipo": "TE", "m": "1", "n": "0",
             "f": "10", "eps_r": "1", "tan_delta": "0", "sigma": "5.8e7", "L": "1"},
        )
        self._campos["guia"].widget.configure(command=self._ao_escolher_guia)

    def _ao_escolher_guia(self, escolha: str) -> None:
        """Preenche a, b (e f, se vazio) a partir do guia comercial escolhido."""
        if escolha == _PERSONALIZADO:
            return
        g = u3.obter_guia_padrao(escolha.split(" ")[0])
        self._campos["a"].definir(f"{g.a_mm:.3f}")
        self._campos["b"].definir(f"{g.b_mm:.3f}")
        if not self._campos["f"].obter():
            self._campos["f"].definir(f"{(g.f_min_ghz + g.f_max_ghz) / 2:.4g}")

    # ----- cálculo ----------------------------------------------------------

    def executar(self, v: dict[str, str]) -> list[Secao]:
        a = self.real(v, "a") * 1e-3
        b = self.real(v, "b") * 1e-3
        f = self.real(v, "f") * 1e9
        eps_r = self.real(v, "eps_r")
        tan_d = self.real(v, "tan_delta")
        sigma = self.real(v, "sigma")
        comp = self.real(v, "L")
        tipo = self.opcao(v, "tipo")
        m, n = self.inteiro(v, "m"), self.inteiro(v, "n")
        if a < b:
            raise ValueError("Use a ≥ b: 'a' é a dimensão maior da seção transversal.")
        if comp < 0:
            raise ValueError("L não pode ser negativo.")
        u3.validar_modo_retangular(tipo, m, n)

        modo = f"{tipo}{m}{n}"
        vmeio = u3.velocidade_no_meio(eps_r)
        eta = u3.impedancia_intrinseca(eps_r)
        fc = u3.frequencia_corte_retangular(tipo, m, n, a, b, eps_r)
        r = u3.analisar_modo(tipo, f, fc, eps_r)

        secoes: list[Secao] = [
            ("1. Meio e geometria", [
                ("Seção a × b", f"{fmt(a * 1e3)} mm × {fmt(b * 1e3)} mm"),
                ("v = c/√εr", fmt_u(vmeio, "m/s")),
                ("η = η0/√εr", fmt_u(eta, "Ω")),
            ]),
            (f"2. Frequência de corte do {modo}", [
                ("fc = (v/2)√((m/a)²+(n/b)²)", fmt_u(fc / 1e9, "GHz")),
                ("f de operação", fmt_u(f / 1e9, "GHz")),
                ("Regime", f"{r.estado}  (f/fc = {fmt(f / fc)})"),
            ]),
        ]

        linhas = [("λ no meio = v/f", fmt_u(r.lambda_0 * 1e3, "mm"))]
        if r.estado == "Propagante":
            linhas += [
                ("β = k·√(1−(fc/f)²)", fmt_u(r.beta, "rad/m")),
                ("λg = λ/√(1−(fc/f)²)", fmt_u(r.lambda_g * 1e3, "mm")),
                ("vf = v/√(1−(fc/f)²)", fmt_u(r.v_fase, "m/s")),
                ("vg = v·√(1−(fc/f)²)", fmt_u(r.v_grupo, "m/s")),
            ]
        elif r.estado == "Corte":
            linhas += [("β", "0 rad/m"), ("λg", "∞"), ("vf / vg", "∞ / 0")]
        else:
            alfa_db = u3.atenuacao_np_para_db(r.alpha)
            linhas += [
                ("α = k·√((fc/f)²−1)", f"{fmt(r.alpha)} Np/m  =  {fmt(alfa_db)} dB/m"),
                (f"Atenuação em L = {fmt(comp)} m", fmt_u(alfa_db * comp, "dB")),
                ("Observação", "Onda evanescente: não há potência média propagada."),
            ]
        secoes.append(("3. Parâmetros de propagação", linhas))

        # Lista de modos
        modos = u3.listar_primeiros_modos_retangular(a, b, eps_r, 1.0, 8)
        propag = u3.modos_propagantes_retangular(f, a, b, eps_r, 1.0, 8)
        limite = 40   # evita um parágrafo gigante em guias muito acima do corte
        txt_propag = ", ".join(propag[:limite]) if propag else "nenhum"
        if len(propag) > limite:
            txt_propag += f", … (+{len(propag) - limite})"
        secoes.append(("4. Modos do guia", [
            ("Primeiros modos (fc em GHz)", ",  ".join(f"{nm}: {fmt(fc_ / 1e9, 4)}" for nm, fc_ in modos)),
            (f"Modos propagantes em f ({len(propag)})", txt_propag),
        ]))

        # Modo dominante TE10
        fc10, fc_seg = u3.faixa_monomodo_retangular(a, b, eps_r)
        r10 = u3.analisar_modo("TE", f, fc10, eps_r)
        linhas10 = [
            ("fc(TE10)", fmt_u(fc10 / 1e9, "GHz")),
            ("Faixa monomodo (TE10 apenas)", f"{fmt(fc10 / 1e9)} GHz < f < {fmt(fc_seg / 1e9)} GHz"),
            ("Regime do TE10 em f", r10.estado),
        ]
        if r10.estado == "Propagante":
            # Perdas
            secoes.append(("5. Modo dominante TE10", linhas10))
            if r.estado == "Propagante":
                a_c = u3.atenuacao_condutor_retangular(tipo, m, n, f, a, b, sigma, eps_r)
                a_d = u3.atenuacao_dieletrico(f, fc, tan_d, eps_r)
                a_t = u3.atenuacao_total_np(a_c, a_d)
                rs = resistencia_superficial(f, sigma)
                perdas = [
                    ("Rs = √(π f μ0 / σc)", fmt_u(rs, "Ω")),
                    (f"αc ({modo}, condutor)", f"{fmt(a_c)} Np/m  =  {fmt(u3.atenuacao_np_para_db(a_c))} dB/m"),
                    (f"αd ({modo}, dielétrico)", f"{fmt(a_d)} Np/m  =  {fmt(u3.atenuacao_np_para_db(a_d))} dB/m"),
                    ("α total", f"{fmt(a_t)} Np/m  =  {fmt(u3.atenuacao_np_para_db(a_t))} dB/m"),
                ]
            else:
                perdas = [
                    ("Regime", f"{modo}: {r.estado} (fc = {fmt_u(fc / 1e9, 'GHz')})"),
                    ("Perdas", "Indisponíveis: o modo selecionado não propaga."),
                ]
            secoes.append((f"6. Perdas ({modo})", perdas))
        else:
            secoes.append(("5. Modo dominante TE10", linhas10))
            secoes.append((f"6. Perdas ({modo})", [
                ("Regime", f"{modo}: {r.estado} (fc = {fmt_u(fc / 1e9, 'GHz')})"),
                ("Perdas", "Indisponíveis: o modo selecionado não propaga."),
            ]))

        return secoes

# ---------------------------------------------------------------------------
# 2 · Cavidades ressonantes
# ---------------------------------------------------------------------------

class CavidadesRessonantes(_CalcU3):
    """Frequência e comprimento de onda de ressonância de cavidades retangulares."""

    def __init__(self, master):
        super().__init__(
            master,
            "Cavidades Ressonantes Retangulares",
            "",
            [
                Campo("tipo", "Família do modo (em relação a z)", "", "opcoes", "", ("TE", "TM")),
                Campo("a", "Dimensão a", "mm", "real", "50"),
                Campo("b", "Dimensão b", "mm", "real", "30"),
                Campo("c", "Dimensão c", "mm", "real", "40"),
                Campo("m", "Índice m", "", "real", "1"),
                Campo("n", "Índice n", "", "real", "0"),
                Campo("p", "Índice p", "", "real", "1"),
                Campo("eps_r", "Permissividade relativa do preenchimento εr", "", "real", "1"),
                Campo("qtd", "Quantidade de modos a listar", "", "real", "8"),
            ],
            {"tipo": "TE", "a": "50", "b": "30", "c": "40", "m": "1", "n": "0", "p": "1",
             "eps_r": "1", "qtd": "8"},
        )

    def executar(self, v: dict[str, str]) -> list[Secao]:
        a, b, c = (self.real(v, k) * 1e-3 for k in ("a", "b", "c"))
        eps_r = self.real(v, "eps_r")
        tipo = self.opcao(v, "tipo")
        m, n, p = self.inteiro(v, "m"), self.inteiro(v, "n"), self.inteiro(v, "p")
        qtd = self.inteiro(v, "qtd")
        if qtd < 1:
            raise ValueError("A quantidade de modos a listar deve ser pelo menos 1.")
        u3.validar_modo_cavidade(tipo, m, n, p)

        fr = u3.frequencia_ressonancia(m, n, p, a, b, c, eps_r)
        lam_r = u3.comprimento_onda_ressonante(fr, eps_r)
        lam_0 = u3.comprimento_onda_ressonante(fr, 1.0)
        v_meio = u3.velocidade_no_meio(eps_r)
        # O índice pesquisado acompanha o modo escolhido e a razão de aspecto da cavidade;
        # com índice fixo 3, modos como TE501 nunca apareciam na lista de degenerados.
        dim = (a, b, c)
        idx = min(max(3, m, n, p, int(math.ceil(max(dim) / min(dim))) + 1), 12)
        todos = u3.listar_modos_cavidade(a, b, c, eps_r, 1.0, idx)
        modos = todos[:qtd]
        f_dom = todos[0][1]
        dominantes = [nm for nm, fq in todos if math.isclose(fq, f_dom, rel_tol=1e-9)]
        degenerados = [nm for nm, fq in todos if math.isclose(fq, fr, rel_tol=1e-9)]
        return [
            ("1. Geometria e meio", [
                ("Cavidade a × b × c", f"{fmt(a * 1e3)} × {fmt(b * 1e3)} × {fmt(c * 1e3)} mm"),
                ("v = c/√εr", fmt_u(v_meio, "m/s")),
            ]),
            (f"2. Modo {tipo}{m}{n}{p}", [
                ("(m/a)² + (n/b)² + (p/c)²", fmt_u((m / a) ** 2 + (n / b) ** 2 + (p / c) ** 2, "m⁻²")),
                ("fr = (v/2)·√(…)", fmt_u(fr / 1e9, "GHz")),
                ("λr = v/fr (no meio)", fmt_u(lam_r * 1e3, "mm")),
                ("λ0 em espaço livre na mesma f", fmt_u(lam_0 * 1e3, "mm")),
                ("Modos com esta mesma fr", ", ".join(degenerados) if degenerados else "nenhum"),
            ]),
            ("3. Modo dominante e espectro", [
                ("Modo(s) de menor fr", f"{', '.join(dominantes)}  @ {fmt(f_dom / 1e9)} GHz"),
                *[(f"{i}º  {nm}", fmt_u(fq / 1e9, "GHz")) for i, (nm, fq) in enumerate(modos, 1)],
            ]),
        ]


# ---------------------------------------------------------------------------
# 3 · Fibras ópticas
# ---------------------------------------------------------------------------

class FibrasOpticas(_CalcU3):
    """Óptica geométrica, parâmetro V, monomodo/multimodo e orçamento de enlace."""

    def __init__(self, master):
        super().__init__(
            master,
            "Fibras Ópticas e Orçamento de Enlace",
            "",
            [
                Campo("n1", "Índice do núcleo n1", "", "real", "1.4500"),
                Campo("n2", "Índice da casca n2", "", "real", "1.4444"),
                Campo("n0", "Índice do meio externo n0", "", "real", "1"),
                Campo("na_calc", "Calcular n2 a partir de NA (opcional)", "", "real", ""),
                Campo("a", "Raio do núcleo a", "µm", "real", "4.1"),
                Campo("lam", "Comprimento de onda λ0", "nm", "real", "1550"),
                Campo("pin", "Potência de entrada Pin", "dBm", "real", "0"),
                Campo("alfa", "Atenuação da fibra α", "dB/km", "real", "0.2"),
                Campo("L", "Comprimento do enlace L", "km", "real", "50"),
            ],
            {"n1": "1.4500", "n2": "1.4444", "n0": "1", "na_calc": "", "a": "4.1",
             "lam": "1550", "pin": "0", "alfa": "0.2", "L": "50"},
        )

    def executar(self, v: dict[str, str]) -> list[Secao]:
        n1, n0 = self.real(v, "n1"), self.real(v, "n0")
        # Se o usuário preencher "Calcular n2 a partir de NA", inverte a NA
        # para obter n2; caso contrário usa o n2 digitado diretamente.
        na_informada = v.get("na_calc", "").strip()
        if na_informada:
            na_alvo = self.real(v, "na_calc")
            n2 = u3.na_para_n2(n1, na_alvo)
            origem_n2 = f"calculado a partir de NA = {fmt(na_alvo)}"
        else:
            n2 = self.real(v, "n2")
            origem_n2 = "informado diretamente"
        a_um, lam_nm = self.real(v, "a"), self.real(v, "lam")
        pin, alfa, comp = self.real(v, "pin"), self.real(v, "alfa"), self.real(v, "L")

        theta_c = u3.angulo_critico_graus(n1, n2)
        na = u3.abertura_numerica(n1, n2)
        theta_a = u3.angulo_aceitacao_graus(n1, n2, n0)
        delta = u3.diferenca_relativa_indices(n1, n2)
        vn = u3.frequencia_normalizada(a_um * 1e-6, lam_nm * 1e-9, na)
        mono = u3.e_monomodo(vn)
        a_max = u3.raio_maximo_monomodo(lam_nm * 1e-9, na)
        lam_c = u3.lambda_corte_monomodo(a_um * 1e-6, na)
        enlace = u3.orcamento_enlace(pin, alfa, comp)

        if mono:
            regime = "MONOMODO (V < 2.4048): só o modo HE11 propaga"
        else:
            regime = "MULTIMODO (V ≥ 2.4048)"

        ac = fmt_u(theta_a, "°") + ("  (NA ≥ n0: aceita todo o semiespaço)" if na / n0 >= 1 else "")
        return [
            ("1. Óptica geométrica", [
                ("n2 (casca)", f"{fmt(n2)}  ({origem_n2})"),
                ("θc = arcsen(n2/n1)", fmt_u(theta_c, "°") + "  (da normal; " + fmt_u(90 - theta_c, "°") + " do eixo)"),
                ("NA = √(n1² − n2²)", fmt(na)),
                ("θa = arcsen(NA/n0)", ac),
                ("Δ = (n1² − n2²)/(2n1²)", fmt(delta)),
            ]),
            ("2. Frequência normalizada", [
                ("V = (2πa/λ0)·NA", fmt(vn)),
                ("Regime", regime),
                ("Raio máximo monomodo", fmt_u(a_max * 1e6, "µm") + f"  (V = 2.4048 em λ0 = {fmt(lam_nm)} nm)"),
                ("λ de corte monomodo λc", fmt_u(lam_c * 1e9, "nm") + "  (monomodo para λ0 > λc)"),
                ("Nº aproximado de modos (M ≈ V²/2)",
                 "1 (monomodo)" if mono else str(u3.numero_modos_degrau(vn))),
            ]),
            ("3. Orçamento de enlace", [
                ("Perda na fibra α·L", fmt_u(enlace.perda_fibra, "dB")),
                ("Perda total", fmt_u(enlace.perda_total, "dB")),
                ("Pin", f"{fmt(enlace.p_entrada_dbm)} dBm  =  {fmt(enlace.p_entrada_mw)} mW"),
                ("Pout entregue", f"{fmt(enlace.p_saida_dbm)} dBm  =  {fmt(enlace.p_saida_mw)} mW"),
                ("Potência recebida / Pin", fmt_u(100.0 * enlace.p_saida_mw / enlace.p_entrada_mw, "%")),
            ]),
        ]


# ---------------------------------------------------------------------------
# Quadro da Unidade 3
# ---------------------------------------------------------------------------

_CALCULADORAS: tuple[tuple[str, type], ...] = (
    ("Guias Retangulares", GuiasRetangulares),
    ("Cavidades Ressonantes", CavidadesRessonantes),
    ("Fibras Ópticas", FibrasOpticas),
)


class Unidade3Frame(ctk.CTkFrame):
    """Unidade 3 com sub-abas (``CTkTabview``) para as três calculadoras."""

    def __init__(self, master):
        super().__init__(master, fg_color=FUNDO)
        self.abas = ctk.CTkTabview(
            self, fg_color=FUNDO, corner_radius=14,
            segmented_button_fg_color=CARD,
            segmented_button_selected_color=DESTAQUE_HOVER,
            segmented_button_selected_hover_color=DESTAQUE,
            segmented_button_unselected_color=CARD_CLARO,
            segmented_button_unselected_hover_color=BORDA,
            text_color=TEXTO,
            command=self._aba_selecionada,
        )
        self.abas.pack(fill="both", expand=True, padx=12, pady=(8, 12))
        self._classes = dict(_CALCULADORAS)
        self._telas: dict[str, CalculadoraBase | None] = {}
        for rotulo, _classe in _CALCULADORAS:
            self.abas.add(rotulo)
            self._telas[rotulo] = None
        self.selecionar(_CALCULADORAS[0][0])

    def _aba_selecionada(self) -> None:
        self.selecionar(self.abas.get())

    def selecionar(self, rotulo: str) -> None:
        """Mostra e, se necessário, cria a sub-aba ``rotulo``."""
        if rotulo not in self._classes:
            raise KeyError(f"Sub-aba desconhecida: {rotulo}")
        self.abas.set(rotulo)
        if self._telas[rotulo] is None:
            tela = self._classes[rotulo](self.abas.tab(rotulo))
            tela.pack(fill="both", expand=True)
            self._telas[rotulo] = tela
