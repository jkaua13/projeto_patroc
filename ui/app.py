"""
Janela principal do aplicativo "Linhas de Transmissão e Ondas — Calculadora & Simulador".

Estrutura:
    * Barra superior fixa com Home e atalhos por área de conteúdo.
    * Tela Home com título, subtítulo e três cards de calculadoras e simuladores.
    * As três áreas de conteúdo estão implementadas.

A janela apenas organiza a navegação; cálculos e gráficos ficam nos módulos ``ui/``
e ``core/``.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from ui.componentes import (
    BORDA, CARD, CARD_CLARO, DESTAQUE, DESTAQUE_HOVER, FUNDO, TEXTO,
    CardUnidade,
)
from ui.unidade1 import TOPICOS_UNIDADE_1, Unidade1Frame
from ui.unidade2 import TOPICOS_UNIDADE_2 as CALCULADORAS_UNIDADE_2, Unidade2Frame
from ui.unidade3_frame import TOPICOS_UNIDADE_3, Unidade3Frame

TITULO_APP = "Linhas de Transmissão e Ondas"
SUBTITULO_APP = "Calculadora & Simulador"

# Tópicos de cada unidade, para os cards da Home e os painéis em construção.
TOPICOS_UNIDADE_2: tuple[str, ...] = tuple(rotulo for rotulo, _ in CALCULADORAS_UNIDADE_2)
TOPICOS_HOME_UNIDADE_1: tuple[str, ...] = tuple(
    rotulo.partition(" · ")[2] if " · " in rotulo else rotulo
    for rotulo, _ in TOPICOS_UNIDADE_1
)
TOPICOS_HOME_UNIDADE_2: tuple[str, ...] = tuple(
    rotulo.partition(" · ")[2] if " · " in rotulo else rotulo
    for rotulo in TOPICOS_UNIDADE_2
)


class TelaHome(ctk.CTkFrame):
    """Tela inicial com título, subtítulo e cards de conteúdo."""

    def __init__(self, master, ao_abrir: Callable[[str], None]):
        super().__init__(master, fg_color=FUNDO)
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(pady=(36, 8))
        ctk.CTkLabel(topo, text=TITULO_APP, text_color=TEXTO,
                     font=("Segoe UI", 30, "bold")).pack()
        ctk.CTkLabel(topo, text=SUBTITULO_APP,
                     text_color=DESTAQUE, font=("Segoe UI", 15)).pack(pady=(4, 0))

        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.pack(expand=True, fill="both", padx=40, pady=24)
        for coluna in range(3):
            cards.grid_columnconfigure(coluna, weight=1, uniform="cards")
        cards.grid_rowconfigure(0, weight=1)

        specs = (
            ("Unidade 1", "Fundamentos de Ondas EM, Parâmetros Distribuídos e Análise Analítica de LTs",
             TOPICOS_HOME_UNIDADE_1),
            ("Unidade 2", "Carta de Smith, Casamento de Impedâncias e Parâmetros Lineares (Z, Y, ABCD, S)",
             TOPICOS_HOME_UNIDADE_2),
            ("Unidade 3", "Guias de Onda, Cavidades Ressonantes e Fibras Ópticas", TOPICOS_UNIDADE_3),
        )
        for coluna, (chave, titulo, topicos) in enumerate(specs):
            card = CardUnidade(cards, titulo, topicos,
                               comando=lambda c=chave: ao_abrir(c))
            card.grid(row=0, column=coluna, sticky="nsew", padx=10, pady=10)


class App(ctk.CTk):
    """Janela principal com barra de navegação e troca de telas por ``tkraise``."""

    def __init__(self):
        ctk.set_appearance_mode("dark")          # antes de criar a janela raiz
        ctk.set_default_color_theme("blue")
        super().__init__()
        self.title(f"{TITULO_APP} — {SUBTITULO_APP}")
        self.geometry("1280x820")
        self.minsize(1100, 720)
        self.configure(fg_color=FUNDO)

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._criar_barra()

        self._telas: dict[str, ctk.CTkFrame] = {}
        self._container = ctk.CTkFrame(self, fg_color=FUNDO)
        self._container.grid(row=1, column=0, sticky="nsew")
        self._container.grid_rowconfigure(0, weight=1)
        self._container.grid_columnconfigure(0, weight=1)

        self._registrar("Home", TelaHome(self._container, ao_abrir=self.abrir))
        self._registrar("Unidade 1", Unidade1Frame(self._container))
        self._registrar("Unidade 2", Unidade2Frame(self._container))
        self._registrar("Unidade 3", Unidade3Frame(self._container))
        self.abrir("Home")

    # ----- construção -------------------------------------------------------

    def _criar_barra(self) -> None:
        """Barra superior fixa com Home e atalhos para as unidades."""
        barra = ctk.CTkFrame(self, fg_color=CARD, corner_radius=0, height=56)
        barra.grid(row=0, column=0, sticky="ew")
        barra.grid_propagate(False)
        ctk.CTkLabel(barra, text="⚡ " + TITULO_APP, text_color=TEXTO,
                     font=("Segoe UI", 14, "bold")).pack(side="left", padx=18)
        self._botoes: dict[str, ctk.CTkButton] = {}
        for nome, chave in (
            ("🏠 Home", "Home"),
            ("Linhas de Transmissão", "Unidade 1"),
            ("Carta de Smith", "Unidade 2"),
            ("Guias de Onda", "Unidade 3"),
        ):
            botao = ctk.CTkButton(
                barra, text=nome, width=160, height=34, corner_radius=10,
                fg_color=CARD_CLARO, hover_color=BORDA, text_color=TEXTO,
                command=lambda c=chave: self.abrir(c),
            )
            botao.pack(side="left", padx=6, pady=11)
            self._botoes[chave] = botao

    def _registrar(self, chave: str, tela: ctk.CTkFrame) -> None:
        tela.grid(row=0, column=0, sticky="nsew")
        self._telas[chave] = tela

    # ----- navegação --------------------------------------------------------

    def abrir(self, chave: str) -> None:
        """Mostra a tela ``chave`` ("Home", "Unidade 1", "Unidade 2" ou "Unidade 3")."""
        if chave not in self._telas:
            raise KeyError(f"Tela desconhecida: {chave}")
        self._telas[chave].tkraise()
        for nome, botao in self._botoes.items():
            ativo = nome == chave
            botao.configure(fg_color=DESTAQUE if ativo else CARD_CLARO,
                            text_color="#0B0F16" if ativo else TEXTO,
                            hover_color=DESTAQUE_HOVER if ativo else BORDA)
