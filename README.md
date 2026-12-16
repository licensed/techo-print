# Techō B6 — 2027

Agenda japonesa para imprimir, no espírito de um Hobonichi Original / Kinbor: papel creme, tons pastel e um dia por página.

Repositório público: [github.com/licensed/techo-print](https://github.com/licensed/techo-print)

O arquivo pronto (padrão) é **[techo-2027-B6.pdf](techo-2027-B6.pdf)** — B6 (125 × 176 mm). Também existem **[techo-2027-A5.pdf](techo-2027-A5.pdf)** e **[techo-2027-A6.pdf](techo-2027-A6.pdf)**. A pasta `public/` tem os PDFs e uma página para revisar e baixar. Os PDFs também são gerados automaticamente no GitHub Actions a cada alteração no código.

## O que tem dentro

1. Capa (nome personalizável; padrão **Techō**)
2. Visão do ano — **1 página**, 3 meses por linha
3. Mensal — **uma página por mês**: calendário, prioridades, tarefas e datas importantes
4. **365 dias** / **páginas de check-off** — um círculo por dia; triângulo nos marcos 50, 100, 150, 200, 250, 300 e 350
5. Diário — horas **1, 2, 3 … 23, 00**. Ao fim de cada mês, uma página de **hábitos** (círculos para cada dia, com meta e recompensa)
6. Calendário do ano seguinte (2028)
7. 10 páginas de notas em malha quadriculada
8. Marcador de mês na borda direita: o mês atual em cor escura, os outros em pastel

## Como imprimir

- Tamanho padrão **B6** (125 × 176 mm), escala **100%** (tamanho real). Não use “ajustar à página”.
- Prefira **um lado só** da folha: as abas dos meses ficam todas à direita, prontas para encadernar à esquerda (espiral ou costura).
- Papel 80–100 g/m² funciona; 100–120 g/m² deixa mais próximo de um caderno.
- Em gráfica, peça corte no tamanho gerado (B6, A5 ou A6) e encadernação com espiral.

Se a impressora só tiver A4: para **A5**, imprima 2 páginas por folha; para **B6** ou **A6**, 4 páginas por folha (com margem). Corte e empilhe na ordem.

## Gerar o PDF

Precisa de Python 3, [reportlab](https://www.reportlab.com/) e fontes Noto (ou DejaVu) + uma fonte CJK.

O tamanho padrão é **B6**. Use `--tamanho a5` ou `--tamanho a6` para os outros.

**Arch Linux**

```bash
sudo pacman -S python-reportlab noto-fonts noto-fonts-cjk wqy-microhei
python gerar_techo.py 2027
python gerar_techo.py 2027 --tamanho a5
python gerar_techo.py 2027 --tamanho a6
```

O script procura as fontes em `/usr/share/fonts` (no Arch: `noto/`, `TTF/`, `wenquanyi/`) e, se precisar, usa `fc-match`. Não depende dos caminhos Debian (`truetype/noto/...`).

**Debian / Ubuntu / pip**

```bash
pip install -r requirements.txt
# se as fontes não estiverem no sistema:
# sudo apt install fonts-noto-core fonts-wqy-microhei

python3 gerar_techo.py 2027
python3 gerar_techo.py 2027 --tamanho a5
python3 gerar_techo.py 2027 --tamanho a6
python3 gerar_techo.py 2027 --nome "Maria"
```

Sem `--tamanho`, cria `techo-2027-B6.pdf` na pasta do projeto (e uma cópia em `public/`).
