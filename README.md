# Techō A6 — 2027

Agenda japonesa para imprimir, no espírito de um Hobonichi Original / Kinbor: papel creme, tons pastel e um dia por página.

Repositório público: [github.com/licensed/techo-print](https://github.com/licensed/techo-print)

O arquivo pronto é **[techo-2027-A6.pdf](techo-2027-A6.pdf)** — A6 (105 × 148 mm), 406 páginas. A pasta `public/` tem o mesmo PDF e uma página para revisar e baixar. O PDF também é gerado automaticamente no GitHub Actions a cada alteração no código.

## O que tem dentro

1. Capa
2. Visão do ano (2 páginas, seis meses em cada)
3. Horário semanal (4 páginas) — colunas de segunda a domingo, 24 h nas linhas
4. Mensal — **2 páginas = 1 mês**, cada folha com o quadradinho do calendário e os dias da semana (D S T Q Q S S)
5. Diário — **um dia, uma página**, horas **1, 2, 3 … 23, 00** no início das linhas
6. 10 páginas de notas em malha quadriculada
7. Marcador de mês na borda direita: o mês atual em cor escura, os outros em pastel

## Como imprimir

- Tamanho **A6**, escala **100%** (tamanho real). Não use “ajustar à página”.
- Prefira **um lado só** da folha: as abas dos meses ficam todas à direita, prontas para encadernar à esquerda (espiral ou costura).
- Papel 80–100 g/m² funciona; 100–120 g/m² deixa mais próximo de um caderno.
- Em gráfica, peça corte A6 e encadernação com espiral.

Se a impressora só tiver A4, imprima 4 páginas por folha, corte no A6 e empilhe na ordem.

## Gerar outro ano

```bash
pip install -r requirements.txt
python3 gerar_techo.py 2028
```

Isso cria `techo-2028-A6.pdf` na mesma pasta.
