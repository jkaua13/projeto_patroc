# Relatório de auditoria e correção — LT & Ondas

## Como a revisão foi feita

1. Leitura completa de `ui/` e das partes críticas de `core/` (Unidades 1, 2 e 3).
2. Execução da suíte original com display virtual: **284 testes e 206 subtestes passaram**
   (confere com o seu `RELATORIO_VALIDACAO_APLICATIVO.md`). Passar, porém, não prova ausência
   de erros: os testes não exercitavam a camada de texto/botões nem os casos de borda.
3. Verificação independente das fórmulas físicas (ABCD, Z, Y, S, coaxial/bifilar, Heaviside,
   Γ, posições de máximos/mínimos, guias e fibras) — **estão corretas**.
4. Fuzz: 24.000 soluções de casamento por toco (paralelo/série × curto/aberto, 3.000 cargas
   aleatórias) conferidas por |Γ| após o toco < 1e-6, nos dois módulos (`unidade2_calculos`
   e `smith_chart`) — **0 falhas**.
5. Varredura nas 24 calculadoras injetando `0, -1, nan, inf, 1e308, 1e-300, vazio, texto`
   em cada campo.
6. `pyflakes` em todo o projeto.

Resultado final: **302 testes passam** (284 originais + 18 novos de regressão); `pyflakes` limpo.
Dos 18 novos, 16 **falham no código original** (confirmado), ou seja, detectam de fato os erros.

---

## Erros encontrados e correções

### Críticos (resultado numérico errado)

| # | Onde | Problema | Correção |
|---|------|----------|----------|
| 1 | `ui/unidade2.py` · `CasamentoSerie` | **Indutor com valor errado.** Usava `1/(ω·X)` (fórmula do capacitor) também para o indutor. Para a Questão 5 (ZL=35−j50, Z0=100, 1 GHz) mostrava **1,148 pH** em vez de **22,06 nH** (erro de ~19.000×). O núcleo estava certo; só a tela errava, por isso os testes não pegavam. | `L = X/ω` para X>0; `C = 1/(ω·\|X\|)` para X<0; reatância nula → "nenhum". |
| 2 | `ui/unidade1.py` · `TerminacoesEspeciais` | **"Trecho de λ/2" não era λ/2.** Usava o `l/λ` digitado: com o exemplo (0,125) devolvia Zin = 40−j30 Ω em vez de Zin = ZL. | λ/2 usa 0,5 e λ/4 usa 0,25 fixos; o campo passou a indicar que só vale para curto/aberto/casada. |
| 3 | `ui/unidade3_frame.py` · Guias | **Lista de modos truncada em m,n ≤ 4 (e ≤ 8 nos propagantes).** Para a=80 mm, b=5 mm mostrava "TE10…TE40, TE01…" e omitia TE50–TE80 (fc < TE01). No WR-90 a 100 GHz omitia modos com m>8 (há 163 propagantes). | Novo `listar_primeiros_modos_retangular` (cresce o índice até provar que nada fora da faixa tem fc menor) e `modos_propagantes_retangular` com índice adaptativo; exibe a contagem e limita a exibição a 40. |
| 4 | `core/unidade2_calculos.py` | **Carga já casada (ZL=Z0) devolvia 4000 "soluções"** nos casamentos série/toco simples/toco série (a função r(d)−1 é nula em todo o intervalo). Também podia duplicar a solução em d=0 e d=0,5 (mesmo ponto). `smith_chart.py` já tratava o caso; este módulo não. | Caso casado tratado explicitamente (uma solução, toco de susceptância/reatância nula) e deduplicação de raízes, inclusive a junção 0 ≡ λ/2. |

### Médios (comportamento incorreto ou enganoso)

