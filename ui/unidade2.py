"""Interface das nove frentes da Unidade 2."""
from __future__ import annotations
import math
import customtkinter as ctk
from core import unidade2_calculos as u2
from ui.unidade2_frame import CartaSmithInterativa
from ui.componentes import (
    FUNDO,CARD,CARD_CLARO,DESTAQUE,TEXTO,TEXTO_SUAVE,
    Campo,CalculadoraBase,fmt,fmt_c,fmt_u,
)

class SmithBase(CalculadoraBase):
    pass

class IntroducaoSmith(SmithBase):
    def __init__(self,m):
        super().__init__(m,"1 · Introdução à Carta de Smith",
          "",
          [Campo("zl","Impedância da carga ZL","Ω","complexo","50+j50"),
           Campo("z0","Impedância característica Z0","Ω","real","50")],
          {"zl":"50+j50","z0":"50"})
    def executar(self,v):
        r=u2.parametros_smith(self.complexo(v,"zl"),self.real(v,"z0"))
        return [("1. Normalização", [("zL = ZL/Z0",fmt_c(r["z_normalizada"])),
           ("ΓL = (ZL−Z0)/(ZL+Z0)",fmt_c(r["gamma_l"]))]),
          ("2. Leitura da carta", [("|ΓL|",fmt(r["modulo_gamma"])),
           ("Ângulo de ΓL",fmt_u(r["fase_gamma_graus"],"°")),
           ("ROE / COE",fmt(r["roe"])),("Perda de retorno",fmt_u(r["perda_retorno_db"],"dB"))])]

class UsoMedicoes(SmithBase):
    def __init__(self,m):
        super().__init__(m,"2 · Obtenção, utilização e medições",
          "",
          [Campo("roe","ROE medida","—","real","3"),
           Campo("delta","Separação entre mínimos sucessivos Δl","m","real","0.40"),
           Campo("d","Distância da carga ao mínimo dmin","m","real","0.12"),
           Campo("tipo_minimo","Grandeza medida","","opcoes","",("Mínimo de corrente","Mínimo de tensão")),
           Campo("z0","Impedância característica Z0","Ω","real","50")],
           {"roe":"3","delta":"0.40","d":"0.12","tipo_minimo":"Mínimo de corrente","z0":"50"})
    def executar(self,v):
        roe=self.real(v,"roe"); d=self.real(v,"d"); delta=self.real(v,"delta"); z0=self.real(v,"z0")
        if delta<=0 or d<0: raise ValueError("Δl deve ser positivo e dmin não pode ser negativo.")
        lam=2*delta
        tipo="corrente" if self.opcao(v,"tipo_minimo")=="Mínimo de corrente" else "tensao"
        g=u2.gamma_por_roe_e_minimo(roe,d/lam,tipo)
        zl=u2.impedancia_de_gamma(g,z0)
        self._gamma_medido=g
        return [("1. Medição", [("|Γ| = (ROE−1)/(ROE+1)",fmt(abs(g))),
           ("Fase inferida",fmt_u(math.degrees(math.atan2(g.imag,g.real)),"°")),
           ("ΓL",fmt_c(g))]),
          ("2. Impedância obtida", [("ZL = Z0(1+Γ)/(1−Γ)",fmt_c(zl)),
           ("Separação Δl entre mínimos",fmt_u(delta,"m")),
           ("Comprimento de onda λ=2Δl",fmt_u(lam,"m")),
           ("Grandeza do mínimo",self.opcao(v,"tipo_minimo")),
          ("Convenção", "dmin contado a partir da carga em direção ao gerador")])]
