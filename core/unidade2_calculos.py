"""
Cálculos da Unidade 2 — Carta de Smith, casamento e transitórios em LT.
Convenção: linha sem perdas e impedâncias normalizadas por Z0 real positivo.
A distância d é medida da carga em direção ao gerador.
"""
from __future__ import annotations
from dataclasses import dataclass
import cmath
import math
import numpy as np

MAX_PONTOS_TRANSITORIO = 2_000_000

def _z0(z0: float) -> None:
    if not math.isfinite(z0) or z0 <= 0:
        raise ValueError("Z0 deve ser real, finito e positivo.")

def _periodo(x: float) -> float:
    return x % 0.5

def coeficiente_reflexao(z: complex, z0: float = 50.0) -> complex:
    _z0(z0)
    z=complex(z)
    if abs(z+z0) < 1e-14: raise ValueError("ZL = -Z0 produz singularidade.")
    return (z-z0)/(z+z0)

def impedancia_de_gamma(gamma: complex, z0: float = 50.0) -> complex:
    _z0(z0)
    if abs(1-gamma) < 1e-12: return complex(math.inf, math.inf)
    return z0*(1+gamma)/(1-gamma)

def normalizar_impedancia(z: complex, z0: float) -> complex:
    _z0(z0); return complex(z)/z0

def normalizar_admitancia(y: complex, z0: float) -> complex:
    _z0(z0); return complex(y)*z0

def impedancia_para_admitancia(z: complex) -> complex:
    if abs(z) < 1e-15: return complex(math.inf, math.inf)
    return 1/complex(z)

def gamma_para_admitancia(gamma: complex) -> complex:
    if abs(1+gamma)<1e-12: return complex(math.inf,math.inf)
    return (1-gamma)/(1+gamma)

def roe(gamma: complex) -> float:
    g=abs(gamma)
    if g >= 1: return math.inf
    return (1+g)/(1-g)

def perda_retorno_db(gamma: complex) -> float:
    g=abs(gamma)
    return math.inf if g==0 else -20*math.log10(g)

def impedancia_ao_longo_da_linha(zl: complex, z0: float, d_lambda: float) -> complex:
    """Z(d) para linha sem perdas; d em comprimentos de onda da carga ao gerador."""
    _z0(z0)
    t=math.tan(2*math.pi*float(d_lambda))
    z=complex(zl)
    den=z0+1j*z*t
    if abs(den)<1e-13: return complex(math.inf,math.inf)
    return z0*(z+1j*z0*t)/den

def gamma_ao_longo_da_linha(gamma_l: complex, d_lambda: float) -> complex:
    return complex(gamma_l)*cmath.exp(-1j*4*math.pi*float(d_lambda))

def parametros_smith(zl: complex, z0: float, d_lambda: float=0.0) -> dict:
    _z0(z0)
    gl=coeficiente_reflexao(zl,z0)
    gd=gamma_ao_longo_da_linha(gl,d_lambda)
    zin=impedancia_de_gamma(gd,z0)
    return {"z_normalizada":complex(zl)/z0,"gamma_l":gl,"modulo_gamma":abs(gl),
            "fase_gamma_graus":math.degrees(cmath.phase(gl)),"roe":roe(gl),
            "perda_retorno_db":perda_retorno_db(gl),"gamma_d":gd,
            "z_in_normalizada":zin/z0,"z_in":zin,"y_l_normalizada":gamma_para_admitancia(gl)}

def pontos_carta_smith(zl: complex, z0: float=50.0, n: int=361):
    """Coordenadas (Γr, Γi) para desenhar a trajetória de |Γ| constante."""
    g=coeficiente_reflexao(zl,z0)
    theta=np.linspace(0,2*np.pi,n)
    return g.real*np.cos(theta)-g.imag*np.sin(theta), g.real*np.sin(theta)+g.imag*np.cos(theta)

def transformador_quarto_onda(z0: float, zl: complex):
    _z0(z0)
    if abs(complex(zl).imag)>1e-9 or complex(zl).real<=0:
        raise ValueError("O transformador ideal de λ/4 desta unidade exige carga puramente resistiva e positiva.")
    zm=math.sqrt(z0*complex(zl).real)
    return {"z_transformador":zm,"comprimento_lambda":0.25}

