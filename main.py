"""
Ponto de entrada do aplicativo "Linhas de Transmissão e Ondas — Calculadora & Simulador".

Execução (a partir da pasta raiz do projeto):
    python main.py
"""

from ui.app import App


def main() -> None:
    """Cria a janela principal e inicia o laço de eventos do Tkinter."""
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
