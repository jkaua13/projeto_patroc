"""
Carta de Smith interativa da Unidade 2 (CustomTkinter + Matplotlib).

Apenas apresentação: toda a matemática vem de ``core/smith_chart.py``.

Recursos:
    * Grade vetorial (r = 0,2…5 e x = ±0,2…±5), grade de admitância opcional e
      escalas WTG/WTL de comprimento de onda.
    * Controles de Z0, RL, XL, f, v (λ = v/f) e d/λ (campos numéricos + sliders).
    * Hover: tooltip com (r+jx), (g+jb), |Γ|∠θ, ROE e λ. Clique fixa o ponto;
      botão direito remove.
    * Trajetória carga → d (arco de ROE constante) e círculo de ROE.
    * Casamento por toco simples (paralelo/série, curto/aberto): duas soluções
      numéricas e arcos sobre a carta, com animação.
"""

from __future__ import annotations

import math
import time
from typing import Optional

import customtkinter as ctk
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Circle

from core import smith_chart as sc
from core.utils_complexos import formatar_polar, formatar_retangular
from ui.componentes import (
    BORDA, CARD, CARD_CLARO, DESTAQUE, DESTAQUE_HOVER, ERRO, FUNDO,
    TEXTO, TEXTO_SUAVE, PainelSaida, fmt, fmt_u,
)

# Cores da carta (alto contraste sobre o fundo escuro)
COR_R = "#4C9AFF"        # círculos de resistência
COR_X = "#FFB454"        # arcos de reatância
COR_G = "#2F6DB5"        # grade de admitância (condutância)
COR_B = "#B97A2F"        # grade de admitância (susceptância)
COR_BORDA = "#E6EDF7"
COR_SOL = ("#4ADE80", "#F472B6")     # solução 1 / solução 2
COR_TABULAR = "#0B6E8A"              # aba selecionada (contraste com texto claro)

LIMITE_COM_ESCALA = 1.31
LIMITE_SEM_ESCALA = 1.10


def _c(z: complex, casas: int = 3) -> str:
    """Complexo retangular compacto; ∞ para valores não finitos."""
    if not (math.isfinite(z.real) and math.isfinite(z.imag)):
        return "∞"
    return formatar_retangular(z, casas)


def _fmt_entrada(v: float) -> str:
    return f"{v:.4g}"


# ---------------------------------------------------------------------------
# Campo numérico com slider opcional
# ---------------------------------------------------------------------------

class ParametroNumerico(ctk.CTkFrame):
    """Rótulo + caixa numérica (+ slider se ``faixa`` for dada), com callback ao mudar."""

    def __init__(self, master, rotulo: str, unidade: str, inicial: float, ao_mudar,
                 faixa: Optional[tuple[float, float]] = None, passos: int = 1000):
        super().__init__(master, fg_color="transparent")
        self._rotulo = rotulo
        self._ao_mudar = ao_mudar
        self._faixa = faixa
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x")
        self._rotulo_widget = ctk.CTkLabel(
            topo, text=rotulo, text_color=TEXTO, anchor="w", justify="left",
            font=("Segoe UI", 12), wraplength=240,
        )
        self._rotulo_widget.pack(fill="x")
        linha_valor = ctk.CTkFrame(self, fg_color="transparent")
        linha_valor.pack(fill="x")
        self._var = ctk.StringVar(value=_fmt_entrada(inicial))
        self._entrada = ctk.CTkEntry(linha_valor, textvariable=self._var, width=96, justify="right",
                                     fg_color=CARD_CLARO, border_color=BORDA, text_color=TEXTO)
        self._entrada.pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkLabel(linha_valor, text=unidade, text_color=TEXTO_SUAVE, width=34,
                     anchor="w").pack(side="right")
        self._erro = False
        self._entrada.bind("<Return>", self._confirmar)
        self._entrada.bind("<FocusOut>", self._confirmar)
        self._slider = None
        if faixa is not None:
            self._slider = ctk.CTkSlider(self, from_=faixa[0], to=faixa[1], number_of_steps=passos,
                                         command=self._ao_deslizar, progress_color=DESTAQUE,
                                         button_color=DESTAQUE, button_hover_color=DESTAQUE_HOVER,
                                         fg_color=CARD_CLARO, height=14)
            self._slider.set(min(max(inicial, faixa[0]), faixa[1]))
            self._slider.pack(fill="x", pady=(3, 0))

    def ler(self) -> float:
        """Valor numérico digitado; levanta ValueError com o nome do campo se inválido."""
        texto = self._var.get().strip().replace(",", ".")
        try:
            v = float(texto)
        except ValueError:
            v = math.nan
        if not math.isfinite(v):
            if not self._erro:
                self._entrada.configure(border_color=ERRO)
                self._erro = True
            raise ValueError(f"'{self._rotulo}' deve ser um número real (ex.: 50 ou 1e9).")
        if self._erro:
            self._entrada.configure(border_color=BORDA)
            self._erro = False
        return v

    def definir(self, valor: float, notificar: bool = True) -> None:
        """Preenche o campo (e o slider, com saturação) e opcionalmente notifica."""
        self._var.set(_fmt_entrada(valor))
        if self._erro:
            self._entrada.configure(border_color=BORDA)
            self._erro = False
        if self._slider is not None:
            lo, hi = self._faixa
            self._slider.set(min(max(valor, lo), hi))
        if notificar:
            self._ao_mudar()

    def _ao_deslizar(self, v: float) -> None:
        self._var.set(_fmt_entrada(v))
        if self._erro:
            self._entrada.configure(border_color=BORDA)
            self._erro = False
        self._ao_mudar()

    def _confirmar(self, _evento=None) -> None:
        try:
            v = self.ler()
            if self._slider is not None:
                lo, hi = self._faixa
                self._slider.set(min(max(v, lo), hi))
        except ValueError:
            pass
        self._ao_mudar()


