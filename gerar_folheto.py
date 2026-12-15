#!/usr/bin/env python3
"""Gera um folheto B6, A5 ou A6 (frente e verso) para imprimir e anexar ao techō."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from reportlab.lib.units import mm

import ifpe_logos
from gerar_techo import (
    DEFAULT_SIZE,
    IFPE_GREEN,
    INK,
    INK_FAINT,
    INK_SOFT,
    LOGO_VERTICAL,
    PAGE_H,
    PAGE_W,
    PAPER,
    RULE,
    SIZE_INFO,
    Techo,
    add_paper_size_argument,
    hex_color,
    register_fonts,
)

MARGIN = 9.0 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


class Folheto(Techo):
    def __init__(self, path: Path, size: str = DEFAULT_SIZE) -> None:
        super().__init__(path, year=2027, title="Techō", size=size)
        self.c.setTitle(f"O que é um Techō — folheto {self.size_label}")
        self.c.setAuthor("Ricardo Dantas")
        self.c.setSubject("Folheto para imprimir e anexar ao caderno")

    def wrap(self, text: str, font: str, size: float, width: float) -> list[str]:
        words = text.split()
        lines: list[str] = []
        cur: list[str] = []
        for word in words:
            trial = " ".join(cur + [word])
            if self.c.stringWidth(trial, font, size) <= width:
                cur.append(word)
            else:
                if cur:
                    lines.append(" ".join(cur))
                cur = [word]
        if cur:
            lines.append(" ".join(cur))
        return lines

    def draw_paragraph(
        self,
        text: str,
        x: float,
        y: float,
        width: float,
        font: str = "Serif",
        size: float = 8.2,
        leading: float = 3.85 * mm,
        color=INK,
    ) -> float:
        self.c.setFillColor(color)
        self.c.setFont(font, size)
        for line in self.wrap(text, font, size, width):
            self.c.drawString(x, y, line)
            y -= leading
        return y

    def header_band(self, *title_lines: str) -> float:
        """Faixa seigaiha no topo, com o título num véu estreito. Devolve o y abaixo da faixa."""
        band_h = 38 * mm if len(title_lines) > 1 else 34 * mm
        self.c.saveState()
        p = self.c.beginPath()
        p.rect(0, PAGE_H - band_h, PAGE_W, band_h)
        self.c.clipPath(p, stroke=0, fill=0)
        self.draw_seigaiha()
        self.c.restoreState()

        self.c.setFillColor(PAPER)
        self.c.rect(0, PAGE_H - band_h - 4 * mm, PAGE_W, 4.2 * mm, fill=1, stroke=0)

        cx = PAGE_W / 2
        kanji = "手帳"
        kanji_size = 7
        over_size = 9 if len(title_lines) > 1 else 14
        main_size = 16 if len(title_lines) > 1 else 14
        kanji_y = PAGE_H - 10.8 * mm
        first_y = PAGE_H - 19.2 * mm
        lead = 6.6 * mm
        last_y = first_y - (len(title_lines) - 1) * lead

        kanji_w = self.c.stringWidth(kanji, "JP", kanji_size)
        line_widths = [
            self.c.stringWidth(line, "Serif-Bold", main_size if i == len(title_lines) - 1 else over_size)
            for i, line in enumerate(title_lines)
        ]
        block_w = max(kanji_w, *line_widths)
        pad_x = 3.2 * mm
        veil_w = block_w + 2 * pad_x
        veil_top = kanji_y + kanji_size * 0.85 + 1.6 * mm
        veil_bot = last_y - 2.4 * mm
        self.cream_veil(cx - veil_w / 2, veil_bot, veil_w, veil_top - veil_bot, 1.4 * mm, alpha=0.50)

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("JP", kanji_size)
        self.c.drawCentredString(cx, kanji_y, kanji)
        self.c.setFillColor(INK)
        for i, line in enumerate(title_lines):
            size = main_size if i == len(title_lines) - 1 else over_size
            self.c.setFont("Serif-Bold", size)
            self.c.drawCentredString(cx, first_y - i * lead, line)

        rule_w = line_widths[-1] / 2 + 1.0 * mm
        self.c.setStrokeColor(hex_color(IFPE_GREEN, 0.95))
        self.c.setLineWidth(0.5)
        self.c.line(cx - rule_w, last_y - 2.6 * mm, cx + rule_w, last_y - 2.6 * mm)
        return PAGE_H - band_h - 2.5 * mm

    def footer_mark(self, left_text: str) -> None:
        self.c.setFillColor(INK_FAINT)
        self.c.setFont("Sans", 5.6)
        self.c.drawString(MARGIN, 7.2 * mm, left_text)
        self.c.setFont("JP", 6.5)
        self.c.setFillColor(INK_SOFT)
        self.c.drawString(MARGIN, 11.4 * mm, "日々是好日")

    def ifpe_mark(self) -> None:
        logo_v = self.opaque_logo_reader(LOGO_VERTICAL, ifpe_logos.VERTICAL)
        logo_w = 12.5 * mm
        iw, ih = logo_v.getSize()
        logo_h = logo_w * (ih / float(iw))
        x = PAGE_W - MARGIN - logo_w + 1.2 * mm
        y = 5.2 * mm
        pad = 1.0 * mm
        self.cream_veil(x - pad, y - pad, logo_w + 2 * pad, logo_h + 2 * pad, 1.0 * mm, alpha=1.0)
        self.c.drawImage(logo_v, x, y, width=logo_w, height=logo_h, preserveAspectRatio=True)

    def front(self) -> None:
        self.paint_paper()
        y = self.header_band("O que é um", "Techō")

        labels = ("planner japonês", "ideias japonesas", "alta gramatura")
        self.c.setFont("Sans", 5.4)
        gap = 1.6 * mm
        widths = [self.c.stringWidth(lab, "Sans", 5.4) + 3.4 * mm for lab in labels]
        total = sum(widths) + gap * (len(labels) - 1)
        x = MARGIN + (CONTENT_W - total) / 2
        chip_y = y - 1.2 * mm
        for lab, w in zip(labels, widths):
            self.c.setFillColor(hex_color(IFPE_GREEN, 0.12))
            self.c.roundRect(x, chip_y - 1.1 * mm, w, 4.4 * mm, 1.1 * mm, fill=1, stroke=0)
            self.c.setFillColor(INK_SOFT)
            self.c.setFont("Sans", 5.4)
            self.c.drawCentredString(x + w / 2, chip_y + 0.35 * mm, lab)
            x += w + gap

        y = chip_y - 8.4 * mm
        y = self.draw_paragraph(
            "Um techō é um planner japonês: o ano inteiro num caderno pequeno o bastante para caber na palma da mão e ir junto no bolso, na bolsa, na mesa.",
            MARGIN,
            y,
            CONTENT_W,
            size=8.6,
            leading=4.15 * mm,
        )
        y -= 3.0 * mm
        y = self.draw_paragraph(
            "Ele se apoia em ideias japonesas de atenção ao tempo — um dia, uma página; a semana vista de relance; o ano visível de uma só vez. Cada folha convida a registrar o cotidiano e voltar a ele.",
            MARGIN,
            y,
            CONTENT_W,
            size=8.6,
            leading=4.15 * mm,
        )
        y -= 3.0 * mm
        y = self.draw_paragraph(
            f"O papel é de alta gramatura (100–120 g/m²), pensado para a caneta, o carimbo e o uso diário, sem transparecer. Imprima em {self.size_label}, escala 100%, e encaderne como um caderno de verdade.",
            MARGIN,
            y,
            CONTENT_W,
            size=8.6,
            leading=4.15 * mm,
        )

        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.3)
        self.c.line(MARGIN + 8 * mm, 24.5 * mm, PAGE_W - MARGIN - 8 * mm, 24.5 * mm)
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", 7.6)
        self.c.drawCentredString(PAGE_W / 2, 19.6 * mm, "cada dia é um bom dia")

        self.footer_mark(f"{self.paper_caption}  ·  anexar ao caderno")
        self.new_page()

    def back(self) -> None:
        self.paint_paper()
        y = self.header_band("Este Techō")

        y -= 2.8 * mm
        y = self.draw_paragraph(
            "Foi pensado, diagramado e prototipado por mim, Ricardo Dantas, a partir das minhas experiências com outros techō famosos, como o Hobonichi e o Kinbor.",
            MARGIN,
            y,
            CONTENT_W,
            size=8.8,
            leading=4.25 * mm,
        )
        y -= 3.4 * mm
        y = self.draw_paragraph(
            "Não é uma cópia. É um caderno próprio, no mesmo espírito: pequeno, diário, para imprimir e encadernar — um dia, uma página, o ano na palma da mão.",
            MARGIN,
            y,
            CONTENT_W,
            size=8.8,
            leading=4.25 * mm,
        )

        self.c.setStrokeColor(hex_color(IFPE_GREEN, 0.95))
        self.c.setLineWidth(0.45)
        self.c.line(MARGIN + 16 * mm, 46 * mm, PAGE_W - MARGIN - 16 * mm, 46 * mm)
        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 11)
        self.c.drawCentredString(PAGE_W / 2, 38.8 * mm, "Ricardo Dantas")
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", 7.2)
        motto_y = 32.2 * mm
        for i, line in enumerate(("Work hard.", "Dream big.", "Never give up.")):
            self.c.drawCentredString(PAGE_W / 2, motto_y - i * 3.6 * mm, line)

        self.c.setFillColor(INK_FAINT)
        self.c.setFont("Sans", 5.6)
        self.c.drawString(MARGIN, 7.2 * mm, self.paper_caption)
        self.ifpe_mark()

    def build(self) -> None:
        self.front()
        self.back()
        self.save()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o folheto B6, A5 ou A6 do techō.")
    add_paper_size_argument(parser)
    parser.add_argument("-o", "--output", type=Path, help="Caminho do PDF de saída")
    args = parser.parse_args()
    size = args.tamanho
    label = SIZE_INFO[size]["label"]
    out = args.output or (Path(__file__).resolve().parent / f"folheto-techo-{label}.pdf")
    register_fonts()
    print(f"Gerando {out.name} ({label}, frente e verso)…")
    Folheto(out, size=size).build()
    public = Path(__file__).resolve().parent / "public"
    if public.is_dir() and out.resolve() != (public / out.name).resolve():
        shutil.copy2(out, public / out.name)
    print(f"Pronto: {out}")


if __name__ == "__main__":
    main()