class CartaComputacional(SmithBase):
    def __init__(self,m):
        super().__init__(m,"3 · Implementação computacional da Carta de Smith",
          "",
          [Campo("zl","Impedância da carga ZL","Ω","complexo","30+j60"),
           Campo("z0","Impedância característica Z0","Ω","real","50"),
           Campo("d","Distância da carga d","λ","real","0.10")],
          {"zl":"30+j60","z0":"50","d":"0.10"})
    def executar(self,v):
        r=u2.parametros_smith(self.complexo(v,"zl"),self.real(v,"z0"),self.real(v,"d"))
        return [("1. Carga", [("zL normalizada",fmt_c(r["z_normalizada"])),
          ("ΓL",fmt_c(r["gamma_l"])),("|ΓL|",fmt(r["modulo_gamma"])),
          ("Fase de ΓL",fmt_u(r["fase_gamma_graus"],"°"))]),
          ("2. Rotação em direção ao gerador", [("d",fmt_u(self.real(v,"d"),"λ")),
          ("Γ(d)=ΓL·e^(−j4πd/λ)",fmt_c(r["gamma_d"])),
          ("z(d)",fmt_c(r["z_in_normalizada"])),
          ("Z(d)",fmt_c(r["z_in"])+" Ω"),("ROE",fmt(r["roe"]))])]
class QuartoOnda(SmithBase):
    def __init__(self,m):
        super().__init__(m,"4 · Transformador de quarto de onda",
          "",
          [Campo("zl","Resistência da carga ZL","Ω","real","170"),
           Campo("z0","Impedância da linha principal Z0","Ω","real","50"),
           Campo("f","Frequência (opcional)","Hz","real","1e9"),
           Campo("vp","Velocidade de propagação (opcional)","m/s","real","2e8")],
          {"zl":"170","z0":"50","f":"1e9","vp":"2e8"})
    def executar(self,v):
        r=u2.transformador_quarto_onda(self.real(v,"z0"),complex(self.real(v,"zl")))
        linhas=[("Z0 principal",fmt_u(self.real(v,"z0"),"Ω")),
          ("ZL",fmt_u(self.real(v,"zl"),"Ω")),
          ("Zm = √(Z0·ZL)",fmt_u(r["z_transformador"],"Ω")),
          ("Comprimento elétrico", "λg/4 = 0,25 λg")]
        f_txt=v.get("f","").strip(); vp_txt=v.get("vp","").strip()
        if f_txt or vp_txt:   # campos opcionais: ambos ou nenhum
            if not (f_txt and vp_txt):
                raise ValueError("Para obter o comprimento físico preencha f e vp; ou deixe os dois vazios.")
            f=self.real(v,"f"); vp=self.real(v,"vp")
            if f<=0 or vp<=0: raise ValueError("f e vp devem ser positivos.")
            lam=vp/f
            linhas+=[("λg = vp/f",fmt_u(lam,"m")),("Comprimento físico",fmt_u(lam/4,"m"))]
        return [("Projeto do transformador", linhas)]
class CasamentoSerie(SmithBase):
    def __init__(self,m):
        super().__init__(m,"5 · Casamento com elemento reativo em série",
          "",
          [Campo("zl","Impedância de carga ZL","Ω","complexo","35-j50"),
           Campo("z0","Impedância característica Z0","Ω","real","100"),
           Campo("f","Frequência","Hz","real","1e9")],
          {"zl":"35-j50","z0":"100","f":"1e9"})
    def executar(self,v):
        zl=self.complexo(v,"zl"); z0=self.real(v,"z0"); f=self.real(v,"f")
        if f<=0: raise ValueError("A frequência deve ser positiva.")
        sols=u2.casamento_elemento_serie(zl,z0)
        if not sols: raise ValueError("Não foram encontrados pontos reais com r=1 para esta carga.")
        linhas=[]
        for i,s in enumerate(sols,1):
            X=s["reatancia_ohm"]; comp=("capacitor" if X<0 else "indutor")
            w=2*math.pi*f
            if abs(X)<1e-12: texto_comp="nenhum (reatância nula)"
            elif X<0: texto_comp=f"{comp}; "+fmt_u(1/(w*abs(X)),"F")   # C = 1/(ω|X|)
            else: texto_comp=f"{comp}; "+fmt_u(X/w,"H")                # L = X/ω
            linhas.extend([(f"Solução {i}: distância d",fmt_u(s["d_lambda"],"λ")),
              ("Impedância normalizada no ponto",fmt_c(s["z_no_ponto"])),
              ("Reatância série necessária",fmt_u(X,"Ω")),
              ("Componente ideal",texto_comp)])
        return [("Soluções de casamento",linhas)]