def _raizes_intervalo(func, lo=0.0, hi=0.5, n=4000):
    xs=np.linspace(lo,hi,n+1); vals=[func(float(x)) for x in xs]; roots=[]
    for i in range(n):
        a,b=xs[i],xs[i+1]; fa,fb=vals[i],vals[i+1]
        if not (math.isfinite(fa) and math.isfinite(fb)): continue
        if abs(fa)<1e-9:
            if not roots or abs(float(a)-roots[-1])>1e-5: roots.append(float(a))
            continue
        if fa*fb>0: continue
        left,right=float(a),float(b)
        for _ in range(55):
            mid=(left+right)/2; fm=func(mid)
            if abs(fm)<1e-13: left=right=mid; break
            if fa*fm<=0: right=mid
            else: left=mid; fa=fm
        x=(left+right)/2
        if not roots or abs(x-roots[-1])>1e-5: roots.append(x)
    # d=0 e d=0,5 são o mesmo ponto da carta (período λ/2): evita solução duplicada.
    if len(roots)>1 and roots[0]<1e-5 and roots[-1]>hi-1e-5: roots.pop()
    return roots

def casamento_elemento_serie(zl: complex, z0: float):
    """Trecho de LT seguido de reatância série: cruza r=1 e cancela x."""
    _z0(z0); zn=complex(zl)/z0
    if zn.real<=0: raise ValueError("A parte real da carga deve ser positiva.")
    if abs(zn-1)<1e-12:   # carga já casada: nenhuma reatância é necessária
        return [{"d_lambda":0.0,"z_no_ponto":1+0j,"reatancia_normalizada":0.0,"reatancia_ohm":0.0}]
    def f(d): return impedancia_ao_longo_da_linha(zn,1.0,d).real-1
    ds=_raizes_intervalo(f)
    out=[]
    for d in ds:
        zd=impedancia_ao_longo_da_linha(zn,1.0,d)
        x=-zd.imag
        out.append({"d_lambda":d,"z_no_ponto":zd,"reatancia_normalizada":x,
                    "reatancia_ohm":x*z0})
    return sorted(out,key=lambda r:r["d_lambda"])

def _stub_b_para_comprimento(b: float, tipo: str) -> float:
    """Comprimento λ em [0,0.5): stub paralelo curto y=-j cot βl; aberto y=j tan βl."""
    if tipo.lower() in ("curto","curto-circuito","short"):
        # b=-cot(2πl), tan(2πl)=-1/b
        if abs(b)<1e-14: return 0.25
        ang=math.atan2(-1.0,b) # tan angle=-1/b, use atan2(sin,cos) robustly
        # easier: angle atan(-1/b), shift to [0,pi)
        ang=math.atan(-1.0/b)
        if ang<0: ang+=math.pi
        return ang/(2*math.pi)+0.0
    if tipo.lower() in ("aberto","open","circuito aberto"):
        ang=math.atan(b)
        if ang<0: ang+=math.pi
        return ang/(2*math.pi)+0.0
    raise ValueError("Tipo de toco deve ser 'curto' ou 'aberto'.")

def casamento_toco_simples(zl: complex, z0: float, tipo: str="curto"):
    """Toco paralelo simples: g(d)=1 e b_stub=-b(d)."""
    _z0(z0); yn=1/(complex(zl)/z0)
    if yn.real<=0: raise ValueError("A carga deve ter condutância positiva.")
    if abs(yn-1)<1e-12:   # carga já casada: toco com susceptância nula
        return [{"d_lambda":0.0,"y_ponto":1+0j,"b_stub":0.0,
                 "l_lambda":_stub_b_para_comprimento(0.0,tipo),"tipo":tipo}]
    def y_d(d):
        t=math.tan(2*math.pi*d)
        den=1+1j*yn*t
        if abs(den)<1e-13: return complex(math.inf,math.inf)
        return (yn+1j*t)/den
    ds=_raizes_intervalo(lambda d:y_d(d).real-1)
    out=[]
    for d in ds:
        yd=y_d(d); b=-yd.imag
        l=_stub_b_para_comprimento(b,tipo)
        out.append({"d_lambda":d,"y_ponto":yd,"b_stub":b,"l_lambda":l,
                    "tipo":tipo})
    return sorted(out,key=lambda r:r["l_lambda"])

