# Relatório de validação — Linhas de Transmissão e Ondas

## Escopo e critérios

Foram conferidas as 13 questões da Lista de Exercícios 2 (as questões 1–4
também aparecem em Semana09), as 10 questões da Lista 3, as 8 questões das
duas avaliações em imagem e os quatro itens de “Trabalho Para Implementar”
em `LT-ParametrosLineares.pdf`. Também foram reproduzidos exemplos
representativos dos slides de Carta de Smith, guias e fibras.

“Interface” significa que a operação pode ser selecionada e calculada na GUI.
“Parcial” significa que o núcleo matemático permite parte do cálculo, mas a
tela não oferece o fluxo completo; “manual” indica inversão ou hipótese
necessária que o aplicativo não calcula automaticamente. Comprimentos
normalizados são dados em λ quando o enunciado não fornece velocidade de fase.
Valores foram arredondados para facilitar a leitura.

Os slides de aula contêm exemplos explicativos, não uma lista única e
enumerada. Foram testados exemplos representativos deles, mas não se afirma
que cada exemplo intermediário de cada slide tenha sido transcrito e
recalculado.

## Unidade 1 — Linhas de transmissão

Os nove tópicos da Unidade 1 foram exercitados pela suíte automatizada e pela
interface: propagação em meios, parâmetros distribuídos, cabos coaxiais e
bifilares, fasores, linha sem perdas/condição de distorção mínima, potência e reflexão, circuito
completo, ondas estacionárias e recuperação inversa da carga. A suíte cobre,
entre outros casos adicionais, espaço livre a 1 GHz, dielétrico εr=4, cobre a
60 Hz, coaxial com εr=2,25, linha com perdas e recuperação de carga por
medições.

Não há uma questão numerada da Unidade 1 nas listas principais enviadas.
Questões de orçamento óptico das avaliações são da Unidade 3 e são anotadas
adiante.

## Unidade 2 — Carta de Smith, casamento e parâmetros lineares

### Lista de Exercícios 2 e Semana09

| Questão | Resultado conferido | Interface |
|---|---|---|
| 1 | Para Z0=50 Ω: ZL=200 Ω → z=4, Γ=0,6, ROE=4; ZL=−j25 Ω → z=−j0,5, Γ=−0,6−j0,8, ROE=∞; ZL=50+j50 Ω → z=1+j, Γ=0,2+j0,4, ROE=2,618; ZL=25−j200 Ω → z=0,5−j4, Γ≈0,8356−j0,4384, ROE≈34,471. | Sim, posições e parâmetros numéricos. |
| 2 | ZL=50−j25 Ω, Z0=50 Ω, l=λ/8: ΓL≈0,05882−j0,23529; ROE≈1,6404; Zin≈30,769−j3,846 Ω. | Sim. |
| 3 | ZL=15+j67 Ω, Z0=75 Ω, l=0,690λ: ΓL≈−0,07236+j0,79832; ROE≈9,080; Zin≈60,371−j179,839 Ω; primeiro máximo a ≈0,05781λ da entrada. | Sim. |
| 4 | Zin=12+j42 Ω, Z0=100 Ω, l=1,162λ: carga recuperada ZL≈15,201−j69,669 Ω. | Sim, pelo cálculo inverso. |
| 5 | ZL=35−j50 Ω, Z0=100 Ω, f=1 GHz: capacitor em série, d≈0,25363λ e Xc≈−138,616 Ω (C≈1,148 pF); indutor, d≈0,40718λ e XL≈+138,616 Ω (L≈22,061 nH). O enunciado não informa velocidade de fase para converter d em metros. | Sim, em λ e reatância; componentes convertidos pela frequência dada. |
| 6 | Para ZL=170 Ω e Z0=50 Ω, transformador λ/4: Zt≈92,195 Ω. Toco paralelo em curto: solução de menor toco d≈0,17091λ, ℓ≈0,10426λ; há também d≈0,32909λ, ℓ≈0,39574λ. | Sim. |
| 7 | ZL=200+j160 Ω, Z0=100 Ω, toco paralelo curto: menor ℓ, d≈0,21337λ e ℓ≈0,10237λ. | Sim. |
| 8 | Mesma carga, toco paralelo aberto: menor ℓ, d≈0,36974λ e ℓ≈0,14763λ. | Sim. |
| 9 | ZL=25+j90 Ω, Z0=50 Ω, toco paralelo curto: menor ℓ, d≈0,27528λ e ℓ≈0,05759λ. | Sim. |
| 10 | Mesma carga, toco paralelo aberto: menor ℓ, d≈0,37841λ e ℓ≈0,19241λ. | Sim. |
| 11 | A rede da figura é recíproca: determinante ABCD=1. | Sim, no tópico de parâmetros lineares. |
| 12 | A rede não é sem perdas. | Sim. |
| 13 | Para referência de 50 Ω: S=(0; 0,5; 0,5; −0,25), RL1=∞ dB, RL2≈12,041 dB e IL≈6,021 dB. | Sim. |

