"""
Componentes reutilizáveis da interface gráfica.

Este módulo contém apenas apresentação: campos de entrada, painel de saída,
cards e a ``CalculadoraBase``, que padroniza o layout de todas as calculadoras
(entradas à esquerda, resultados passo a passo à direita, botões
"Preencher Exemplo" e "Calcular" e gráfico opcional).

Toda matemática vive em ``core/``. As subclasses de ``CalculadoraBase``
apenas declaram campos, convertem texto em números e chamam funções de ``core``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from core.utils_complexos import formatar_polar, formatar_retangular, parse_complexo

# ---------------------------------------------------------------------------
# Paleta de engenharia (conforme especificação do projeto)
# ---------------------------------------------------------------------------
FUNDO = "#12161F"          # grafite — fundo da janela
CARD = "#1C2333"           # cards e painéis
CARD_CLARO = "#243049"     # hover / destaques secundários
DESTAQUE = "#00B4D8"       # ciano / azul-elétrico
DESTAQUE_HOVER = "#0096B7"
TEXTO = "#E6EDF7"
TEXTO_SUAVE = "#8B97AD"
ERRO = "#FF6B6B"
SUCESSO = "#4ADE80"
BORDA = "#2A3450"

FONTE_MONO = ("Consolas", 13)
FONTE_TITULO = ("Segoe UI", 22, "bold")
FONTE_SUBTITULO = ("Segoe UI", 13)
FONTE_SECAO = ("Segoe UI", 14, "bold")

# Uma secão de resultado é um título e uma lista de pares (rótulo, valor).
Secao = tuple[str, list[tuple[str, str]]]


@dataclass(frozen=True)
class Campo:
    """
    Descrição declarativa de um campo de entrada.

    Atributos:
        chave: identificador interno usado em ``executar``.
        rotulo: texto exibido ao usuário.
        unidade: unidade exibida ao lado (ex.: "Ω", "S/m").
        tipo: "real", "complexo" ou "opcoes".
        exemplo: valor de exemplo para o botão "Preencher Exemplo".
        opcoes: lista de opções quando ``tipo == "opcoes"``.
    """

    chave: str
    rotulo: str
    unidade: str = ""
    tipo: str = "real"
    exemplo: str = ""
    opcoes: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Formatação de saída
# ---------------------------------------------------------------------------

def fmt(x: float, casas: int = 6) -> str:
    """Formata um real com ``casas`` algarismos significativos (ex.: 1.23457e-05)."""
    return f"{x:.{casas}g}"


def fmt_u(x: float, unidade: str, casas: int = 6) -> str:
    """Formata um real acrescentando a unidade."""
    return f"{fmt(x, casas)} {unidade}".rstrip()


def fmt_c(z: complex) -> str:
    """Formata complexo em forma retangular e polar lado a lado."""
    return f"{formatar_retangular(z)}   ⇔   {formatar_polar(z)}"


# ---------------------------------------------------------------------------
# Campo de entrada
# ---------------------------------------------------------------------------

class CampoEntrada(ctk.CTkFrame):
    """Linha com rótulo, caixa de texto (ou menu de opções) e unidade."""

    def __init__(self, master, campo: Campo):
        super().__init__(master, fg_color="transparent")
        self.campo = campo
        ctk.CTkLabel(
            self, text=campo.rotulo, text_color=TEXTO, anchor="w", font=("Segoe UI", 12),
        ).pack(fill="x", padx=2, pady=(6, 0))

        linha = ctk.CTkFrame(self, fg_color="transparent")
        linha.pack(fill="x")
        if campo.tipo == "opcoes":
            self.widget = ctk.CTkOptionMenu(
                linha, values=list(campo.opcoes), fg_color=CARD_CLARO,
                button_color=DESTAQUE, button_hover_color=DESTAQUE_HOVER,
                dropdown_fg_color=CARD, width=220,
            )
            self.widget.set(campo.opcoes[0])
            self.widget.pack(side="left", fill="x", expand=True)
        else:
            self.widget = ctk.CTkEntry(
                linha, placeholder_text=campo.exemplo or "—", fg_color=CARD_CLARO,
                border_color=BORDA, text_color=TEXTO,
            )
            self.widget.pack(side="left", fill="x", expand=True)
        if campo.unidade:
            ctk.CTkLabel(linha, text=campo.unidade, text_color=TEXTO_SUAVE,
                         width=70, anchor="w").pack(side="left", padx=(6, 0))

    def obter(self) -> str:
        """Texto digitado (ou opção escolhida), sem espaços nas bordas."""
        return self.widget.get().strip()

    def definir(self, valor: str) -> None:
        """Preenche o campo com ``valor``."""
        if self.campo.tipo == "opcoes":
            self.widget.set(valor)
        else:
            self.widget.delete(0, "end")
            self.widget.insert(0, valor)


# ---------------------------------------------------------------------------
# Painel de saída
# ---------------------------------------------------------------------------

class PainelSaida(ctk.CTkTextbox):
    """Área somente-leitura que exibe resultados passo a passo e erros."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master, fg_color=CARD, text_color=TEXTO, font=FONTE_MONO,
            corner_radius=12, wrap="word", border_width=1, border_color=BORDA,
            **kwargs,
        )
        self.configure(state="disabled")
        self._textbox.tag_config("titulo", foreground=DESTAQUE, font=("Segoe UI", 13, "bold"))
        self._textbox.tag_config("rotulo", foreground=TEXTO_SUAVE)
        self._textbox.tag_config("valor", foreground=TEXTO)
        self._textbox.tag_config("erro", foreground=ERRO, font=("Segoe UI", 12, "bold"))
        self._textbox.tag_config("ok", foreground=SUCESSO)

    def limpar(self) -> None:
        """Apaga todo o conteúdo do painel."""
        self.configure(state="normal")
        self.delete("1.0", "end")
        self.configure(state="disabled")

    def _escrever(self, texto: str, tag: str) -> None:
        self.configure(state="normal")
        self._textbox.insert("end", texto, tag)
        self.configure(state="disabled")

    def mostrar_secoes(self, secoes: Sequence[Secao]) -> None:
        """Exibe uma lista de seções (título + pares rótulo/valor)."""
        self.limpar()
        for titulo, linhas in secoes:
            self._escrever(f"\n{titulo}\n", "titulo")
            largura = max((len(r) for r, _ in linhas), default=0)
            for rotulo, valor in linhas:
                self._escrever(f"  {rotulo:<{largura}}  ", "rotulo")
                self._escrever(f"{valor}\n", "valor")
        self._escrever("\n", "valor")

    def mostrar_erro(self, mensagem: str) -> None:
        """Exibe uma mensagem de erro amigável em destaque."""
        self.limpar()
        self._escrever("⚠  Não foi possível calcular\n\n", "erro")
        self._escrever(f"{mensagem}\n", "valor")


