"""
Utilitários para números complexos e conversões de unidades.

Este módulo não depende de interface gráfica. Ele oferece:

* ``parse_complexo``: interpreta texto digitado pelo usuário em forma
  retangular (``50-j25``, ``50-25j``, ``50+j50``) ou polar (``55.9<-26.57``,
  com ângulo em graus).
* ``formatar_retangular`` / ``formatar_polar``: exibem números complexos
  no formato usado em livros-texto de Linhas de Transmissão.
* Conversões entre Np/m e dB/m, graus e radianos e múltiplos de λ.
"""

from __future__ import annotations

import cmath
import math
import re

# 20·log10(e): fator que converte atenuação de neper (Np) para decibel (dB).
# Um neper corresponde a 8.686 dB, pois a amplitude decai como e^{-α·l}.
NP_PARA_DB: float = 20.0 / math.log(10.0)

# Padrões de número real: sem sinal (NUMU) e com sinal opcional (NUM).
_NUMU = r"(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
_NUM = rf"[+-]?{_NUMU}"

_RE_POLAR = re.compile(rf"^({_NUM})<({_NUM})$")          # 55.9<-26.57
_RE_REAL = re.compile(rf"^({_NUM})$")                    # 50
_RE_A_MAIS_JB = re.compile(rf"^({_NUM})([+-])j({_NUMU})$")  # 50-j25 / 50+j50
_RE_A_MAIS_BJ = re.compile(rf"^({_NUM})([+-])({_NUMU})j$")  # 50-25j
_RE_JB = re.compile(rf"^([+-]?)j({_NUMU})$")             # j50 / -j25
_RE_BJ = re.compile(rf"^({_NUM})j$")                     # 50j / -25j


def _normalizar_entrada(texto: str) -> str:
    """Remove espaços e padroniza símbolos para facilitar a análise."""
    s = texto.strip()
    s = s.replace("∠", "<").replace("°", "").replace(",", ".")
    s = s.replace("I", "j").replace("i", "j").replace("J", "j")
    return re.sub(r"\s+", "", s)


def parse_complexo(texto: str) -> complex:
    """
    Converte um texto em número complexo.

    Formatos aceitos:
        * Retangular: ``50-j25``, ``50-25j``, ``50+j50``, ``j50``, ``50``
        * Polar: ``55.9<-26.57`` (módulo < ângulo em graus)

    Entrada:
        texto: string digitada pelo usuário.
    Saída:
        Número complexo equivalente (valor em unidades SI, sem prefixos).
    Levanta:
        ValueError se o texto não estiver em nenhum formato aceito.
    """
    if texto is None or not texto.strip():
        raise ValueError("Informe um número complexo (ex.: 50-j25 ou 55.9<-26.57).")

    s = _normalizar_entrada(texto)

    # Forma polar: módulo e ângulo em graus.
    m = _RE_POLAR.match(s)
    if m:
        modulo = float(m.group(1))
        angulo_rad = math.radians(float(m.group(2)))
        return cmath.rect(modulo, angulo_rad)

    # Forma retangular: aceitamos várias ordenações, como "a+jb" ou "a+bj".
    m = _RE_A_MAIS_JB.match(s)
    if m:
        b = float(m.group(3)) * (1 if m.group(2) == "+" else -1)
        return complex(float(m.group(1)), b)

    m = _RE_A_MAIS_BJ.match(s)
    if m:
        b = float(m.group(3)) * (1 if m.group(2) == "+" else -1)
        return complex(float(m.group(1)), b)

    m = _RE_JB.match(s)
    if m:
        b = float(m.group(2)) * (-1 if m.group(1) == "-" else 1)
        return complex(0.0, b)

    m = _RE_BJ.match(s)
    if m:
        return complex(0.0, float(m.group(1)))

    m = _RE_REAL.match(s)
    if m:
        return complex(float(m.group(1)), 0.0)

    raise ValueError(
        f"Número complexo inválido: '{texto}'. "
        "Exemplos válidos: 50-j25, 50-25j, 50+j50 ou 55.9<-26.57."
    )


def _num(x: float, casas: int = 4) -> str:
    """Formata um real com ``casas`` algarismos significativos, zerando ruídos numéricos."""
    if abs(x) < 1e-12:
        x = 0.0
    return f"{x:.{casas}g}"


def formatar_retangular(z: complex, casas: int = 4) -> str:
    """
    Formata um complexo na forma retangular ``a ± j b``.

    Entrada:
        z: número complexo.
        casas: algarismos significativos de cada parte.
    Saída:
        Texto, por exemplo ``"50 - j25"``.
    """
    sinal = "+" if z.imag >= 0 else "-"
    return f"{_num(z.real, casas)} {sinal} j{_num(abs(z.imag), casas)}"


def formatar_polar(z: complex, casas: int = 4) -> str:
    """
    Formata um complexo na forma polar ``|z| ∠ θ°``.

    Entrada:
        z: número complexo.
        casas: algarismos significativos.
    Saída:
        Texto, por exemplo ``"59.82 ∠ -26.57°"``.
    """
    return f"{_num(abs(z), casas)} ∠ {_num(math.degrees(cmath.phase(z)), casas)}°"


# ---------------------------------------------------------------------------
# Conversões de unidades
# ---------------------------------------------------------------------------

def np_por_m_para_db_por_m(alpha_np: float) -> float:
    """
    Converte atenuação de Np/m para dB/m.

    Entrada:
        alpha_np: atenuação α em neper por metro (Np/m).
    Saída:
        Atenuação em decibel por metro (dB/m).
    """
    return alpha_np * NP_PARA_DB


def db_por_m_para_np_por_m(alpha_db: float) -> float:
    """
    Converte atenuação de dB/m para Np/m.

    Entrada:
        alpha_db: atenuação em dB/m.
    Saída:
        Atenuação em Np/m.
    """
    return alpha_db / NP_PARA_DB


def graus_para_radianos(graus: float) -> float:
    """Converte graus em radianos (π rad = 180°)."""
    return math.radians(graus)


def radianos_para_graus(radianos: float) -> float:
    """Converte radianos em graus."""
    return math.degrees(radianos)


def comprimento_em_lambdas(comprimento_m: float, lambda_m: float) -> float:
    """
    Converte um comprimento físico em múltiplos de λ (comprimento de onda).

    Entrada:
        comprimento_m: comprimento físico l (m).
        lambda_m: comprimento de onda λ (m), deve ser > 0.
    Saída:
        Razão l/λ (adimensional).
    """
    if lambda_m <= 0:
        raise ValueError("O comprimento de onda λ deve ser maior que zero.")
    return comprimento_m / lambda_m


def lambdas_em_metros(n_lambdas: float, lambda_m: float) -> float:
    """
    Converte múltiplos de λ em metros.

    Entrada:
        n_lambdas: número de comprimentos de onda (ex.: 0.25 para λ/4).
        lambda_m: comprimento de onda λ (m).
    Saída:
        Comprimento físico em metros.
    """
    if lambda_m <= 0:
        raise ValueError("O comprimento de onda λ deve ser maior que zero.")
    return n_lambdas * lambda_m


def lambdas_para_graus_eletricos(n_lambdas: float) -> float:
    """
    Converte múltiplos de λ em graus elétricos (1λ = 360°).

    Usado para interpretar βl: βl = 2π·(l/λ) rad = 360°·(l/λ).
    """
    return 360.0 * n_lambdas
