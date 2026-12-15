# Techō B6 — 2027 · edição IFPE

Agenda japonesa para imprimir, no espírito de um Hobonichi Original / Kinbor, nas cores da marca do **Instituto Federal de Pernambuco** (Manual de Aplicação da Marca, 2015):

- Verde `#2F9E41` (PANTONE 362 C)
- Vermelho `#CD191E` (PANTONE 187 C)
- Preto `#000000`

Papel levemente esverdeado, abas e acentos em verde e vermelho, domingo em vermelho, texto em preto. Na capa, a logo vertical da marca (sem o nome de campus) fica pequena no canto inferior direito.

Repositório público: [github.com/licensed/techo-print](https://github.com/licensed/techo-print)

O arquivo pronto (padrão) é **[techo-2027-B6.pdf](techo-2027-B6.pdf)** — B6 (125 × 176 mm). Também existem **[techo-2027-A5.pdf](techo-2027-A5.pdf)** e **[techo-2027-A6.pdf](techo-2027-A6.pdf)**. Junto vai o folheto no mesmo tamanho para imprimir e anexar ao caderno. A pasta `public/` tem os PDFs e uma página para revisar e baixar. Os PDFs também são gerados automaticamente no GitHub Actions a cada alteração no código.

## O que tem dentro

1. Capa (nome personalizável; padrão **Techō**)
2. Visão do ano — **1 página**, 3 meses por linha
3. Horário semanal — **uma semana em duas páginas**: dias à esquerda (com Água, Exercício e Estudo) e malha quadriculada à direita
4. **365 dias** / **páginas de check-off** — um círculo por dia; triângulo nos marcos 50, 100, 150, 200, 250, 300 e 350
5. Diário — horas **1, 2, 3 … 23, 00**. Na capa, o lema em três linhas: **Work hard.** / **Dream big.** / **Never give up.**
6. 10 páginas de notas em malha quadriculada
7. Marcador de mês na borda direita: o mês atual em cor escura, os outros em pastel

## Como imprimir

- Tamanho padrão **B6** (125 × 176 mm), escala **100%** (tamanho real). Não use “ajustar à página”.
- Prefira **um lado só** da folha: as abas dos meses ficam todas à direita, prontas para encadernar à esquerda (espiral ou costura).
- Papel 80–100 g/m² funciona; 100–120 g/m² deixa mais próximo de um caderno.
- Em gráfica, peça corte no tamanho gerado (B6, A5 ou A6) e encadernação com espiral.

Se a impressora só tiver A4: para **A5**, imprima 2 páginas por folha; para **B6** ou **A6**, 4 páginas por folha (com margem). Corte e empilhe na ordem.

O folheto explica o que é um techō, o papel de alta gramatura e que este caderno foi pensado, diagramado e prototipado por Ricardo Dantas. Imprima as duas páginas em frente e verso, escala 100%, no mesmo tamanho do caderno, e anexe.

## Gerar o PDF

Precisa de Python 3, [reportlab](https://www.reportlab.com/) e fontes Noto (ou DejaVu) + uma fonte CJK.

O tamanho padrão é **B6**. Use `--tamanho a5` ou `--tamanho a6` para os outros.

**Arch Linux**

```bash
sudo pacman -S python-reportlab noto-fonts noto-fonts-cjk wqy-microhei
python gerar_techo.py 2027
python gerar_techo.py 2027 --tamanho a5
python gerar_techo.py 2027 --tamanho a6
python gerar_folheto.py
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
python3 gerar_folheto.py
```

Sem `--tamanho`, cria `techo-2027-B6.pdf` e `folheto-techo-B6.pdf` (e cópias em `public/`).