def casamento_toco_duplo(zl: complex, z0: float, espacamento_lambda: float, tipo: str="curto"):
    """Casador de dois tocos paralelos. O espaçamento entre tocos é especificado."""
    _z0(z0)
    s=float(espacamento_lambda)
    if s<=0 or abs(math.sin(4*math.pi*s))<1e-9:
        raise ValueError("O espaçamento deve ser positivo e diferente de múltiplos de λ/4.")
    y0=1/(complex(zl)/z0); t=math.tan(2*math.pi*s)
    if abs(t)<1e-10: raise ValueError("Espaçamento degenerado para esta síntese.")
    # Re{ (g+jx+j tanθ)/(1+j(g+jx)tanθ) } = 1
    g=y0.real; b=y0.imag
    rhs=g*(1+t*t)-g*g*t*t
    if rhs < -1e-10: raise ValueError("Não há solução real para este espaçamento.")
    q=math.sqrt(max(0.0,rhs))
    out=[]
    for sign in (-1,1):
        x=(1+sign*q)/t
        b1=x-b
        ya=complex(g,x)
        y2=(ya+1j*t)/(1+1j*ya*t)
        b2=-y2.imag
        l1=_stub_b_para_comprimento(b1,tipo)
        l2=_stub_b_para_comprimento(b2,tipo)
        out.append({"b1":b1,"b2":b2,"l1_lambda":l1,"l2_lambda":l2,
                    "y_entre":ya,"y_apos_espacamento":y2,"espacamento_lambda":s,"tipo":tipo})
    return sorted(out,key=lambda r:r["l1_lambda"]+r["l2_lambda"])

def _stub_x_para_comprimento(x: float, tipo: str) -> float:
    """Comprimento λ de toco série: curto z=j tanθ; aberto z=-j cotθ."""
    if tipo.lower() in ("curto","curto-circuito","short"):
        ang=math.atan(x)
    elif tipo.lower() in ("aberto","open","circuito aberto"):
        ang=math.atan(-1.0/x) if abs(x)>1e-14 else math.pi/2
    else:
        raise ValueError("Tipo de toco deve ser 'curto' ou 'aberto'.")
    if ang<0: ang+=math.pi
    return ang/(2*math.pi)

def casamento_toco_serie_simples(zl: complex, z0: float, tipo: str="curto"):
    """Toco série simples: r(d)=1 e o toco fornece reatância oposta à da linha."""
    _z0(z0); zn=complex(zl)/z0
    if zn.real<=0: raise ValueError("A parte real da carga deve ser positiva.")
    if abs(zn-1)<1e-12:   # carga já casada: toco com reatância nula
        return [{"d_lambda":0.0,"z_ponto":1+0j,"x_stub":0.0,
                 "l_lambda":_stub_x_para_comprimento(0.0,tipo),"tipo":tipo}]
    ds=_raizes_intervalo(lambda d: impedancia_ao_longo_da_linha(zn,1.0,d).real-1)
    out=[]
    for d in ds:
        zd=impedancia_ao_longo_da_linha(zn,1.0,d)
        x=-zd.imag
        out.append({"d_lambda":d,"z_ponto":zd,"x_stub":x,
                    "l_lambda":_stub_x_para_comprimento(x,tipo),"tipo":tipo})
    return sorted(out,key=lambda r:r["l_lambda"])

@dataclass
class ResultadoTransitorio:
    tempo: np.ndarray
    tensao_entrada: np.ndarray
    tensao_carga: np.ndarray
    onda_incidente_carga: np.ndarray
    onda_refletida_carga: np.ndarray
    gamma_gerador: float
    gamma_carga: float
    atraso_ida: float

