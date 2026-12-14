# Techō A6 — 2027

Agenda japonesa para imprimir, no espírito de um Hobonichi Original / Kinbor: papel creme, tons pastel e um dia por página.

Repositório público: [github.com/licensed/techo-print](https://github.com/licensed/techo-print)

O arquivo pronto é **[techo-2027-A6.pdf](techo-2027-A6.pdf)** — A6 (105 × 148 mm), 508 páginas. A pasta `public/` tem o mesmo PDF e uma página para revisar e baixar. O PDF também é gerado automaticamente no GitHub Actions a cada alteração no código.

## O que tem dentro

1. Capa (nome personalizável; padrão **Techō**)
2. Visão do ano — **1 página**, 3 meses por linha
3. Página pessoal (“este caderno pertence a”)
4. Horário semanal — **uma semana em duas páginas**, no estilo Hobonichi: dias na esquerda, malha quadriculada e mini calendário na direita
5. Mensal — **2 páginas = 1 mês**, cada folha com o quadradinho do calendário e os dias da semana
6. Diário — **um dia, uma página**, horas **1, 2, 3 … 23, 00**
7. 10 páginas de notas em malha quadriculada
8. Marcador de mês na borda direita: o mês atual em cor escura, os outros em pastel

## Como imprimir

- Tamanho **A6**, escala **100%** (tamanho real). Não use “ajustar à página”.
- Prefira **um lado só** da folha: as abas dos meses ficam todas à direita, prontas para encadernar à esquerda (espiral ou costura).
- Papel 80–100 g/m² funciona; 100–120 g/m² deixa mais próximo de um caderno.
- Em gráfica, peça corte A6 e encadernação com espiral.

Se a impressora só tiver A4, imprima 4 páginas por folha, corte no A6 e empilhe na ordem.

## Gerar o PDF

```bash
pip install -r requirements.txt

# capa padrão: Techō
python3 gerar_techo.py 2027

# capa com o seu nome
python3 gerar_techo.py 2027 --nome "Maria"
```

Isso cria `techo-2027-A6.pdf` na pasta do projeto (e uma cópia em `public/`).