| # | Onde | Problema | Correção |
|---|------|----------|----------|
| 5 | `ui/unidade2.py` · `QuartoOnda` | Campos *"(opcional)"* f e vp eram **obrigatórios**: deixar vazio dava erro. | Realmente opcionais (ambos ou nenhum; se só um, mensagem clara). |
| 6 | `ui/componentes.py` · `real()` / `complexo()` | Aceitavam `nan`, `inf`, `1e999` e `1_000`, gerando saídas "nan" em ~45 campos (varredura). | Rejeita não finitos e underscores com mensagem de erro (correção central, vale para as 24 telas). |
| 7 | `ui/componentes.py` · `calcular()` | Só tratava `ValueError`/`ArithmeticError`; qualquer outra exceção ia ao console e a tela ficava **muda** (nada acontecia ao clicar). | Falhas inesperadas agora aparecem no painel ("Erro inesperado (Tipo): …"). |
| 8 | `ui/unidade2.py` · `RevisaoUnidade2` | Com l=0 (ou βl=π) a matriz Z/Y indefinida **derrubava a tela inteira**, perdendo Γ, ROE, ABCD e S. O título "Linha sem perdas" também ignorava que α entra no ABCD. | Cada matriz é calculada isolada ("Indefinida: C=0…") e o título esclarece o que usa α. |
| 9 | `core/unidade2_calculos.py` · matrizes Z/Y | Tolerância **absoluta** (1e-14): para βl=π e Z0=100, B≈1,2e-14 passava e gerava Y≈1e16 sem aviso. | Tolerância relativa a \|A\|, \|D\|. |
| 10 | `core/unidade2_calculos.py` · transitório | `tempo_total/atraso` enorme (ex.: 1 s com τ=1 ns) → laço Python gigante / `MemoryError` não tratado; tempo total negativo gerava arrays inválidos. | Valida tf>0 e limita a 2.000.000 de pontos com mensagem orientando o ajuste. |
| 11 | `ui/unidade3_frame.py` · Cavidades | "Modos degenerados" usava índice fixo 3: para TE501 a lista **não incluía o próprio modo** (e retornava vazio se não houvesse). | Índice acompanha m,n,p e a razão de aspecto; "nenhum" quando vazio. |

### Menores / manutenção

* `-0.0` exibido como comprimento de toco aberto — corrigido.
* Imports sem uso (`cmath`, `TOPICOS_UNIDADE_1`, `SUCESSO`, `BORDA`) e f-string sem placeholder — removidos (`pyflakes` limpo).
* `App`: `set_appearance_mode`/tema eram chamados **depois** de criar a janela raiz (pisca no tema do sistema); movidos para antes.
* Home da Unidade 1 listava 5 tópicos fixos em texto, embora existam 9; agora é derivada de `TOPICOS_UNIDADE_1` (como na Unidade 2).
* `requirements.txt` incluía `pytest` (dependência de teste) — separado em `requirements-dev.txt`.
* README: caminho de exemplo pessoal (`C:\Users\Luks\…`), pasta `lt_ondas` inexistente no ZIP, "Etapa 1 (atual)" e contagens de testes desatualizados — atualizados.
* O ZIP continha `__pycache__/*.pyc` de Python 3.14 (inclusive um de 373 KB). **Não devem ser distribuídos**; foram removidos do pacote corrigido.

---

## Divergências entre o relatório de validação e o aplicativo

O relatório indica "Interface: Sim" para itens que a tela **não** mostrava:

* Lista 3 Q1/Q4 — *número aproximado de modos*: o núcleo calculava, a tela não exibia → **agora exibido** (Q1 = 377 confere).
* Lista 3 Q2/Q7 — *potência recebida em %*: só aparecia em mW/dBm → **agora exibida** (63,0957 %).
* Lista 3 Q4 — obter **n2 a partir de NA**: a tela exige n1 e n2; **continua não suportado** (o relatório deveria marcar "Parcial").
* Os itens já listados como não suportados (microfita, WR30, guia circular na GUI, solver inverso de potência mínima de lançamento) permanecem como no relatório.

A divergência apontada no PDF "Semana12" (toco curto × aberto, ≈0,074λ) **não pôde ser verificada**: os PDFs não estavam no ZIP. O cálculo do aplicativo para toco série (curto: tan(2πℓ)=x; aberto: −cot(2πℓ)=x) está matematicamente consistente e foi validado pelo fuzz acima.

## Pontos que não foram alterados (decisão sua)

* `amplitude < 0` é rejeitada no transitório, embora um degrau negativo seja fisicamente válido.
* Coaxial: `μr` é usado tanto para o dielétrico quanto para a resistência superficial do condutor (correto só para condutores não magnéticos, o caso usual).
* `parse_complexo("j")` (j sozinho) é rejeitado; é preciso digitar `j1`.
* Fontes "Segoe UI"/"Consolas" são do Windows; no Linux/macOS o Tk usa substituta (apenas estético).
