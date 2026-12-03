# Linhas de Transmissão e Ondas — Calculadora & Simulador

Aplicativo desktop em Python para os problemas da disciplina **Linhas de Transmissão e Ondas (UFRN - DEE)**.

Estado atual: Home, **Unidade 1** (9 tópicos), **Unidade 2** (Carta de Smith, casamento, transitórios,
parâmetros lineares e Carta interativa), **Unidade 3** (guias retangulares, cavidades e fibras) e suíte de testes.

## Estrutura

```
.
├── main.py                      # ponto de entrada
├── requirements.txt             # dependências de execução
├── requirements-dev.txt         # + pytest, para os testes
├── core/                        # matemática pura (sem interface)
│   ├── utils_complexos.py       # parser/formatadores de complexos e conversões de unidades
│   ├── unidade1_calculos.py     # uma função pura por fórmula física
│   ├── unidade2_calculos.py     # Carta de Smith, casamento, transitórios, ABCD/Z/Y/S
│   ├── smith_chart.py           # geometria e soluções da Carta de Smith interativa
│   └── unidade3_calculos.py     # guias, cavidades e fibras
├── ui/                          # apenas apresentação
│   ├── app.py                   # janela, barra superior e Home
│   ├── componentes.py           # campos, painel de saída, CalculadoraBase, cards
│   ├── unidade1.py · unidade2.py · unidade2_frame.py · unidade3_frame.py
└── tests/                       # test_unidade1/2/3.py, test_interface.py e test_correcoes.py
```

## Instalação e execução no Windows (PowerShell)

Requer Python 3.10+ com `tkinter` (no Windows já vem incluso). Após extrair o projeto,
execute os comandos abaixo no PowerShell, um de cada vez, a partir da pasta que contém
`main.py` e `requirements.txt`.

Se necessário, navegue até essa pasta (ajuste o caminho para onde você extraiu o ZIP):

```powershell
cd C:\caminho\para\a\pasta\do\projeto
```

Crie o ambiente virtual e ative-o:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação por causa da política de execução, permita scripts locais
para o usuário atual e tente ativar novamente:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\.venv\Scripts\Activate.ps1
```

Instale as dependências no ambiente ativo e inicie a interface:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Quando o ambiente estiver ativo, o prompt do PowerShell mostrará `(.venv)`.

### Execução sem ambiente virtual

Como alternativa, ainda dentro da pasta do projeto, instale as dependências no Python global
e inicie o aplicativo:

```powershell
python -m pip install -r requirements.txt
python main.py
```

## Testes

Com o ambiente virtual ativo, execute os testes automatizados:

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -v
```

O comando também pode ser executado com `python -m pytest -v`. Em Linux sem tela, use um
servidor virtual para os testes de interface:

```bash
xvfb-run -a python -m unittest discover -v
```

## Convenções

* `d` é medido a partir da **carga** (d = 0 na carga, d = l no gerador); `z` a partir do **gerador** (z = l − d).
* Fasores em amplitude de pico, salvo quando indicado como RMS.
* Impedâncias aceitas como `50-j25`, `50-25j`, `50+j50`, `j50` ou polar `55.9<-26.57` (ângulo em graus).
* Para l/λ e α·l no circuito completo: γl = αl + j·2π·(l/λ).

## Limitações conhecidas

* Os extremos de |V| e |I| da aba de ROE usam as fórmulas de linha sem perdas. Para linhas com perdas
  o gráfico (tópico 9) mostra os valores numéricos reais.
* A potência incidente usa Re{Y₀}. Isso coincide com |V₀⁺|²/(2Z₀) quando Z₀ é real.
* Os limiares de classificação do meio (tan δ < 0,01 = baixas perdas; tan δ ≥ 10 = bom condutor) são uma convenção
  do projeto e podem ser ajustados em `classificar_meio`.
* A Unidade 3 não tem uma aba de guia circular; o núcleo calcula frequências de corte e campos circulares,
  mas não oferece interface nem calcula perdas condutoras nas paredes circulares.
* A tela de fibras apresenta o orçamento simplificado, considerando apenas a atenuação da fibra (α·L);
  não exibe perdas em conectores/emendas, margem de sensibilidade ou gráfico.
* Guias retangulares calculam perdas condutoras e dielétricas para o modo TE/TM selecionado, desde que
  esteja propagando. A conversão potência ↔ E0 do núcleo continua específica ao TE10, mas não é exibida
  na interface.
* As telas e as figuras Matplotlib são criadas sob demanda; os gráficos, quando disponíveis, só são
  criados após o primeiro cálculo válido. A tela de guias retangulares não exibe mais os gráficos de campo
  TE10.


## Unidade 2 — Carta de Smith, casamento e transitórios

A Unidade 2 está organizada em `core/unidade2_calculos.py` (matemática) e
`ui/unidade2.py` (interface). Inclui:

1. Introdução à Carta de Smith: normalização, Γ, fase, módulo, ROE e perda de retorno.
2. Medições: obtenção de Γ a partir da ROE e da posição do mínimo de tensão.
3. Carta computacional: grade de resistência/reatância, ponto da carga e rotação ao gerador.
4. Transformador de quarto de onda para cargas puramente resistivas.
5. Casamento com reatância série, usando interseções com r=1.
6. Casamento por admitância e toco paralelo simples (curto/aberto).
7. Tocos em série simples e toco paralelo duplo com espaçamento especificado.
8. Transitórios de degrau, pulso e rampa com reflexões sucessivas em linha sem perdas.
9. Revisão integrada com matrizes ABCD, Z, Y e S de uma linha uniforme e quadripolo resistivo dos exercícios 11–13.
10. **Carta de Smith interativa** (`core/smith_chart.py` + `ui/unidade2_frame.py`): grade vetorial,
   controles de Z0/RL/XL/f/v/d, tooltip ao passar o mouse (clique fixa o ponto, botão direito remove),
   trajetória da carga ao longo da linha e casamento por toco simples (paralelo/série, curto/aberto) com
   as duas soluções desenhadas e animadas sobre a carta. Atualizações de pontos e animações usam blitting
   para evitar redesenhar a grade inteira a cada quadro.

**Convenções:** linha sem perdas para os métodos da Carta de Smith; d é medido da
carga para o gerador; distâncias de casamento são expressas em comprimentos de onda.
O transformador λ/4 pressupõe carga resistiva. O casador de toco duplo recebe como
entrada a separação física entre os dois tocos. A simulação transitória usa o modelo
de ondas viajantes com atraso de ida e reflexões nos dois terminais.

Os resultados computacionais da carta são valores exatos do modelo matemático, não
leituras manuais aproximadas de uma carta impressa. Para transientes, a versão atual
considera linha sem perdas e parâmetros reais Z0, Zg e ZL.

**Observação sobre o material recebido:** os PDFs enviados detalham a Carta de Smith,
casamento por quarto de onda, toco paralelo e toco em série, além de parâmetros lineares.
Não foi localizado um conjunto específico de slides sobre resposta transitória nem uma
derivação de toco duplo; esses dois recursos foram incluídos com o modelo padrão de ondas
viajantes/reflexões e a síntese analítica de dois tocos, respectivamente. Devem ser
conferidos com a convenção adotada pelo professor antes de serem usados como resposta oficial.