# ---------------------------------------------------------------------------
# Carta de Smith interativa
# ---------------------------------------------------------------------------

class CartaSmithInterativa(ctk.CTkFrame):
    """Painel completo: controles à esquerda, carta interativa à direita."""

    def __init__(self, master):
        super().__init__(master, fg_color=FUNDO)
        self._est: Optional[sc.EstadoCarga] = None
        self._solucoes: list[sc.SolucaoToco] = []
        self._casamento_ativo = False
        self._animando = False
        self._art_grade: list = []
        self._art_casamento: list = []
        self._art_anim: list = []
        self._artistas_dinamicos: list = []
        self._background = None
        self._after_id = None
        self._anim_job = None
        self._varredura_job = None
        self._t_hover = 0.0

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._montar_controles()
        self._montar_carta()
        self._desenhar_grade()
        self._criar_artistas_dinamicos()
        self.canvas.mpl_connect("draw_event", self._ao_desenhar)
        self._atualizar_agora()

    # ===== layout ==========================================================

    def _montar_controles(self) -> None:
        esquerda = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, width=480)
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(18, 12), pady=12)
        esquerda.grid_propagate(False)
        ctk.CTkLabel(esquerda, text="10 · Carta de Smith interativa", font=("Segoe UI", 14, "bold"),
                     text_color=DESTAQUE, anchor="w").pack(fill="x", padx=16, pady=(14, 6))
        self._abas = ctk.CTkSegmentedButton(
            esquerda, values=["Carga & Linha", "Casamento"], command=self._trocar_aba,
            selected_color=COR_TABULAR, selected_hover_color=COR_TABULAR,
            unselected_color=CARD_CLARO, unselected_hover_color=BORDA, text_color=TEXTO)
        self._abas.pack(fill="x", padx=14, pady=(0, 8))

        self._aba_carga = ctk.CTkScrollableFrame(esquerda, fg_color="transparent")
        self._aba_toco = ctk.CTkFrame(esquerda, fg_color="transparent")

        # ----- aba 1: carga e linha -----
        a = self._aba_carga
        mudar = self._agendar
        self._p_z0 = ParametroNumerico(a, "Z0", "Ω", 50, mudar)
        self._p_rl = ParametroNumerico(a, "RL", "Ω", 100, mudar, (0, 500))
        self._p_xl = ParametroNumerico(a, "XL", "Ω", 80, mudar, (-500, 500))
        self._p_f = ParametroNumerico(a, "Frequência f", "Hz", 1e9, mudar)
        self._p_v = ParametroNumerico(a, "Velocidade de propagação v", "m/s", 3e8, mudar)
        self._p_d = ParametroNumerico(a, "Distância d/λ (carga → gerador)", "λ", 0.1, mudar, (0, 0.5), 500)
        for p in (self._p_z0, self._p_rl, self._p_xl, self._p_f, self._p_v, self._p_d):
            p.pack(fill="x", padx=8, pady=5)
        self._lbl_d = ctk.CTkLabel(a, text="", text_color=TEXTO_SUAVE, anchor="w", justify="left",
                                   font=("Segoe UI", 11), wraplength=240)
        self._lbl_d.pack(fill="x", padx=10)

        self._var_adm = ctk.BooleanVar(value=False)
        self._var_escala = ctk.BooleanVar(value=False)
        self._var_yd = ctk.BooleanVar(value=False)
        for texto, var, cmd in (("Grade de admitância", self._var_adm, self._redesenhar_grade),
                                ("Escalas de λ\nWTG interna\nWTL externa", self._var_escala, self._redesenhar_grade),
                                ("Mostrar y(d)\nno ponto da linha", self._var_yd, self._agendar)):
            ctk.CTkCheckBox(a, text=texto, variable=var, command=cmd, text_color=TEXTO,
                            fg_color=DESTAQUE, hover_color=DESTAQUE_HOVER,
                            checkmark_color="#0B0F16").pack(
                                anchor="w", fill="x", padx=10, pady=4
                            )

        for texto, cmd in (("Preencher exemplo", self.preencher_exemplo),
                           ("▶ Varrer d", self._varrer_d)):
            ctk.CTkButton(a, text=texto, command=cmd, height=34, fg_color=CARD_CLARO,
                          hover_color=BORDA, text_color=TEXTO).pack(fill="x", padx=11, pady=4)

        # ----- aba 2: casamento por toco simples -----
        t = self._aba_toco
        ctk.CTkLabel(t, text="Casamento por toco simples", text_color=TEXTO, anchor="w",
                     font=("Segoe UI", 13, "bold")).pack(fill="x", padx=14)
        self._om_topo = ctk.CTkOptionMenu(t, values=["Paralelo (shunt)", "Série"], command=self._opcao_toco,
                                          fg_color=CARD_CLARO, button_color=DESTAQUE,
                                          button_hover_color=DESTAQUE_HOVER, dropdown_fg_color=CARD)
        self._om_term = ctk.CTkOptionMenu(t, values=["Curto-circuito", "Circuito aberto"],
                                          command=self._opcao_toco, fg_color=CARD_CLARO,
                                          button_color=DESTAQUE, button_hover_color=DESTAQUE_HOVER,
                                          dropdown_fg_color=CARD)
        self._om_topo.pack(fill="x", padx=14, pady=(6, 3))
        self._om_term.pack(fill="x", padx=14, pady=3)
        ctk.CTkButton(t, text="Solucionar Graficamente & Numericamente", command=self.solucionar,
                      height=38, fg_color=DESTAQUE, hover_color=DESTAQUE_HOVER, text_color="#0B0F16",
                      font=("Segoe UI", 12, "bold")).pack(fill="x", padx=14, pady=(8, 4))
        linha2 = ctk.CTkFrame(t, fg_color="transparent")
        linha2.pack(fill="x", padx=11)
        for i in (1, 2):
            ctk.CTkButton(linha2, text=f"▶ Animar sol. {i}", height=30, fg_color=CARD_CLARO,
                          hover_color=BORDA, text_color=COR_SOL[i - 1],
                          command=lambda k=i: self._animar(k)).pack(side="left", expand=True, fill="x", padx=3)
        ctk.CTkButton(linha2, text="Limpar", height=30, width=70, fg_color=CARD_CLARO, hover_color=BORDA,
                      text_color=TEXTO, command=self._limpar_casamento).pack(side="left", padx=3)
        self.painel = PainelSaida(t)
        self.painel.pack(fill="both", expand=True, padx=10, pady=(8, 8))
        self.painel.mostrar_secoes([("Pronto", [("Instruções",
            "Ajuste a carga na aba 'Carga & Linha' e clique em Solucionar.")])])

        self._abas.set("Carga & Linha")
        self._aba_carga.pack(fill="both", expand=True, padx=6, pady=(0, 10))

    def _montar_carta(self) -> None:
        direita = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14)
        direita.grid(row=0, column=1, sticky="nsew", padx=(12, 18), pady=12)
        direita.grid_rowconfigure(0, weight=1)
        direita.grid_columnconfigure(0, weight=1)
        self.figura = Figure(figsize=(6, 6), dpi=100, facecolor=CARD)
        self.ax = self.figura.add_axes([0, 0, 1, 1])
        self.canvas = FigureCanvasTkAgg(self.figura, master=direita)
        w = self.canvas.get_tk_widget()
        w.configure(bg=CARD, highlightthickness=0)
        w.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 0))
        self._lbl_status = ctk.CTkLabel(direita, text="", text_color=TEXTO, anchor="w", justify="left",
                                        font=("Consolas", 12), wraplength=560, height=44)
        self._lbl_status.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 8))
        self.canvas.mpl_connect("motion_notify_event", self._ao_mover)
        self.canvas.mpl_connect("button_press_event", self._ao_clicar)
        self.canvas.mpl_connect("axes_leave_event", lambda _e: self._ocultar_hover())

    # ===== grade ===========================================================

    def _redesenhar_grade(self) -> None:
        self._desenhar_grade()
        self.canvas.draw_idle()

    def _desenhar_grade(self) -> None:
        for art in self._art_grade:
            try:
                art.remove()
            except (ValueError, NotImplementedError):
                pass
        self._art_grade.clear()
        ax = self.ax
        escala = self._var_escala.get() if hasattr(self, "_var_escala") else False
        adm = self._var_adm.get() if hasattr(self, "_var_adm") else False
        lim = LIMITE_COM_ESCALA if escala else LIMITE_SEM_ESCALA
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")

        def linha(pts, cor, lw, ls="-", alpha=1.0, z=1):
            ln, = ax.plot(pts.real, pts.imag, color=cor, lw=lw, ls=ls, alpha=alpha, zorder=z)
            self._art_grade.append(ln)

        def texto(x, y, s, cor, ha="center", va="center", tam=7.0):
            t = ax.text(x, y, s, color=cor, fontsize=tam, ha=ha, va=va, zorder=6)
            self._art_grade.append(t)

        disco = Circle((0, 0), 1.0, facecolor=FUNDO, edgecolor="none", zorder=0)
        ax.add_patch(disco)
        self._art_grade.append(disco)

        if adm:   # a grade de admitância é a de impedância refletida (Γ → −Γ)
            for r in sc.R_GRADE:
                linha(-sc.pontos_circulo(sc.circulo_resistencia(r)), COR_G, 0.8, "--", 0.8)
            for x in sc.X_GRADE:
                for sgn in (1, -1):
                    linha(-sc.pontos_arco_reatancia(sgn * x), COR_B, 0.8, "--", 0.8)
        for r in sc.R_GRADE:
            linha(sc.pontos_circulo(sc.circulo_resistencia(r)), COR_R,
                  1.7 if r == 1.0 else 1.0, "-", 0.95 if r == 1.0 else 0.75)
        for x in sc.X_GRADE:
            for sgn in (1, -1):
                linha(sc.pontos_arco_reatancia(sgn * x), COR_X, 1.0, "-", 0.8)
        linha(np.array([-1.0 + 0j, 1.0 + 0j]), TEXTO_SUAVE, 1.0, "-", 0.9)     # x = 0
        linha(sc.pontos_circulo(sc.Circulo(0, 0, 1.0)), COR_BORDA, 1.8, "-", 1.0, 3)

        for r in sc.R_GRADE:      # rótulos de r sobre o eixo real
            texto((r - 1) / (r + 1), 0.045, f"{r:g}", COR_R, tam=7.5)
        for x in sc.X_GRADE:      # rótulos de x na borda
            for sgn in (1, -1):
                g = sc.z_para_gamma(1j * sgn * x)
                texto(1.075 * g.real, 1.075 * g.imag, f"{sgn * x:+g}".replace("+", "+j").replace("-", "−j"),
                      COR_X, tam=7)

        if escala:
            xs, ys = [], []
            for k in range(50):
                lam = k * 0.01
                th = math.pi - 4 * math.pi * lam
                r2 = 1.03 if k % 5 == 0 else 1.015
                xs += [math.cos(th), r2 * math.cos(th), math.nan]
                ys += [math.sin(th), r2 * math.sin(th), math.nan]
            ln, = ax.plot(xs, ys, color=TEXTO_SUAVE, lw=0.8, zorder=2)
            self._art_grade.append(ln)
            for k in range(0, 50, 5):
                lam = k * 0.01
                th = math.pi - 4 * math.pi * lam
                texto(1.115 * math.cos(th), 1.115 * math.sin(th), f"{lam:.2f}", TEXTO_SUAVE, tam=6.5)
                texto(1.205 * math.cos(th), 1.205 * math.sin(th), f"{(0.5 - lam) % 0.5:.2f}", DESTAQUE, tam=6.5)
            texto(-1.27, -1.27, "interno: λ→gerador (WTG)\nexterno: λ→carga (WTL)", TEXTO_SUAVE,
                  ha="left", va="center", tam=6.5)

    def _criar_artistas_dinamicos(self) -> None:
        ax = self.ax
        self._ln_roe, = ax.plot([], [], "--", color=DESTAQUE, lw=1.3, zorder=4)
        self._ln_arco, = ax.plot([], [], "-", color=DESTAQUE, lw=2.6, zorder=5)
        self._pt_zl, = ax.plot([], [], "o", color=DESTAQUE, ms=8, mec="white", mew=1.2, zorder=8)
        self._pt_yl, = ax.plot([], [], "s", color="none", mec=DESTAQUE, ms=7, mew=1.6, zorder=8)
        self._pt_zd, = ax.plot([], [], "D", color="white", ms=7, mec=DESTAQUE, zorder=9)
        self._pt_yd, = ax.plot([], [], "D", color="none", mec="white", ms=7, mew=1.4, zorder=9)
        self._pt_hover, = ax.plot([], [], "+", color="white", ms=13, mew=1.4, zorder=12)
        self._pt_fixo, = ax.plot([], [], "x", color="#FACC15", ms=10, mew=2, zorder=12)

        def anot(cor, tam=8):
            a = ax.annotate("", xy=(0, 0), xytext=(7, 7), textcoords="offset points", color=cor,
                            fontsize=tam, zorder=13, annotation_clip=False, visible=False)
            return a
        self._tx_zl, self._tx_yl, self._tx_zd, self._tx_yd = (anot(DESTAQUE), anot(DESTAQUE),
                                                               anot("white"), anot("white"))
        box = dict(boxstyle="round,pad=0.4", fc=CARD, ec=DESTAQUE, alpha=0.96)
        box2 = dict(boxstyle="round,pad=0.4", fc=CARD, ec="#FACC15", alpha=0.96)
        self._tooltip = ax.annotate("", xy=(0, 0), xytext=(12, 12), textcoords="offset points",
                                    fontsize=8, family="monospace", color=TEXTO, bbox=box, multialignment="left", zorder=20,
                                    annotation_clip=False, visible=False)
        self._tooltip_fixo = ax.annotate("", xy=(0, 0), xytext=(12, 12), textcoords="offset points",
                                         fontsize=8, family="monospace", color=TEXTO, bbox=box2, multialignment="left",
                                         zorder=19, annotation_clip=False, visible=False)
        self._artistas_dinamicos = [
            self._ln_roe, self._ln_arco, self._pt_zl, self._pt_yl, self._pt_zd,
            self._pt_yd, self._pt_hover, self._pt_fixo, self._tx_zl, self._tx_yl,
            self._tx_zd, self._tx_yd, self._tooltip_fixo, self._tooltip,
        ]
        if self.canvas.supports_blit:
            for artist in self._artistas_dinamicos:
                artist.set_animated(True)

    def _ao_desenhar(self, _evento) -> None:
        if not self.canvas.supports_blit:
            return
        self._background = self.canvas.copy_from_bbox(self.ax.bbox)
        self._desenhar_artistas_dinamicos()

    def _desenhar_artistas_dinamicos(self) -> None:
        if not self.canvas.supports_blit or self._background is None:
            self.canvas.draw_idle()
            return
        self.canvas.restore_region(self._background)
        for artist in sorted(self._artistas_dinamicos, key=lambda item: item.get_zorder()):
            if artist.get_visible():
                self.ax.draw_artist(artist)
        self.canvas.blit(self.ax.bbox)

    # ===== estado e atualização ===========================================

    def _agendar(self) -> None:
        """Agrupa várias mudanças (ex.: arrastar slider) em uma única atualização."""
        if self._after_id is None:
            self._after_id = self.after(12, self._atualizar_agora)

    def _status(self, texto: str, erro: bool = False) -> None:
        self._lbl_status.configure(text=texto, text_color=ERRO if erro else TEXTO)

    def _lambda_m(self) -> float:
        return self._p_v.ler() / self._p_f.ler()

    def _ler_parametros(self) -> tuple[float, complex, float, float]:
        z0 = self._p_z0.ler()
        rl, xl = self._p_rl.ler(), self._p_xl.ler()
        d = self._p_d.ler()
        f, v = self._p_f.ler(), self._p_v.ler()
        if z0 <= 0:
            raise ValueError("Z0 deve ser positivo.")
        if rl < 0:
            raise ValueError("RL deve ser ≥ 0 (carga passiva).")
        if f <= 0 or v <= 0:
            raise ValueError("f e v devem ser positivos.")
        if d < 0:
            raise ValueError("d/λ deve ser ≥ 0.")
        return z0, complex(rl, xl), d, v / f

    def _atualizar_agora(self) -> None:
        self._after_id = None
        try:
            z0, zl, d, lam = self._ler_parametros()
            if abs(zl + z0) < 1e-12:
                raise ValueError("ZL = −Z0 é singular.")
            est = sc.estado_carga(zl, z0, d)
        except ValueError as erro:
            self._status(f"⚠ {erro}", erro=True)
            return
        self._est = est
        gl = est.gamma_l
        self._lbl_d.configure(text=f"λ = v/f = {fmt(lam, 5)} m   ·   d = {fmt(d * lam, 5)} m "
                                   f"({fmt(d, 4)} λ = {fmt(720 * d % 360, 4)}° de rotação mod 360°)")
        # círculo de ROE, carga, arco até d e ponto z(d)
        self._ln_roe.set_data(*self._xy(sc.pontos_circulo(sc.Circulo(0, 0, abs(gl)))))
        self._pt_zl.set_data([gl.real], [gl.imag])
        yl = -gl
        self._pt_yl.set_data([yl.real], [yl.imag])
        arco = sc.arco_rotacao(gl, d)
        self._ln_arco.set_data(*self._xy(arco))
        gd = est.gamma_d
        self._pt_zd.set_data([gd.real], [gd.imag])
        mostrar_yd = self._var_yd.get()
        self._pt_yd.set_data([-gd.real] if mostrar_yd else [], [-gd.imag] if mostrar_yd else [])
        self._rotular(self._tx_zl, gl, f"zL={_c(est.zl_n, 3)}")
        self._rotular(self._tx_yl, yl, f"yL={_c(est.yl_n, 3)}")
        self._rotular(self._tx_zd, gd, f"z(d)={_c(est.z_d_n, 3)}", visivel=not self._animando)
        self._rotular(self._tx_yd, -gd, f"y(d)={_c(est.y_d_n, 3)}",
                      visivel=mostrar_yd and not self._animando)
        self._status(f"ZL = {_c(zl, 4)} Ω   zL = {_c(est.zl_n)}   ΓL = {formatar_polar(gl, 3)}   "
                     f"ROE = {fmt(est.roe, 4)}   RL = {fmt(est.perda_retorno_db, 4)} dB")
        if self._casamento_ativo:
            self.solucionar(auto=True)
        self._desenhar_artistas_dinamicos()

    @staticmethod
    def _xy(pts: np.ndarray):
        return pts.real, pts.imag

    @staticmethod
    def _rotular(anot, g: complex, texto: str, visivel: bool = True) -> None:
        anot.xy = (g.real, g.imag)
        anot.set_text(texto)
        anot.xyann = (8, 8) if g.imag >= 0 else (8, -14)
        anot.set_visible(visivel)

    def preencher_exemplo(self) -> None:
        """Exemplo clássico: ZL = 200 + j160 Ω em Z0 = 100 Ω."""
        for p, v in ((self._p_z0, 100), (self._p_rl, 200), (self._p_xl, 160), (self._p_f, 1e9),
                     (self._p_v, 3e8), (self._p_d, 0.1)):
            p.definir(v, notificar=False)
        self._atualizar_agora()

    # ===== hover / clique ==================================================

    def _texto_ponto(self, g: complex) -> str:
        z0 = self._est.z0 if self._est else 50.0
        info = sc.analisar_ponto(g, self._est.gamma_l if self._est else None)
        linhas = [
            f"z = r+jx = {_c(info.z)}",
            f"y = g+jb = {_c(info.y)}",
            f"Z = {_c(info.z * z0)} Ω" if math.isfinite(info.z.real) else "Z = ∞",
            f"Γ = {fmt(info.modulo, 4)} ∠ {fmt(info.fase_graus, 4)}°",
            f"ROE = {fmt(info.roe, 4)}",
            f"λ: WTG {fmt(info.wtg, 3)} | WTL {fmt(info.wtl, 3)}",
        ]
        if info.d_desde_carga is not None and not math.isnan(info.d_desde_carga):
            try:
                lam = self._lambda_m()
                linhas.append(f"d desde ZL = {fmt(info.d_desde_carga, 3)} λ = {fmt(info.d_desde_carga * lam, 4)} m")
            except ValueError:
                linhas.append(f"d desde ZL = {fmt(info.d_desde_carga, 3)} λ")
        return "\n".join(linhas)

    @staticmethod
    def _posicionar(tip, g: complex) -> None:
        direita = g.real > 0.3
        cima = g.imag > 0.3
        tip.xy = (g.real, g.imag)
        tip.xyann = (-14 if direita else 14, -14 if cima else 14)
        tip.set_ha("right" if direita else "left")
        tip.set_va("top" if cima else "bottom")

    def _ao_mover(self, ev) -> None:
        if ev.inaxes is not self.ax or ev.xdata is None:
            self._ocultar_hover()
            return
        g = complex(ev.xdata, ev.ydata)
        if abs(g) > 1.0:
            self._ocultar_hover()
            return
        agora = time.monotonic()
        if agora - self._t_hover < 0.03:
            return
        self._t_hover = agora
        self._pt_hover.set_data([g.real], [g.imag])
        self._tooltip.set_text(self._texto_ponto(g))
        self._posicionar(self._tooltip, g)
        self._tooltip.set_visible(True)
        self._desenhar_artistas_dinamicos()

    def _ocultar_hover(self) -> None:
        if self._tooltip.get_visible():
            self._tooltip.set_visible(False)
            self._pt_hover.set_data([], [])
            self._desenhar_artistas_dinamicos()

    def _ao_clicar(self, ev) -> None:
        if ev.inaxes is not self.ax or ev.xdata is None:
            return
        if ev.button == 3:
            self._pt_fixo.set_data([], [])
            self._tooltip_fixo.set_visible(False)
            self._desenhar_artistas_dinamicos()
            return
        g = complex(ev.xdata, ev.ydata)
        if abs(g) > 1.0:
            return
        self._fixar_ponto(g)

    def _fixar_ponto(self, g: complex) -> None:
        """Fixa um ponto Γ na carta com seu tooltip persistente."""
        self._pt_fixo.set_data([g.real], [g.imag])
        self._tooltip_fixo.set_text(self._texto_ponto(g))
        self._posicionar(self._tooltip_fixo, g)
        self._tooltip_fixo.xyann = (-self._tooltip_fixo.xyann[0], -self._tooltip_fixo.xyann[1])
        self._tooltip_fixo.set_ha("left" if self._tooltip_fixo.get_ha() == "right" else "right")
        self._tooltip_fixo.set_va("bottom" if self._tooltip_fixo.get_va() == "top" else "top")
        self._tooltip_fixo.set_visible(True)
        self._desenhar_artistas_dinamicos()

    # ===== casamento ========================================================

    def _trocar_aba(self, nome: str) -> None:
        self._aba_carga.pack_forget()
        self._aba_toco.pack_forget()
        alvo = self._aba_carga if nome == "Carga & Linha" else self._aba_toco
        alvo.pack(fill="both", expand=True, padx=6, pady=(0, 10))

    def _opcoes_toco(self) -> tuple[str, str]:
        topo = "paralelo" if self._om_topo.get().startswith("Paralelo") else "serie"
        term = "curto" if self._om_term.get().startswith("Curto") else "aberto"
        return topo, term

    def _opcao_toco(self, _valor=None) -> None:
        if self._casamento_ativo:
            self.solucionar(auto=True)

    def _limpar_casamento(self) -> None:
        self._parar_animacao()
        for art in self._art_casamento:
            try:
                art.remove()
            except (ValueError, NotImplementedError):
                pass
        self._art_casamento.clear()
        self._solucoes = []
        self._casamento_ativo = False
        leg = self.ax.get_legend()
        if leg is not None:
            leg.remove()
        self.canvas.draw_idle()

    def solucionar(self, auto: bool = False) -> None:
        """Calcula as soluções de toco simples e as desenha sobre a carta."""
        self._parar_animacao()
        try:
            z0, zl, _d, _lam = self._ler_parametros()
            topo, term = self._opcoes_toco()
            sols = sc.resolver_toco_simples(zl, z0, topo, term)
        except ValueError as erro:
            self._limpar_casamento()
            self.painel.mostrar_erro(str(erro))
            if not auto:
                self._abas.set("Casamento")
                self._trocar_aba("Casamento")
            return
        self._solucoes = sols
        self._casamento_ativo = True
        self._desenhar_casamento()
        self.painel.mostrar_secoes(self._secoes_resultado())
        if not auto:
            self._abas.set("Casamento")
            self._trocar_aba("Casamento")
        self.canvas.draw_idle()

    def _desenhar_casamento(self) -> None:
        for art in self._art_casamento:
            try:
                art.remove()
            except (ValueError, NotImplementedError):
                pass
        self._art_casamento.clear()
        ax = self.ax
        handles = []
        for sol in self._solucoes:
            cor = COR_SOL[(sol.indice - 1) % 2]
            tr = sc.trajetoria_toco(sol)
            par = sol.topologia == "paralelo"
            ln1, = ax.plot(tr.linha.real, tr.linha.imag, "-", color=cor, lw=2.4, zorder=7)
            ln2, = ax.plot(tr.toco.real, tr.toco.imag, "-", color=cor, lw=2.4, zorder=7)
            ln3, = ax.plot(tr.arco_terminacao.real, tr.arco_terminacao.imag, ":", color=cor, lw=1.6, zorder=6)
            mj, = ax.plot([tr.p_juncao.real], [tr.p_juncao.imag], "o", color=cor, ms=8, mec="white", zorder=10)
            self._art_casamento += [ln1, ln2, ln3, mj]
            if len(tr.linha) >= 2 and abs(tr.linha[-1] - tr.linha[-2]) > 1e-9:
                seta = ax.annotate("", xy=(tr.linha[-1].real, tr.linha[-1].imag),
                                   xytext=(tr.linha[-2].real, tr.linha[-2].imag),
                                   arrowprops=dict(arrowstyle="-|>", color=cor, lw=1.6), zorder=9)
                self._art_casamento.append(seta)
            nome_w = "y" if par else "z"
            rot = ax.annotate(f"{nome_w}{sol.indice}={_c(sol.w_juncao, 3)}",
                              xy=(tr.p_juncao.real, tr.p_juncao.imag), xytext=(8, 8 if sol.indice == 1 else -16),
                              textcoords="offset points", color=cor, fontsize=8, zorder=13)
            rot2 = ax.annotate(f"ℓ{sol.indice}={fmt(sol.l_lambda, 3)}λ",
                               xy=(tr.p_toco_in.real, tr.p_toco_in.imag), xytext=(6, -4),
                               textcoords="offset points", color=cor, fontsize=7.5, zorder=13)
            self._art_casamento += [rot, rot2]
            handles.append((ln1, f"Sol. {sol.indice}: d={fmt(sol.d_lambda, 3)}λ  ℓ={fmt(sol.l_lambda, 3)}λ"))
        # y_L (paralelo) e ponto casado
        centro, = ax.plot([0], [0], "*", color="white", ms=13, mec=DESTAQUE, zorder=11)
        self._art_casamento.append(centro)
        rc = ax.annotate("casado 1+j0", xy=(0, 0), xytext=(6, -14), textcoords="offset points",
                         color="white", fontsize=8, zorder=13)
        self._art_casamento.append(rc)
        leg = ax.legend([h for h, _ in handles], [t for _, t in handles], loc="upper left",
                        bbox_to_anchor=(0.0, 1.0), fontsize=8, facecolor=CARD, edgecolor=BORDA,
                        labelcolor=TEXTO, framealpha=0.95)
        leg.set_zorder(30)

    def _secoes_resultado(self):
        est = self._est
        try:
            lam = self._lambda_m()
        except ValueError:
            lam = math.nan
        z0 = est.z0
        topo, term = self._opcoes_toco()
        par = topo == "paralelo"
        secoes = [("Carga", [
            ("ZL", f"{_c(est.zl, 4)} Ω"), ("zL", _c(est.zl_n, 4)), ("yL", _c(est.yl_n, 4)),
            ("ΓL", formatar_polar(est.gamma_l, 4)), ("ROE", fmt(est.roe, 5))])]
        for sol in self._solucoes:
            if sol.d_lambda == 0 and sol.l_lambda == 0 and abs(est.gamma_l) < 1e-12:
                secoes.append(("Solução", [("Resultado", "Carga já casada (Γ = 0): sem toco")]))
                continue
            res = abs(sc.gamma_apos_toco(sol))
            if par:
                el = [("y(d) na junção", _c(sol.w_juncao, 4)),
                      ("b do toco (norm.)", fmt(sol.valor_toco, 5)),
                      ("Bs do toco", fmt_u(sol.valor_toco / z0, "S", 4))]
            else:
                el = [("z(d) na junção", _c(sol.w_juncao, 4)),
                      ("x do toco (norm.)", fmt(sol.valor_toco, 5)),
                      ("Xs do toco", fmt_u(sol.valor_toco * z0, "Ω", 4))]
            secoes.append((f"Solução {sol.indice}", [
                ("d (λ)", fmt(sol.d_lambda, 5)), ("d (m)", fmt(sol.d_lambda * lam, 5)),
                ("ℓ (λ)", fmt(sol.l_lambda, 5)), ("ℓ (m)", fmt(sol.l_lambda * lam, 5)),
                ("Rotação", f"{fmt(720 * sol.d_lambda, 5)}° (θ − 2βd)"), *el,
                ("|Γ| após o toco", f"{res:.2e}")]))
        if len(self._solucoes) == 2:
            menor = min(self._solucoes, key=lambda s: s.l_lambda)
            secoes.append(("Resumo", [("Toco mais curto", f"solução {menor.indice} (ℓ = {fmt(menor.l_lambda, 4)} λ)"),
                                      ("Trajetória", ("zL → yL → y(d)=1+jb → 1+j0" if par
                                                      else "zL → z(d)=1+jx → 1+j0"))]))
        return secoes

    # ===== animações ========================================================

    def _parar_animacao(self) -> None:
        if self._anim_job is not None:
            self.after_cancel(self._anim_job)
            self._anim_job = None
        self._animando = False
        self._tx_zd.set_visible(True)
        self._tx_yd.set_visible(self._var_yd.get())
        for art in self._art_anim:
            if art in self._artistas_dinamicos:
                self._artistas_dinamicos.remove(art)
            try:
                art.remove()
            except (ValueError, NotImplementedError):
                pass
        self._art_anim.clear()
        self._desenhar_artistas_dinamicos()

    def _animar(self, indice: int) -> None:
        """Move um marcador ao longo da solução ``indice`` (linha → toco) deixando rastro."""
        if not self._solucoes:
            self.solucionar()
        if not self._solucoes or indice > len(self._solucoes):
            return
        self._parar_animacao()
        self._animando = True
        self._tx_zd.set_visible(False)
        self._tx_yd.set_visible(False)
        tr = sc.trajetoria_toco(self._solucoes[indice - 1])
        pts = np.concatenate([tr.linha, tr.toco])
        passo = max(1, len(pts) // 140)
        self._anim_pts = np.append(pts[::passo], pts[-1])
        self._anim_i = 0
        ln, = self.ax.plot([], [], "-", color="white", lw=3.2, zorder=14)
        mk, = self.ax.plot([], [], "o", color="white", ms=11, mec=COR_SOL[indice - 1], mew=2.5, zorder=15)
        if self.canvas.supports_blit:
            ln.set_animated(True)
            mk.set_animated(True)
        self._artistas_dinamicos.extend((ln, mk))
        self._art_anim += [ln, mk]
        self._passo_animacao()

    def _passo_animacao(self) -> None:
        i = self._anim_i
        p = self._anim_pts[: i + 1]
        self._art_anim[0].set_data(p.real, p.imag)
        self._art_anim[1].set_data([p[-1].real], [p[-1].imag])
        self._desenhar_artistas_dinamicos()
        self._anim_i += 1
        if self._anim_i < len(self._anim_pts):
            self._anim_job = self.after(22, self._passo_animacao)
        else:
            self._anim_job = self.after(900, self._parar_animacao)

    def _varrer_d(self) -> None:
        """Anima d/λ de 0 a 0,5 (uma volta completa na carta)."""
        if self._varredura_job is not None:
            self.after_cancel(self._varredura_job)
            self._varredura_job = None
            return
        self._p_d.definir(0.0, notificar=False)
        self._passo_varredura()

    def _passo_varredura(self) -> None:
        try:
            d = self._p_d.ler()
        except ValueError:
            self._varredura_job = None
            return
        self._p_d.definir(min(d + 0.005, 0.5), notificar=False)
        self._atualizar_agora()
        self._varredura_job = self.after(30, self._passo_varredura) if d + 0.005 < 0.5 else None

    # ===== limpeza =========================================================

    def destroy(self) -> None:
        for job in (self._after_id, self._anim_job, self._varredura_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:  # noqa: BLE001 - encerramento: ignorar
                    pass
        super().destroy()