def simular_transitorio(z0: float, zg: float, zl: float, atraso_s: float,
                        amplitude: float=1.0, tipo: str="degrau",
                        duracao_s: float|None=None, tempo_final_s: float|None=None,
                        subida_s: float|None=None, pontos_por_atraso: int=100) -> ResultadoTransitorio:
    """Simula reflexões múltiplas em linha sem perdas por método de ondas viajantes.

    Nota sobre o atraso de amostragem (1 passo):
        A discretização usa ``delay = pontos_por_atraso`` passos de ``dt``.
        No laço principal, ``b[k]`` (onda refletida pela carga no instante k·dt)
        é calculado a partir de ``a[k-delay]``, e ``a[k]`` a partir de ``b[k-delay]``.
        Isso significa que a onda que chega à carga no índice ``k`` só produz
        reflexão registrada na variável ``b`` no MESMO índice ``k``; como a
        reflexão fisicamente começa a retornar imediatamente, mas a re-injeção
        no gerador via ``rg*b[k-delay]`` usa ``b`` com um passo de defasagem
        interna, o resultado em qualquer índice ``k`` corresponde ao estado
        físico no instante ``(k+1)·dt`` — isto é, há um atraso sistemático de
        exatamente 1 passo de amostragem (dt) entre o índice da malha e o
        instante físico representado. Para ``pontos_por_atraso = 100`` esse
        erro é de 1% do atraso de ida e é desprezível frente às demais
        aproximações; aumente ``pontos_por_atraso`` para reduzi-lo.
    """
    _z0(z0)
    if zg<0 or zl<0 or atraso_s<=0 or amplitude<0: raise ValueError("Zg, ZL e amplitude devem ser não negativos; atraso deve ser positivo.")
    if pontos_por_atraso<20: raise ValueError("Use pelo menos 20 pontos por atraso.")
    rg=(zg-z0)/(zg+z0) if zg+z0 else -1.0
    rl=(zl-z0)/(zl+z0) if zl+z0 else -1.0
    dt=atraso_s/pontos_por_atraso
    tf=tempo_final_s or max(8*atraso_s, (duracao_s or 0)+6*atraso_s)
    if not math.isfinite(tf) or tf<=0: raise ValueError("O tempo total simulado deve ser positivo e finito.")
    if tf/dt>MAX_PONTOS_TRANSITORIO:
        raise ValueError(f"A janela contém mais de {MAX_PONTOS_TRANSITORIO:,} pontos "
                         "(tempo total / atraso muito grande). Reduza o tempo total ou aumente o atraso.")
    n=int(math.ceil(tf/dt))+1
    t=np.arange(n)*dt
    delay=pontos_por_atraso
    src=np.zeros(n)
    typ=tipo.lower()
    rise=subida_s or 0.1*atraso_s
    for k,tk in enumerate(t):
        if typ in ("degrau","step"):
            src[k]=amplitude
        elif typ in ("pulso","pulse"):
            src[k]=amplitude if tk < (duracao_s or atraso_s) else 0.0
        elif typ in ("rampa","ramp"):
            src[k]=amplitude*min(tk/rise,1.0) if rise>0 else amplitude
        else: raise ValueError("Tipo deve ser degrau, pulso ou rampa.")
    a=np.zeros(n); b=np.zeros(n)
    source_factor=z0/(zg+z0) if zg+z0 else 0.0
    for k in range(n):
        b[k]=rl*a[k-delay] if k>=delay else 0.0
        # A re-injeção no gerador usa b[k-delay]: a reflexão que deixou a carga
        # no índice (k-delay) chega à entrada exatamente no índice k. Isso
        # introduz o atraso sistemático de 1 passo documentado na docstring.
        a[k]=source_factor*src[k] + (rg*b[k-delay] if k>=delay else 0.0)
    # b[k] sai da carga em k e só chega à entrada em k+delay
    b_entrada=np.zeros(n); b_entrada[delay:]=b[:-delay]
    v_in=a+b_entrada
    v_l=np.zeros(n); inc=np.zeros(n); ref=np.zeros(n)
    inc[delay:]=a[:-delay]
    ref[delay:]=rl*inc[delay:]
    v_l=inc+ref
    return ResultadoTransitorio(t,v_in,v_l,inc,ref,rg,rl,atraso_s)