# ---------------------------------------------------------------------------
# Calculadora base
# ---------------------------------------------------------------------------

class CalculadoraBase(ctk.CTkFrame):
    """
    Molde para uma calculadora de um problema da Unidade 1.

    Subclasses definem:
        * ``campos``: lista de ``Campo``;
        * ``exemplo``: dicionário chave → valor de exemplo;
        * ``executar(valores)``: converte textos em números, chama ``core``
          e devolve as seções de resultado;
        * opcionalmente ``desenhar(valores)`` para atualizar um gráfico.

    Parâmetros:
        master: widget pai.
        titulo, descricao: cabeçalho exibido no topo.
        campos: sequência de ``Campo``.
        exemplo: valores de exemplo por chave.
        com_grafico: se True, reserva área para um gráfico Matplotlib.
    """

    def __init__(
        self,
        master,
        titulo: str,
        descricao: str,
        campos: Sequence[Campo],
        exemplo: dict[str, str],
        com_grafico: bool = False,
    ):
        super().__init__(master, fg_color=FUNDO)
        self.exemplo = exemplo
        self._campos: dict[str, CampoEntrada] = {}
        self._rotulos: dict[str, str] = {c.chave: c.rotulo for c in campos}
        self.figura: Optional[Figure] = None
        self.canvas: Optional[FigureCanvasTkAgg] = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ----- coluna esquerda: entradas -----
        esquerda = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, width=360)
        esquerda.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)
        esquerda.grid_propagate(False)
        ctk.CTkLabel(esquerda, text="Dados de entrada", font=FONTE_SECAO,
                     text_color=TEXTO).pack(anchor="w", padx=16, pady=(14, 4))
        rolagem = ctk.CTkScrollableFrame(esquerda, fg_color="transparent")
        rolagem.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        for campo in campos:
            entrada = CampoEntrada(rolagem, campo)
            entrada.pack(fill="x", padx=8, pady=2)
            self._campos[campo.chave] = entrada

        botoes = ctk.CTkFrame(esquerda, fg_color="transparent")
        botoes.pack(fill="x", padx=16, pady=(0, 14))
        ctk.CTkButton(botoes, text="Preencher Exemplo", fg_color=CARD_CLARO,
                      hover_color=BORDA, text_color=TEXTO, height=36,
                      command=self.preencher_exemplo).pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(botoes, text="Calcular", fg_color=DESTAQUE, hover_color=DESTAQUE_HOVER,
                      text_color="#0B0F16", height=36, font=("Segoe UI", 13, "bold"),
                      command=self.calcular).pack(side="left", expand=True, fill="x")

        # ----- coluna direita: cabeçalho, resultados e gráfico -----
        direita = ctk.CTkFrame(self, fg_color="transparent")
        direita.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=16)
        direita.grid_rowconfigure(1, weight=1)
        direita.grid_columnconfigure(0, weight=1)

        cabecalho = ctk.CTkFrame(direita, fg_color="transparent")
        cabecalho.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(cabecalho, text=titulo, font=FONTE_SECAO, text_color=DESTAQUE,
                     anchor="w").pack(fill="x")
        if descricao:
            ctk.CTkLabel(cabecalho, text=descricao, font=("Segoe UI", 12), text_color=TEXTO_SUAVE,
                         anchor="w", justify="left", wraplength=640).pack(fill="x", pady=(2, 8))

        self.painel = PainelSaida(direita)
        self.painel.grid(row=1, column=0, sticky="nsew")

        self._area_grafico: Optional[ctk.CTkFrame] = None
        self._grafico_placeholder: Optional[ctk.CTkLabel] = None
        if com_grafico:
            self._area_grafico = ctk.CTkFrame(direita, fg_color=CARD, corner_radius=12, height=300)
            self._area_grafico.grid(row=2, column=0, sticky="ew", pady=(10, 0))
            direita.grid_rowconfigure(1, weight=2)
            self._grafico_placeholder = ctk.CTkLabel(
                self._area_grafico,
                text="O gráfico será criado após o primeiro cálculo.",
                text_color=TEXTO_SUAVE,
            )
            self._grafico_placeholder.pack(expand=True)

        self.painel.mostrar_secoes([(
            "Pronto para calcular",
            [("Instruções", "Preencha os campos e clique em Calcular, ou use Preencher Exemplo.")],
        )])

    # ----- ciclo de vida ---------------------------------------------------

    def preencher_exemplo(self) -> None:
        """Carrega os valores de exemplo em todos os campos."""
        for chave, entrada in self._campos.items():
            if chave in self.exemplo:
                entrada.definir(self.exemplo[chave])

    def calcular(self) -> None:
        """Coleta as entradas, executa o cálculo e mostra os resultados ou o erro."""
        valores = {chave: entrada.obter() for chave, entrada in self._campos.items()}
        try:
            secoes = self.executar(valores)
            self.painel.mostrar_secoes(secoes)
            if self._area_grafico is not None:
                if self.figura is None:
                    self._criar_figura(self._area_grafico)
                self.desenhar(valores)
        except ValueError as erro:
            self.painel.mostrar_erro(str(erro))
        except (ArithmeticError, OverflowError) as erro:
            self.painel.mostrar_erro(f"Operação numérica inválida para estes dados ({erro}).")
        except Exception as erro:  # noqa: BLE001 - qualquer outra falha deve aparecer na tela, não só no console
            self.painel.mostrar_erro(f"Erro inesperado ({type(erro).__name__}): {erro}")

    # ----- utilidades para subclasses --------------------------------------

    def real(self, valores: dict[str, str], chave: str) -> float:
        """Lê um campo real; aceita vírgula decimal e notação científica."""
        texto = valores.get(chave, "").strip().replace(",", ".")
        try:
            if "_" in texto:   # float() aceitaria '1_000'; aqui é entrada inválida
                raise ValueError
            numero = float(texto)
            if not math.isfinite(numero):   # rejeita nan, inf e overflow (ex.: 1e999)
                raise ValueError
            return numero
        except ValueError:
            raise ValueError(
                f"'{self._rotulos[chave]}' deve ser um número real finito (ex.: 50 ou 1e-6)."
            ) from None

    def complexo(self, valores: dict[str, str], chave: str) -> complex:
        """Lê um campo complexo (formas retangular ou polar)."""
        try:
            z = parse_complexo(valores.get(chave, ""))
        except ValueError as erro:
            raise ValueError(f"'{self._rotulos[chave]}': {erro}") from None
        if not (math.isfinite(z.real) and math.isfinite(z.imag)):
            raise ValueError(f"'{self._rotulos[chave]}' deve ser um número finito.")
        return z

    def opcao(self, valores: dict[str, str], chave: str) -> str:
        """Lê a opção escolhida em um menu."""
        return valores.get(chave, "")

    def executar(self, valores: dict[str, str]) -> list[Secao]:  # pragma: no cover - abstrato
        """Implementado pelas subclasses: converte entradas e devolve as seções."""
        raise NotImplementedError

    # ----- gráfico (opcional) ----------------------------------------------

    def _criar_figura(self, master) -> None:
        """Cria figura Matplotlib com tema escuro e barra de ferramentas interativa."""
        if self._grafico_placeholder is not None:
            self._grafico_placeholder.destroy()
            self._grafico_placeholder = None
        self.figura = Figure(figsize=(6.4, 3.0), dpi=100, facecolor=CARD)
        self.canvas = FigureCanvasTkAgg(self.figura, master=master)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=CARD, highlightthickness=0)
        widget.pack(fill="both", expand=True, padx=6, pady=(6, 0))
        barra = NavigationToolbar2Tk(self.canvas, master, pack_toolbar=False)
        barra.update()
        barra.pack(side="bottom", fill="x")

    def estilizar_eixo(self, ax, titulo: str, ylabel: str) -> None:
        """Aplica o tema escuro a um eixo do Matplotlib."""
        ax.set_facecolor(FUNDO)
        ax.set_title(titulo, color=TEXTO, fontsize=10)
        ax.set_ylabel(ylabel, color=TEXTO_SUAVE)
        ax.tick_params(colors=TEXTO_SUAVE)
        for lado in ("bottom", "left", "top", "right"):
            ax.spines[lado].set_color(BORDA)
        ax.grid(True, color=BORDA, alpha=0.6, linewidth=0.6)

    def desenhar(self, valores: dict[str, str]) -> None:  # pragma: no cover - opcional
        """Atualiza o gráfico. Subclasses com gráfico devem sobrescrever."""

    def redesenhar_canvas(self) -> None:
        """Pede ao Tk que redesenhe o canvas do Matplotlib."""
        if self.canvas is not None:
            self.canvas.draw_idle()