### Exemplos dos slides

* Semana7, Γ=0,5∠−135°: zL/Z0≈0,38322−j0,36130 e ROE=3.
* Semana8.1, exemplo de toco paralelo aberto com ZL=150+j100 Ω e
  Z0=50 Ω: uma solução d≈0,34612λ, ℓ≈0,16255λ; a segunda é
  d≈0,20509λ, ℓ≈0,33745λ.
* Semana12, toco em série para ZL=11+j25 Ω e Z0=50 Ω: para terminação
  em curto, d≈0,11069λ e ℓ≈0,32459λ (solução de menor d); para terminação
  aberta, no mesmo ponto, ℓ≈0,07459λ.
* **Divergência no PDF Semana12:** o comprimento de aproximadamente 0,074λ
  impresso junto à indicação “curto-circuitado” corresponde ao toco aberto
  na convenção do aplicativo. Para curto, o resultado é aproximadamente
  0,325λ. É preciso confirmar qual dado do material está incorreto.

### Itens de implementação em LT-ParametrosLineares

1. **Projeto de linhas de microfita:** não há módulo/tela para microfita;
   não selecionável.
2. **Carta de Smith, Zin, ROE, Yin e casamento com toco simples/duplo:**
   implementado na Unidade 2.
3. **Primeiros oito cortes de WR30:** não há predefinição WR30 na lista. O
   cálculo retangular aceita dimensões personalizadas, mas o enunciado não
   fornece as dimensões internas; portanto não é uma seleção direta e não
   há dados suficientes no próprio item para obter um resultado único.
4. **Padrões de campo de modos ímpares e reprodução da Fig. 7.19:** a tela
   atual desenha o perfil Ey do TE10, não oferece a seleção/visualização
   arbitrária pedida; não selecionável na GUI.

## Unidade 3 — Guias, cavidades e fibras

### Lista 3

| Questão | Resultado conferido | Interface |
|---|---|---|
| 1 | Fibra n1=1,62, n2=1,604, diâmetro=50 µm, λ=1300 nm: NA≈0,22712; ângulo de aceitação≈13,128°; V≈27,443 e número aproximado de modos=377. | Sim. |
| 2 | n1=1,53, n2=1,45, perda 0,4 dB/km e 5 km: NA≈0,48826; ângulo máximo≈29,226°; potência recebida≈63,096%. | Sim. |
| 3 | Cavidade de ar 3×2×4 cm: TE011≈8,379 GHz; TE101≈6,246 GHz; TM110≈9,008 GHz; TM111≈9,756 GHz. Ordem crescente: TE101, TE011, TM110, TM111. | Sim; os quatro modos são aceitos pelo modelo de cavidade. |
| 4 | n1=1,62, NA=0,21, diâmetro=80 µm, λ=0,8 µm: n2≈1,60633; ângulo crítico≈82,552°; V≈65,973 e aproximadamente 2176 modos. | Sim. |
| 5 | Atenuação 0,25 dB/km; “reduzida de 40%” interpretado como potência restante de 60%: distância≈8,874 km. Se o pretendido era “reduzida **a** 40%”, seria ≈15,918 km. | Parcial: o enlace calcula potência recebida, não resolve diretamente o comprimento para uma fração-alvo; resultado obtido por inversão. |
| 6 | n1=1,48, n2=1,465: ângulo crítico≈81,836°; NA≈0,21018. | Sim. |
| 7 | 10 km a 0,2 dB/km: potência recebida≈63,096%. | Sim. |
| 8 | Guia de cobre a=7,2 cm, b=3,4 cm, f=3 GHz, TE10: fc≈2,08189 GHz; λg≈0,138791 m; αc≈0,002254 Np/m; distância para potência cair à metade≈153,75 m. | Sim para TE10. |
| 9 | a=22,9 mm, b=15,2 mm. Primeiros oito modos/cortes: TE10 6,546 GHz; TE01 9,862; TE11 e TM11 11,836; TE20 13,091; TE21 e TM21 16,390; TE30 19,637 GHz. Em 10 GHz, TE10: vfase≈3,965×10⁸ m/s. | Sim; a lista da interface foi ampliada para oito modos. |
| 10 | Guia circular, raio=0,8 cm, εr=2,08: cinco primeiros modos: TE11 7,614 GHz; TM01 9,945; TE21 12,631; TE01 e TM11 15,846 GHz. | Parcial: o núcleo calcula cortes e campos, mas não existe aba de guia circular. A GUI também não calcula perdas condutoras circulares; o enunciado não informa tanδ do teflon para perda dielétrica. |