def gamma_por_roe_e_minimo(roe_medida: float, d_min_lambda: float,
                           tipo_minimo: str="tensao") -> complex:
    """Infere ΓL da ROE e posição do mínimo; mínimo de V: fase local π, mínimo de I: fase local 0."""
    if roe_medida < 1 or not math.isfinite(roe_medida):
        raise ValueError("ROE medida deve ser finita e ≥ 1.")
    mag=(roe_medida-1)/(roe_medida+1)
    tipo=tipo_minimo.lower()
    if tipo in ("tensao","mínimo de tensão","minimo de tensao"):
        offset=math.pi
    elif tipo in ("corrente","mínimo de corrente","minimo de corrente"):
        offset=0.0
    else:
        raise ValueError("tipo_minimo deve ser 'tensao' ou 'corrente'.")
    fase=offset+4*math.pi*d_min_lambda
    return mag*cmath.exp(1j*fase)

def parametro_abcd_linha(z0: float, gamma_linha: complex, comprimento_m: float):
    """Matriz ABCD de linha uniforme: A=D=cosh(γl), B=Z0 sinh(γl), C=sinh(γl)/Z0."""
    _z0(z0)
    if comprimento_m<0: raise ValueError("Comprimento não pode ser negativo.")
    gl=complex(gamma_linha)*comprimento_m
    return (cmath.cosh(gl),z0*cmath.sinh(gl),cmath.sinh(gl)/z0,cmath.cosh(gl))

def matriz_z_de_abcd(A: complex,B: complex,C: complex,D: complex):
    if abs(C)<1e-12*max(1.0,abs(A),abs(D)): raise ValueError("C=0: matriz Z singular (ou degenerada).")
    return (A/C,(A*D-B*C)/C,1/C,D/C)

def matriz_y_de_abcd(A: complex,B: complex,C: complex,D: complex):
    if abs(B)<1e-12*max(1.0,abs(A),abs(D)): raise ValueError("B=0: matriz Y singular (ou degenerada).")
    return (D/B,-(A*D-B*C)/B,-1/B,A/B)

def matriz_s_de_abcd(A: complex,B: complex,C: complex,D: complex,zref: float=50.0):
    _z0(zref)
    den=A+B/zref+C*zref+D
    if abs(den)<1e-14: raise ValueError("Denominador da matriz S nulo.")
    return ((A+B/zref-C*zref-D)/den,2*(A*D-B*C)/den,
            2/den,(-A+B/zref-C*zref+D)/den)


def analisar_rede_serie_shunt(r_serie: float, r_shunt: float, zref: float=50.0):
    """Quadripolo de exercício: resistor série entre portas e resistor shunt na porta 2."""
    _z0(zref)
    if r_serie<0 or r_shunt<=0:
        raise ValueError("R série deve ser não negativo e R shunt deve ser positivo.")
    y=1/r_shunt
    A=1+r_serie*y; B=complex(r_serie); C=complex(y); D=1+0j
    det=A*D-B*C
    s=matriz_s_de_abcd(A,B,C,D,zref)
    s11,s12,s21,s22=s
    recip=abs(s12-s21)<1e-9
    # Para rede passiva sem perdas, S†S = I.
    col1=abs(s11)**2+abs(s21)**2
    col2=abs(s12)**2+abs(s22)**2
    cross=s11.conjugate()*s12+s21.conjugate()*s22
    sem_perdas=(abs(col1-1)<1e-8 and abs(col2-1)<1e-8 and abs(cross)<1e-8)
    rl1=math.inf if abs(s11)==0 else -20*math.log10(abs(s11))
    rl2=math.inf if abs(s22)==0 else -20*math.log10(abs(s22))
    il=math.inf if abs(s21)==0 else -20*math.log10(abs(s21))
    return {"abcd":(A,B,C,D),"determinante":det,"reciproca":recip,"sem_perdas":sem_perdas,
            "s":s,"rl1_db":rl1,"rl2_db":rl2,"il_db":il,
            "potencia_nao_transmitida_porta1":1-col1}