class CasadoresAvancados(SmithBase):
    def __init__(self,m):
        super().__init__(m,"6–7 · Casamento por admitância e tocos",
          "",
          [Campo("modo","Configuração","","opcoes","",("Toco paralelo simples","Toco em série simples","Toco paralelo duplo")),
           Campo("tipo","Extremidade do toco","","opcoes","",("curto","aberto")),
           Campo("zl","Impedância de carga ZL","Ω","complexo","200+j160"),
           Campo("z0","Impedância característica Z0","Ω","real","100"),
           Campo("s","Espaçamento entre tocos (duplo)","λ","real","0.125")],
          {"modo":"Toco paralelo simples","tipo":"curto","zl":"200+j160","z0":"100","s":"0.125"})
    def executar(self,v):
        zl=self.complexo(v,"zl"); z0=self.real(v,"z0"); tipo=self.opcao(v,"tipo")
        modo=self.opcao(v,"modo")
        if modo=="Toco paralelo simples":
            sols=u2.casamento_toco_simples(zl,z0,tipo)
            if not sols: raise ValueError("Não foi encontrada interseção g=1.")
            linhas=[]
            for i,r in enumerate(sols,1):
                linhas.extend([(f"Solução {i} — distância d",fmt_u(r["d_lambda"],"λ")),
                  ("Admitância normalizada no ponto",fmt_c(r["y_ponto"])),
                  ("Susceptância do toco",fmt(r["b_stub"])+" (normalizada)"),
                  ("Comprimento do toco ℓ",fmt_u(r["l_lambda"],"λ"))])
            return [("Casamento com toco paralelo simples",linhas)]
        if modo=="Toco em série simples":
            sols=u2.casamento_toco_serie_simples(zl,z0,tipo)
            if not sols: raise ValueError("Não foi encontrada interseção r=1.")
            linhas=[]
            for i,r in enumerate(sols,1):
                linhas.extend([(f"Solução {i} — distância d",fmt_u(r["d_lambda"],"λ")),
                  ("Impedância normalizada no ponto",fmt_c(r["z_ponto"])),
                  ("Reatância do toco",fmt(r["x_stub"])+" (normalizada)"),
                  ("Comprimento do toco ℓ",fmt_u(r["l_lambda"],"λ"))])
            return [("Casamento com toco em série",linhas)]
        s=self.real(v,"s")
        sols=u2.casamento_toco_duplo(zl,z0,s,tipo)
        linhas=[]
        for i,r in enumerate(sols,1):
            linhas.extend([(f"Solução {i} — b1",fmt(r["b1"])),("Comprimento ℓ1",fmt_u(r["l1_lambda"],"λ")),
              ("Comprimento ℓ2",fmt_u(r["l2_lambda"],"λ")),("b2",fmt(r["b2"])),
              ("Admitância após espaçamento",fmt_c(r["y_apos_espacamento"]))])
        return [("Casamento com toco paralelo duplo",linhas)]
class CasamentoAdmitancia(SmithBase):
    def __init__(self,m):
        super().__init__(m,"6 · Casamento com admitâncias em paralelo",
          "",
          [Campo("tipo","Extremidade do toco","","opcoes","",("curto","aberto")),
           Campo("zl","Impedância de carga ZL","Ω","complexo","150+j100"),
           Campo("z0","Impedância característica Z0","Ω","real","50")],
          {"tipo":"curto","zl":"150+j100","z0":"50"})
    def executar(self,v):
        tipo=self.opcao(v,"tipo"); zl=self.complexo(v,"zl"); z0=self.real(v,"z0")
        sols=u2.casamento_toco_simples(zl,z0,tipo)
        if not sols: raise ValueError("Não foi encontrada interseção g=1.")
        linhas=[]
        for i,s in enumerate(sols,1):
            linhas.extend([(f"Solução {i} — distância d",fmt_u(s["d_lambda"],"λ")),
              ("Admitância normalizada no ponto",fmt_c(s["y_ponto"])),
              ("Susceptância do toco",fmt(s["b_stub"])+" (normalizada)"),
              ("Comprimento do toco ℓ",fmt_u(s["l_lambda"],"λ"))])
        return [("Casamento com toco paralelo simples",linhas)]