### Avaliações nas imagens

**Avaliação de 14/12/2023**

1. Fibra monomodo, λ=1,55 µm, n1=1,46, n2=1,44: raio de núcleo máximo
   aproximado para V≤2,405 é 2,464 µm. Para 30 km a 0,25 dB/km e receptor
   mínimo 0,2 mW, a potência mínima lançada é ≈1,125 mW.
2. Guia retangular com a=8 cm, modo TM11, εr=4 e tanδ=5×10⁻⁵,
   operando 15% acima do corte: assumindo a dimensão padrão b=4 cm,
   fc≈2,09486 GHz; f≈2,40909 GHz; αd≈0,005112 Np/m
   (0,04440 dB/m). Para amplitude restante de 70%, z≈69,77 m. A dimensão
   b não está explícita na questão; o resultado depende da hipótese indicada.
3. Projeto circular em 10 GHz: εr=3,8, tanδ=0,016, frequência de projeto
   53% acima do corte TE11. Raio calculado≈6,894 mm; fc(TE11)≈6,536 GHz;
   fc(TM01)≈8,538 GHz. Para TM01 a 10 GHz, αd≈6,279 Np/m, equivalente a
   ≈16,36 dB em 30 cm. **Parcial na GUI:** sem tela circular; não se calcula
   perda condutora, embora o enunciado também forneça σ do ouro.
4. Ordenação para a×b, nos casos a=2b e a=b, é feita pela fórmula geral de
   corte. Para a=2b: TE10 < TE01=TE20 < TE11=TM11 < TE02 < TM12 < TM22.
   Para a=b: TE10=TE01 < TE11=TM11 < TE02=TE20 < TM12 < TM22. A foto parece
   repetir TE02 na lista; a repetição não muda a ordem, mas deve ser
   confirmada no original.

**Avaliação de 09/01/2024**

1. A ordenação de modos para a=2b e a=b é a mesma indicada acima; há uma
   repetição aparente de TE02 na imagem.
2. Guia TE10, b=4 cm, εr=4, tanδ=5×10⁻⁵ e f=1,10fc. Como o enunciado diz
   guia padrão e só fixa b, adotou-se a=8 cm: fc≈0,93685 GHz;
   f≈1,03054 GHz; αd≈0,002592 Np/m (0,02252 dB/m). Para amplitude restante
   de 80%, z≈86,08 m.
3. Enlace de 30 km, perda 0,25 dB/km, potência mínima no receptor de 0,5 mW:
   Pin mínima≈2,812 mW. **Manual:** o aplicativo calcula potência de saída
   para Pin informado, não a inversa diretamente.
4. Para a=22,9 mm e b=15,2 mm, em 10 GHz, os oito cortes e as grandezas
   TE10 coincidem com a questão 9 da Lista 3, dentro do arredondamento.

### Exemplos adicionais das aulas

* Exemplo de fibra com n1=1,465 e n2=1,450: NA≈0,20911 e ângulo crítico
  ≈81,794°.
* Exemplo de guia retangular da Aula 2: α≈0,0064165 Np/m e razão de potência
  ≈0,87956 após 10 m.
* Exemplo de potência/campos da Aula 3: potência calculada≈6,086 W, próxima
  dos ≈6,089 W apresentados no material.

## Exemplos extras fora das listas

Além dos números acima, os testes automatizados verificam casos variados
que não são cópias de uma única questão: conversão Γ↔Z, linha de 100+j50 Ω
em Z0=50 Ω, casamento de quarto de onda, tocos curtos/abertos e séries/
paralelos, transitórios com reflexões, matrizes ABCD/Z/Y/S, guias WR90,
modos circulares, campos e condições de contorno, cavidades, fibras e
orçamento de enlaces.