# ---------------------------------------------------------------------------
# Card de navegação da Home
# ---------------------------------------------------------------------------

class CardUnidade(ctk.CTkFrame):
    """Card grande e clicável que leva a uma calculadora ou simulador."""

    def __init__(self, master, titulo: str, topicos: Sequence[str],
                 comando: Callable[[], None]):
        super().__init__(master, fg_color=CARD, corner_radius=18, border_width=1,
                         border_color=BORDA)
        self._comando = comando
        self.pack_propagate(False)
        ctk.CTkLabel(self, text=titulo, text_color=TEXTO, font=("Segoe UI", 17, "bold"),
                     anchor="w", justify="left", wraplength=260).pack(anchor="w", padx=22, pady=(20, 10))
        for topico in topicos:
            ctk.CTkLabel(self, text=f"•  {topico}", text_color=TEXTO_SUAVE,
                         font=("Segoe UI", 12), anchor="w", justify="left",
                         wraplength=260).pack(anchor="w", padx=22, pady=1)
        ctk.CTkButton(self, text="Abrir  →", fg_color=DESTAQUE,
                      hover_color=DESTAQUE_HOVER, text_color="#0B0F16",
                      font=("Segoe UI", 13, "bold"), height=38,
                      command=comando).pack(side="bottom", fill="x", padx=22, pady=20)
        for widget in (self,):
            widget.bind("<Enter>", lambda _e: self.configure(border_color=DESTAQUE))
            widget.bind("<Leave>", lambda _e: self.configure(border_color=BORDA))