class Transitorios(CalculadoraBase):
    def __init__(self,m):
        super().__init__(m,"8 · Transitórios em linhas de transmissão",
          "",
          [Campo("z0","Z0 da linha","Ω","real","50"),
           Campo("zg","Impedância interna da fonte Zg","Ω","real","50"),
           Campo("zl","Impedância de carga ZL","Ω","real","100"),
           Campo("tau","Atraso de propagação de ida","s","real","1e-6"),
           Campo("amp","Amplitude da fonte","V","real","1"),
           Campo("tipo","Forma de onda","","opcoes","",("degrau","pulso","rampa")),
           Campo("dur","Duração do pulso (ou janela)","s","real","2e-6"),
           Campo("rise","Tempo de subida da rampa","s","real","1e-6"),
           Campo("tf","Tempo total simulado","s","real","8e-6")],
          {"z0":"50","zg":"50","zl":"100","tau":"1e-6","amp":"1","tipo":"degrau",
           "dur":"2e-6","rise":"1e-6","tf":"8e-6"},True)
    def executar(self,v):
        r=u2.simular_transitorio(self.real(v,"z0"),self.real(v,"zg"),self.real(v,"zl"),
          self.real(v,"tau"),self.real(v,"amp"),self.opcao(v,"tipo"),
          self.real(v,"dur"),self.real(v,"tf"),self.real(v,"rise"))
        self._transitorio=r
        return [("Coeficientes de reflexão", [("ΓG",fmt(r.gamma_gerador)),("ΓL",fmt(r.gamma_carga)),
          ("Atraso de ida",fmt_u(r.atraso_ida,"s")),("Atraso de ida e volta",fmt_u(2*r.atraso_ida,"s"))]),
          ("Valores finais", [("Tensão na carga (último instante)",fmt_u(float(r.tensao_carga[-1]),"V")),
          ("Tensão na entrada (último instante)",fmt_u(float(r.tensao_entrada[-1]),"V")),
          ("Observação","A simulação inclui reflexões sucessivas entre carga e gerador.")])]
    def desenhar(self,v):
        if not hasattr(self,"_transitorio"): return
        r=self._transitorio; self.figura.clear(); ax=self.figura.add_subplot(111)
        self.estilizar_eixo(ax,"Resposta transitória","Tensão (V)")
        ax.plot(r.tempo,r.tensao_entrada,label="Entrada")
        ax.plot(r.tempo,r.tensao_carga,label="Carga")
        ax.set_xlabel("Tempo (s)",color=TEXTO_SUAVE); ax.legend(facecolor=CARD,labelcolor=TEXTO)
        self.figura.tight_layout(); self.redesenhar_canvas()

class RevisaoUnidade2(SmithBase):
    def __init__(self,m):
        super().__init__(m,"9 · Implementações computacionais e revisão geral",
          "",
          [Campo("zl","Impedância da carga ZL","Ω","complexo","50+j25"),
           Campo("z0","Impedância característica Z0","Ω","real","50"),
           Campo("d","Comprimento elétrico d","λ","real","0.125"),
           Campo("alpha","Atenuação α","Np/m","real","0"),
           Campo("beta","Constante de fase β","rad/m","real","10"),
           Campo("l","Comprimento físico l","m","real","0.1")],
          {"zl":"50+j25","z0":"50","d":"0.125","alpha":"0","beta":"10","l":"0.1"})
    def executar(self,v):
        zl=self.complexo(v,"zl"); z0=self.real(v,"z0"); d=self.real(v,"d")
        r=u2.parametros_smith(zl,z0,d)
        A,B,C,D=u2.parametro_abcd_linha(z0,complex(self.real(v,"alpha"),self.real(v,"beta")),self.real(v,"l"))
        def bloco(titulo,funcao,nomes,unidade=""):
            """Uma matriz indefinida (ex.: C=0 em l=0) não impede as demais de aparecerem."""
            try:
                vals=funcao()
            except ValueError as erro:
                return (titulo,[("Indefinida",str(erro))])
            return (titulo,[(k,fmt_c(x)+unidade) for k,x in zip(nomes,vals)])
        return [("Linha sem perdas (Γ, ROE e Zin; α não entra nestes três)", [("ΓL",fmt_c(r["gamma_l"])),
          ("ROE",fmt(r["roe"])),("Zin no plano d",fmt_c(r["z_in"])),
          ("Perda de retorno",fmt_u(r["perda_retorno_db"],"dB"))]),
          ("Matriz de transmissão ABCD (com α, β e l informados)",[(k,fmt_c(x)) for k,x in zip(("A","B (Ω)","C (S)","D"),(A,B,C,D))]),
          bloco("Parâmetros Z",lambda:u2.matriz_z_de_abcd(A,B,C,D),("Z11","Z12","Z21","Z22")," Ω"),
          bloco("Parâmetros Y",lambda:u2.matriz_y_de_abcd(A,B,C,D),("Y11","Y12","Y21","Y22")," S"),
          bloco("Parâmetros S (referência Z0)",lambda:u2.matriz_s_de_abcd(A,B,C,D,z0),("S11","S12","S21","S22"))]