## Itens que não podem ser selecionados ou ficam incompletos

* **Guia circular na GUI:** não há aba circular. Cortes/campos existem no
  núcleo, mas não o fluxo visual nem perdas condutoras de parede circular.
* **Perdas em guias retangulares:** agora são calculadas pela GUI para o modo
  TE/TM selecionado quando ele propaga. No corte ou abaixo dele, não há perda
  propagada a calcular.
* **Potência mínima de lançamento de fibra:** não há solver inverso para
  sensibilidade do receptor; os resultados das provas foram calculados
  invertendo o orçamento.
* **Microfita:** funcionalidade não implementada.
* **WR30:** falta predefinição; dimensões personalizadas podem ser usadas
  quando forem fornecidas.
* **Padrões de campo de modos ímpares:** a tela mostra TE10, não permite
  escolher os modos pedidos no trabalho de parâmetros lineares.
* **Gráficos de campo TE10:** removidos da aba de guias retangulares; os
  parâmetros e perdas continuam disponíveis.
* **Perda total do guia circular da Lista 3, Q10:** faltam no aplicativo o
  cálculo de perda condutora circular e o fluxo de GUI; também falta tanδ do
  teflon no enunciado para obter a parcela dielétrica.
* **Discrepâncias/hipóteses documentadas:** marcação de curto/aberto em
  Semana12; interpretação de “reduzida de 40%” na Lista 3 Q5; b=4 cm
  inferido para os guias padrão nas questões das avaliações.

## Desempenho da Carta de Smith interativa

O atraso vinha principalmente de redesenhar a figura Matplotlib inteira em
cada alteração de carga/quadro de animação: a carta contém muitos artistas
estáticos, especialmente a grade. Também havia atualização de borda dos
campos numéricos mesmo quando a entrada era válida.

A implementação passou a preservar o fundo da carta e redesenhar apenas os
artistas dinâmicos com blitting; os rótulos móveis mais custosos são ocultos
durante a animação e restaurados ao parar. A validação real neste ambiente
mediu aproximadamente 167 ms por atualização e 148 ms por quadro antes, contra
33 ms por atualização e 20 ms por quadro animado depois (cerca de 7,4× mais
rápido durante animação). Os tempos variam com o computador e com o backend
Tk/Matplotlib.

## Carregamento e troca de abas

A medição inicial mostrou que `App` construía todas as calculadoras de todas
as unidades no início, incluindo muitas entradas ocultas e canvases de
Matplotlib. O tempo medido foi ≈7,05 s para construir a janela e mais ≈4,52 s
até a primeira atualização visual. A primeira exibição das subabas com telas
mais pesadas também exigia trabalho de layout/renderização.

As telas de cada tópico agora são instanciadas ao serem abertas e mantidas
para reutilização; as figuras Matplotlib só são criadas depois do primeiro
cálculo válido. Após a alteração, a construção da janela caiu para ≈1,51 s e
a primeira atualização para ≈0,90 s; as trocas de unidade já aquecidas ficaram
em ≈17–24 ms, contra ≈70–80 ms antes. Uma tela ainda leva aproximadamente
0,3–0,8 s na **primeira** abertura, pois os controles são construídos nesse
momento; as aberturas seguintes reutilizam a mesma tela.

Os dois gráficos de campo TE10 foram removidos da aba de guias retangulares.
Isso elimina a construção e renderização desses painéis e suas barras de
cores.

## Ajustes visuais da Unidade 2

Os subtítulos dos tópicos da Unidade 2 foram removidos. A introdução à Carta
de Smith mantém os resultados numéricos, mas não exibe a carta gráfica. Na
revisão geral, foi removida a resolução apresentada do exercício 11–13, sem
afetar os demais resultados calculados. Na Carta interativa, os controles são
identificados como RL e XL, o painel lateral ganhou espaço e as opções de grade
de admitância, escalas WTG/WTL e ponto de admitância começam desmarcadas.
Os parâmetros agora exibem rótulos acima dos campos e unidades em linha
separada; as opções longas quebram em linhas curtas, sem o rótulo “tracejada”,
e os botões ocupam a largura disponível para evitar cortes em janelas estreitas.

## Validação automatizada

Última execução completa após as alterações visuais:
**284 testes aprovados e 206 subtestes aprovados**, sem testes ignorados.