TOPICOS_UNIDADE_2: tuple[tuple[str,type],...] = (
 ("1 · Introdução à Carta de Smith",IntroducaoSmith),
 ("2 · Obtenção, utilização e medições",UsoMedicoes),
 ("3 · Implementação computacional da carta",CartaComputacional),
 ("4 · Transformador de quarto de onda",QuartoOnda),
 ("5 · Casamento com impedâncias em série",CasamentoSerie),
 ("6 · Casamento com admitâncias em paralelo",CasamentoAdmitancia),
 ("7 · Tocos simples e duplos",CasadoresAvancados),
 ("8 · Transitórios: pulso, degrau e rampa",Transitorios),
 ("9 · Implementação e revisão geral",RevisaoUnidade2),
 ("10 · Carta de Smith interativa",CartaSmithInterativa),
)

class Unidade2Frame(ctk.CTkFrame):
    """Menu lateral e calculadoras da Unidade 2."""
    def __init__(self,master):
        super().__init__(master,fg_color=FUNDO)
        self.grid_columnconfigure(1,weight=1); self.grid_rowconfigure(0,weight=1)
        menu=ctk.CTkScrollableFrame(self,fg_color=CARD,corner_radius=14,width=265)
        menu.grid(row=0,column=0,sticky="nsw",padx=(12,6),pady=12)
        ctk.CTkLabel(menu,text="Tópicos da Carta de Smith",text_color=TEXTO_SUAVE,
          font=("Segoe UI",12,"bold")).pack(anchor="w",padx=10,pady=(8,6))
        self._conteudo=ctk.CTkFrame(self,fg_color="transparent")
        self._conteudo.grid(row=0,column=1,sticky="nsew",padx=(6,12),pady=12)
        self._conteudo.grid_rowconfigure(0,weight=1); self._conteudo.grid_columnconfigure(0,weight=1)
        self._classes = dict(TOPICOS_UNIDADE_2)
        self._telas = {}
        self._botoes = {}
        for rotulo, _classe in TOPICOS_UNIDADE_2:
            b=ctk.CTkButton(menu,text=rotulo,anchor="w",height=42,fg_color="transparent",
              hover_color=CARD_CLARO,text_color=TEXTO,command=lambda r=rotulo:self.selecionar(r))
            b.pack(fill="x",padx=7,pady=2)
            self._botoes[rotulo]=b
        self.selecionar(TOPICOS_UNIDADE_2[0][0])
    def selecionar(self,rotulo):
        if rotulo not in self._classes:
            raise KeyError(f"Tópico desconhecido: {rotulo}")
        tela = self._telas.get(rotulo)
        if tela is None:
            tela = self._classes[rotulo](self._conteudo)
            tela.grid(row=0,column=0,sticky="nsew")
            self._telas[rotulo] = tela
        for nome,b in self._botoes.items():
            b.configure(fg_color=DESTAQUE if nome==rotulo else "transparent",
                        text_color="#0B0F16" if nome==rotulo else TEXTO)
        tela.tkraise()
