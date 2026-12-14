#!/usr/bin/env python3
"""Gera um techō A6 (105 × 148 mm) para imprimir, no espírito Hobonichi / Kinbor."""

from __future__ import annotations

import argparse
import calendar
import shutil
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

YEAR = 2027
PAGE_W = 105 * mm
PAGE_H = 148 * mm

LEFT = 4.6 * mm
RIGHT = 5.8 * mm  # espaço das abas
TOP = 4.2 * mm
BOTTOM = 3.8 * mm

TAB_W = 4.2 * mm
TAB_H = 10.2 * mm
TAB_GAP = 0.35 * mm
TAB_TOP = PAGE_H - 11 * mm
DEFAULT_TITLE = "Techō"
SUNDAY_RED = HexColor("#B45A5A")

PAPER = HexColor("#F6F0E8")
INK = HexColor("#3A3531")
INK_SOFT = HexColor("#7A726A")
INK_FAINT = HexColor("#B5AAA0")
RULE = HexColor("#E2D5C8")
RULE_SOFT = HexColor("#EDE3D8")
TAB_DARK = HexColor("#2C2825")
COVER_INK = HexColor("#3A3531")

MONTH_PASTELS = [
    "#E7C4C2",  # jan rosa-poeira
    "#D7C4E2",  # fev lilás
    "#C3D4C6",  # mar sálvia
    "#EED3C1",  # abr pêssego
    "#C6D9C7",  # mai menta
    "#C2D1E5",  # jun céu
    "#EBC8C1",  # jul coral
    "#E6D9B4",  # ago areia
    "#E1C7B3",  # set barro
    "#E3C2A5",  # out caramelo
    "#D3BECD",  # nov malva
    "#C4D2DF",  # dez gelo
]

MONTHS_PT = [
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
]
MONTHS_JP = [f"{i}月" for i in range(1, 13)]
WEEKDAYS_PT_SUN = ["D", "S", "T", "Q", "Q", "S", "S"]
WEEKDAYS_PT_MON = ["S", "T", "Q", "Q", "S", "S", "D"]
WEEKDAYS_FULL = [
    "domingo",
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
]
WEEKDAYS_JP = ["日", "月", "火", "水", "木", "金", "土"]
WEEKDAYS_MON_FULL = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
WEEKDAYS_MON_SHORT = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
WEEKDAYS_JP_MON = ["月", "火", "水", "木", "金", "土", "日"]  # segunda → domingo
HOURS = list(range(1, 24)) + [0]  # 1 … 23, 00

FONT_CANDIDATES = {
    "Serif": [
        "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    ],
    "Serif-Bold": [
        "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ],
    "Serif-Italic": [
        "/usr/share/fonts/truetype/noto/NotoSerifDisplay-Italic.ttf",
        "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    ],
    "Sans": [
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ],
    "Sans-Bold": [
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ],
}


def pick_font(candidates: list[str]) -> Path:
    for raw in candidates:
        path = Path(raw)
        if path.exists():
            return path
    raise FileNotFoundError(f"Nenhuma fonte encontrada em: {candidates}")


def pick_jp_font() -> tuple[Path, int]:
    ttc = Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc")
    if ttc.exists():
        return ttc, 0
    droid = Path("/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf")
    if droid.exists():
        return droid, 0
    noto_cjk = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    if noto_cjk.exists():
        return noto_cjk, 0
    raise FileNotFoundError("Fonte japonesa (WenQuanYi / Noto CJK / Droid) não encontrada")


def hex_color(value: str, alpha: float = 1.0) -> Color:
    base = HexColor(value)
    if alpha >= 0.999:
        return base
    return Color(base.red, base.green, base.blue, alpha=alpha)


def register_fonts() -> None:
    for name, candidates in FONT_CANDIDATES.items():
        pdfmetrics.registerFont(TTFont(name, str(pick_font(candidates))))
    jp_path, sub = pick_jp_font()
    pdfmetrics.registerFont(TTFont("JP", str(jp_path), subfontIndex=sub))


def month_weeks(year: int, month: int, week_start: int = 6) -> list[list[int | None]]:
    """week_start: 6 = domingo, 0 = segunda (datetime.weekday)."""
    cal = calendar.Calendar(firstweekday=week_start)
    weeks: list[list[int | None]] = []
    for week in cal.monthdayscalendar(year, month):
        weeks.append([d or None for d in week])
    return weeks


def hour_label(hour: int) -> str:
    return "00" if hour == 0 else str(hour)


def weeks_of_year(year: int) -> list[list[date]]:
    """Semanas de segunda a domingo que tocam o ano."""
    jan1 = date(year, 1, 1)
    start = jan1 - timedelta(days=jan1.weekday())  # segunda
    dec31 = date(year, 12, 31)
    weeks: list[list[date]] = []
    cur = start
    while cur <= dec31:
        week = [cur + timedelta(days=i) for i in range(7)]
        if any(d.year == year for d in week):
            weeks.append(week)
        cur += timedelta(days=7)
    return weeks


class Techo:
    def __init__(self, path: Path, year: int = YEAR, title: str = DEFAULT_TITLE) -> None:
        self.year = year
        self.title = (title or DEFAULT_TITLE).strip() or DEFAULT_TITLE
        self.path = path
        self.c = canvas.Canvas(str(path), pagesize=(PAGE_W, PAGE_H))
        self.c.setTitle(f"{self.title} {year}")
        self.c.setAuthor(self.title)
        self.c.setSubject(f"Agenda A6 · {year}")

    def save(self) -> None:
        self.c.save()

    def new_page(self) -> None:
        self.c.showPage()

    def paint_paper(self, accent: str | None = None) -> None:
        self.c.setFillColor(PAPER)
        self.c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
        if accent:
            self.c.setFillColor(hex_color(accent, 0.22))
            self.c.rect(0, PAGE_H - 2.1 * mm, PAGE_W, 2.1 * mm, fill=1, stroke=0)

    def draw_tabs(self, active_month: int | None) -> None:
        x = PAGE_W - TAB_W
        for i in range(12):
            y = TAB_TOP - (i + 1) * (TAB_H + TAB_GAP)
            if active_month == i:
                self.c.setFillColor(TAB_DARK)
                self.c.roundRect(x, y, TAB_W + 0.4 * mm, TAB_H, 0.6 * mm, fill=1, stroke=0)
                self.c.setFillColor(PAPER)
                self.c.setFont("Sans-Bold", 5.2)
                self.c.drawCentredString(x + TAB_W / 2 - 0.2 * mm, y + TAB_H / 2 - 1.6 * mm, f"{i + 1:02d}")
            else:
                self.c.setFillColor(hex_color(MONTH_PASTELS[i], 0.55))
                self.c.roundRect(x, y, TAB_W + 0.4 * mm, TAB_H, 0.6 * mm, fill=1, stroke=0)
                self.c.setFillColor(INK_SOFT)
                self.c.setFont("Sans", 4.6)
                self.c.drawCentredString(x + TAB_W / 2 - 0.2 * mm, y + TAB_H / 2 - 1.5 * mm, f"{i + 1:02d}")

    def mini_calendar(
        self,
        x: float,
        y_top: float,
        year: int,
        month: int,
        size: float = 28 * mm,
        highlight: int | None = None,
        highlight_days: set[int] | None = None,
        compact: bool = False,
    ) -> float:
        """Desenha um quadradinho com o mês. y_top é a borda superior. Devolve a altura."""
        weeks = month_weeks(year, month + 1)
        while len(weeks) < 6:
            weeks.append([None] * 7)
        cell = size / 7.0
        header_h = 3.4 * mm if compact else 4.0 * mm
        pad = 1.2 * mm if compact else 1.8 * mm
        height = header_h + cell * len(weeks) + pad
        y = y_top - height
        accent = MONTH_PASTELS[month]
        marks = highlight_days or ({highlight} if highlight else set())

        self.c.setStrokeColor(hex_color(accent, 0.95))
        self.c.setLineWidth(0.55)
        self.c.setFillColor(white)
        self.c.roundRect(x, y, size, height, 0.8 * mm, fill=1, stroke=1)

        self.c.setFillColor(hex_color(accent, 0.45))
        self.c.roundRect(x, y_top - header_h, size, header_h, 0.8 * mm, fill=1, stroke=0)
        self.c.rect(x, y_top - header_h, size, 0.8 * mm, fill=1, stroke=0)

        self.c.setFillColor(INK)
        self.c.setFont("Sans-Bold", 3.4 if compact else 3.9)
        for i, wd in enumerate(WEEKDAYS_PT_SUN):
            self.c.drawCentredString(x + (i + 0.5) * cell, y_top - 2.6 * mm if compact else y_top - 3.0 * mm, wd)

        day_size = 3.6 if compact else 4.2
        self.c.setFont("Sans", day_size)
        for r, week in enumerate(weeks):
            for col, day in enumerate(week):
                if not day:
                    continue
                cx = x + (col + 0.5) * cell
                cy = y_top - header_h - (r + 0.72) * cell
                if day in marks:
                    self.c.setFillColor(TAB_DARK)
                    self.c.circle(cx, cy + 1.05 * mm, cell * 0.34, fill=1, stroke=0)
                    self.c.setFillColor(PAPER)
                    self.c.setFont("Sans-Bold", day_size)
                    self.c.drawCentredString(cx, cy, str(day))
                    self.c.setFillColor(INK)
                    self.c.setFont("Sans", day_size)
                else:
                    self.c.setFillColor(SUNDAY_RED if col == 0 else INK)
                    self.c.drawCentredString(cx, cy, str(day))
        return height

    def draw_graph(self, x: float, y: float, w: float, h: float, step: float = 3.4 * mm, accent: str | None = None) -> None:
        tone = hex_color(accent or MONTH_PASTELS[2], 0.42)
        strong = hex_color(accent or MONTH_PASTELS[5], 0.55)
        n_cols = max(1, round(w / step))
        n_rows = max(1, round(h / step))
        step_x = w / n_cols
        step_y = h / n_rows
        for row in range(n_rows + 1):
            yy = y + h - row * step_y
            self.c.setStrokeColor(strong if row % 5 == 0 else tone)
            self.c.setLineWidth(0.28 if row % 5 == 0 else 0.15)
            self.c.line(x, yy, x + w, yy)
        for col in range(n_cols + 1):
            xx = x + col * step_x
            self.c.setStrokeColor(strong if col % 5 == 0 else tone)
            self.c.setLineWidth(0.28 if col % 5 == 0 else 0.15)
            self.c.line(xx, y, xx, y + h)

    def fit_title_size(self, text: str, max_width: float, max_size: float = 28, min_size: float = 11) -> float:
        size = max_size
        while size > min_size:
            if self.c.stringWidth(text, "Serif-Bold", size) <= max_width:
                return size
            size -= 0.5
        return min_size

    def draw_seigaiha(self) -> None:
        self.c.saveState()
        colors = [MONTH_PASTELS[0], MONTH_PASTELS[2], MONTH_PASTELS[5], MONTH_PASTELS[10]]
        r = 8.2 * mm
        idx = 0
        row = 0
        cy = PAGE_H + 4 * mm
        while cy > -r:
            col = 0
            cx = -r + (r * 0.5 if row % 2 else 0)
            while cx < PAGE_W + r:
                tone = hex_color(colors[idx % len(colors)], 0.28)
                self.c.setStrokeColor(tone)
                self.c.setLineWidth(0.55)
                for k in range(3):
                    self.c.circle(cx, cy, r * (1 - k * 0.28), stroke=1, fill=0)
                cx += r
                col += 1
                idx += 1
            cy -= r * 0.52
            row += 1
        self.c.restoreState()

    def cover(self) -> None:
        self.paint_paper()
        self.draw_seigaiha()
        # véu creme para o texto respirar
        self.c.setFillColor(Color(PAPER.red, PAPER.green, PAPER.blue, alpha=0.72))
        self.c.roundRect(12 * mm, 42 * mm, PAGE_W - 24 * mm, 72 * mm, 3 * mm, fill=1, stroke=0)

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("JP", 9)
        self.c.drawCentredString(PAGE_W / 2, 104 * mm, "手帳")

        self.c.setFillColor(INK)
        title_size = self.fit_title_size(self.title, PAGE_W - 36 * mm, max_size=28, min_size=12)
        self.c.setFont("Serif-Bold", title_size)
        self.c.drawCentredString(PAGE_W / 2, 88 * mm, self.title)

        self.c.setStrokeColor(hex_color(MONTH_PASTELS[5], 0.9))
        self.c.setLineWidth(0.6)
        self.c.line(32 * mm, 84.5 * mm, PAGE_W - 32 * mm, 84.5 * mm)

        self.c.setFillColor(INK)
        self.c.setFont("Serif", 22)
        self.c.drawCentredString(PAGE_W / 2, 72 * mm, str(self.year))

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", 8)
        self.c.drawCentredString(PAGE_W / 2, 62 * mm, "um dia, uma página")

        self.c.setFont("Sans", 6)
        self.c.drawCentredString(PAGE_W / 2, 18 * mm, "A6  ·  105 × 148 mm")
        self.c.setFont("JP", 8)
        self.c.setFillColor(INK_SOFT)
        self.c.drawCentredString(PAGE_W / 2, 12.2 * mm, "日々是好日")
        self.new_page()

    def year_overview(self) -> None:
        """Uma página: 3 meses por linha, 12 meses no ano."""
        self.paint_paper(MONTH_PASTELS[5])
        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 12)
        self.c.drawString(LEFT, PAGE_H - TOP - 4.2 * mm, str(self.year))
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", 6.5)
        self.c.drawRightString(PAGE_W - RIGHT, PAGE_H - TOP - 3.8 * mm, "janeiro — dezembro")
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.35)
        self.c.line(LEFT, PAGE_H - TOP - 6.2 * mm, PAGE_W - RIGHT, PAGE_H - TOP - 6.2 * mm)

        grid_top = PAGE_H - TOP - 7.4 * mm
        grid_bot = BOTTOM
        cell_w = (PAGE_W - LEFT - RIGHT) / 3
        cell_h = (grid_top - grid_bot) / 4
        cal_size = min(29.2 * mm, cell_w - 1.6 * mm)
        for month in range(12):
            col = month % 3
            row = month // 3
            x = LEFT + col * cell_w
            y_top = grid_top - row * cell_h
            self.c.setFillColor(INK)
            self.c.setFont("Serif-Bold", 6.2)
            self.c.drawString(x + 0.4 * mm, y_top - 3.6 * mm, MONTHS_PT[month])
            name_w = self.c.stringWidth(MONTHS_PT[month], "Serif-Bold", 6.2)
            self.c.setFont("JP", 5.4)
            self.c.setFillColor(INK_SOFT)
            self.c.drawString(x + 0.4 * mm + name_w + 1.0 * mm, y_top - 3.45 * mm, MONTHS_JP[month])
            self.mini_calendar(
                x + 0.4 * mm,
                y_top - 4.6 * mm,
                self.year,
                month,
                size=cal_size,
                compact=True,
            )
        self.new_page()

    def personal_page(self) -> None:
        """Página ímpar após o ano, para o nome e para o horário semanal começar em dupla."""
        self.paint_paper(MONTH_PASTELS[0])
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", 8)
        self.c.drawCentredString(PAGE_W / 2, PAGE_H - 38 * mm, "este caderno pertence a")
        self.c.setFillColor(INK)
        size = self.fit_title_size(self.title, PAGE_W - 24 * mm, max_size=22, min_size=11)
        self.c.setFont("Serif-Bold", size)
        self.c.drawCentredString(PAGE_W / 2, PAGE_H - 52 * mm, self.title)
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.45)
        self.c.line(18 * mm, PAGE_H - 56 * mm, PAGE_W - 18 * mm, PAGE_H - 56 * mm)

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Sans", 7)
        self.c.drawString(LEFT + 4 * mm, PAGE_H - 72 * mm, "ano")
        self.c.setFillColor(INK)
        self.c.setFont("Serif", 11)
        self.c.drawString(LEFT + 16 * mm, PAGE_H - 72.4 * mm, str(self.year))

        fields = ["telefone", "e-mail", "em caso de perda"]
        y = PAGE_H - 86 * mm
        for label in fields:
            self.c.setFillColor(INK_FAINT)
            self.c.setFont("Sans", 6)
            self.c.drawString(LEFT + 4 * mm, y, label)
            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.35)
            self.c.line(LEFT + 4 * mm, y - 2.2 * mm, PAGE_W - RIGHT, y - 2.2 * mm)
            y -= 12 * mm

        self.c.setFillColor(INK_FAINT)
        self.c.setFont("JP", 7)
        self.c.drawCentredString(PAGE_W / 2, 16 * mm, "日々是好日")
        self.new_page()

    def weekly_spread(self, week: list[date], week_index: int, total: int) -> None:
        in_year = [d for d in week if d.year == self.year]
        primary = in_year[0] if in_year else week[0]
        month = primary.month - 1
        self.weekly_left(week, week_index, total, month)
        self.weekly_right(week, month)

    def weekly_left(
        self,
        week: list[date],
        week_index: int,
        total: int,
        month: int,
    ) -> None:
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)
        content_right = PAGE_W - RIGHT
        month_label = MONTHS_PT[month]

        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 11)
        self.c.drawString(LEFT, PAGE_H - TOP - 4.0 * mm, f"{month + 1}")
        self.c.setFont("Sans", 6.5)
        self.c.setFillColor(INK_SOFT)
        self.c.drawString(LEFT + 7.2 * mm, PAGE_H - TOP - 3.6 * mm, month_label.upper())
        self.c.setFont("JP", 6)
        self.c.drawString(LEFT + 7.2 * mm, PAGE_H - TOP - 7.0 * mm, f"{MONTHS_JP[month]}  ·  {self.year}")
        self.c.setFillColor(INK)
        self.c.setFont("Sans-Bold", 6)
        self.c.drawRightString(content_right, PAGE_H - TOP - 3.6 * mm, f"{week_index + 1}ª SEMANA")
        self.c.setFillColor(INK_FAINT)
        self.c.setFont("Sans", 5)
        self.c.drawRightString(content_right, PAGE_H - TOP - 7.0 * mm, f"{week_index + 1} / {total}")

        header_bottom = PAGE_H - TOP - 9.0 * mm
        self.c.setStrokeColor(hex_color(accent, 0.9))
        self.c.setLineWidth(0.45)
        self.c.line(LEFT, header_bottom, content_right, header_bottom)

        band_top = header_bottom - 0.6 * mm
        band_bot = BOTTOM
        row_h = (band_top - band_bot) / 7
        label_w = 14.2 * mm

        for i, d in enumerate(week):
            y_top = band_top - i * row_h
            y_bot = y_top - row_h
            is_sun = d.weekday() == 6
            ink = SUNDAY_RED if is_sun else INK
            outside = d.year != self.year

            if is_sun:
                self.c.setFillColor(hex_color(accent, 0.16))
                self.c.rect(LEFT, y_bot, content_right - LEFT, row_h, fill=1, stroke=0)

            self.c.setFillColor(ink if not outside else INK_FAINT)
            self.c.setFont("Serif-Bold", 13)
            self.c.drawString(LEFT + 0.4 * mm, y_top - 6.6 * mm, str(d.day))
            self.c.setFont("JP", 6.2)
            self.c.drawString(LEFT + 0.6 * mm, y_top - 11.2 * mm, WEEKDAYS_JP_MON[i])
            self.c.setFont("Sans", 5)
            self.c.setFillColor(ink if not outside else INK_FAINT)
            self.c.drawString(LEFT + 5.4 * mm, y_top - 10.9 * mm, WEEKDAYS_MON_SHORT[i])

            # círculo para marcar o dia
            self.c.setStrokeColor(ink if not outside else INK_FAINT)
            self.c.setLineWidth(0.4)
            self.c.circle(LEFT + 11.6 * mm, y_top - 8.4 * mm, 1.35 * mm, stroke=1, fill=0)

            grid_x = LEFT + label_w
            grid_w = content_right - grid_x
            grid_h = row_h - 0.35 * mm
            self.draw_graph(grid_x, y_bot + 0.15 * mm, grid_w, grid_h, step=3.15 * mm, accent=accent)

            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.35)
            self.c.line(LEFT, y_bot, content_right, y_bot)
            self.c.setStrokeColor(hex_color(accent, 0.55))
            self.c.setLineWidth(0.3)
            self.c.line(LEFT + label_w, y_bot, LEFT + label_w, y_top)

        self.new_page()

    def weekly_right(self, week: list[date], month: int) -> None:
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)
        content_right = PAGE_W - RIGHT
        self.draw_graph(
            LEFT,
            BOTTOM,
            content_right - LEFT,
            PAGE_H - TOP - BOTTOM,
            step=3.4 * mm,
            accent=accent,
        )

        cal_size = 28.5 * mm
        days_here = {d.day for d in week if d.month == month + 1 and d.year == self.year}
        self.mini_calendar(
            content_right - cal_size,
            BOTTOM + 29.5 * mm,
            self.year,
            month,
            size=cal_size,
            highlight_days=days_here,
            compact=True,
        )
        self.new_page()

    def monthly_page(self, month: int, side: str) -> None:
        """side: 'left' dias 1–15, 'right' 16–fim. Cada folha tem o mini calendário."""
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)

        days_in_month = calendar.monthrange(self.year, month + 1)[1]
        if side == "left":
            days = list(range(1, min(15, days_in_month) + 1))
        else:
            days = list(range(16, days_in_month + 1))

        content_right = PAGE_W - RIGHT
        header_top = PAGE_H - TOP

        # quadradinho inicial — calendário do mês com dias da semana
        mini_size = 32 * mm
        mini_h = self.mini_calendar(LEFT, header_top, self.year, month, size=mini_size)

        # título ao lado do quadradinho
        tx = LEFT + mini_size + 3.2 * mm
        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 13)
        self.c.drawString(tx, header_top - 6.2 * mm, MONTHS_PT[month])
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("JP", 8)
        self.c.drawString(tx, header_top - 11.2 * mm, MONTHS_JP[month])
        self.c.setFont("Serif", 8)
        self.c.drawString(tx, header_top - 16.5 * mm, str(self.year))
        self.c.setFont("Sans", 6)
        self.c.setFillColor(INK_FAINT)
        self.c.drawString(tx, header_top - 21.5 * mm, "1–15" if side == "left" else f"16–{days_in_month}")

        # lista de dias
        list_top = header_top - mini_h - 3.2 * mm
        list_bot = BOTTOM + 1.5 * mm
        n = max(len(days), 1)
        row_h = (list_top - list_bot) / max(n, 15)

        for i, day in enumerate(days):
            y_top = list_top - i * row_h
            y_bot = y_top - row_h
            d = date(self.year, month + 1, day)
            wd = d.weekday()  # 0=seg
            is_sun = wd == 6
            # nome do dia em português curto
            short = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"][wd]

            # fundo suave no domingo
            if is_sun:
                self.c.setFillColor(hex_color(accent, 0.18))
                self.c.roundRect(LEFT, y_bot + 0.4 * mm, content_right - LEFT, row_h - 0.5 * mm, 0.6 * mm, fill=1, stroke=0)

            self.c.setFillColor(INK if not is_sun else hex_color("#8C5A5A"))
            self.c.setFont("Serif-Bold", 9)
            self.c.drawRightString(LEFT + 6.2 * mm, y_bot + row_h / 2 - 1.2 * mm, str(day))
            self.c.setFont("Sans", 5)
            self.c.setFillColor(INK_SOFT)
            self.c.drawString(LEFT + 7.4 * mm, y_bot + row_h / 2 - 1.0 * mm, short)

            # linhas de escrita
            self.c.setStrokeColor(RULE_SOFT)
            self.c.setLineWidth(0.25)
            line_x0 = LEFT + 16.5 * mm
            line_x1 = content_right
            mid = y_bot + row_h * 0.42
            self.c.line(line_x0, mid, line_x1, mid)
            if row_h > 6.4 * mm:
                self.c.line(line_x0, y_bot + row_h * 0.72, line_x1, y_bot + row_h * 0.72)

            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.3)
            self.c.line(LEFT, y_bot, content_right, y_bot)

        self.new_page()

    def daily_page(self, d: date) -> None:
        month = d.month - 1
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)

        content_right = PAGE_W - RIGHT
        weekday = d.weekday()  # 0=seg … 6=dom
        # datetime: Monday=0; WEEKDAYS_FULL is Sunday-first
        sunday_index = (weekday + 1) % 7
        jp_day = WEEKDAYS_JP[sunday_index]

        # cabeçalho
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Sans", 6)
        wd_label = WEEKDAYS_FULL[sunday_index]
        self.c.drawString(LEFT, PAGE_H - TOP - 3.2 * mm, wd_label)
        wd_w = self.c.stringWidth(wd_label, "Sans", 6)
        self.c.setFont("JP", 7)
        self.c.drawString(LEFT + wd_w + 2.2 * mm, PAGE_H - TOP - 3.35 * mm, jp_day)

        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 22)
        self.c.drawString(LEFT, PAGE_H - TOP - 12.8 * mm, f"{d.day:02d}")
        self.c.setFont("Serif", 8)
        self.c.setFillColor(INK_SOFT)
        self.c.drawString(LEFT + 16 * mm, PAGE_H - TOP - 11.6 * mm, MONTHS_PT[month])
        self.c.setFont("JP", 6.5)
        self.c.drawString(LEFT + 16 * mm, PAGE_H - TOP - 15.4 * mm, f"{MONTHS_JP[month]}  ·  {self.year}")

        # mini calendário do mês no canto, destacando o dia
        mini_size = 24.5 * mm
        mini_h = self.mini_calendar(
            content_right - mini_size,
            PAGE_H - TOP,
            self.year,
            month,
            size=mini_size,
            highlight=d.day,
        )

        self.c.setStrokeColor(hex_color(accent, 0.95))
        self.c.setLineWidth(0.6)
        hours_top = PAGE_H - TOP - mini_h - 3.0 * mm
        self.c.line(LEFT, hours_top + 2.2 * mm, content_right, hours_top + 2.2 * mm)

        hours_bot = BOTTOM + 1.2 * mm
        row_h = (hours_top - hours_bot) / 24
        hour_col = 7.4 * mm

        for i, hour in enumerate(HOURS):
            y = hours_top - (i + 1) * row_h
            if hour in (6, 12, 18, 0):
                self.c.setFillColor(hex_color(accent, 0.10))
                self.c.rect(LEFT, y, content_right - LEFT, row_h, fill=1, stroke=0)
            self.c.setFillColor(INK_SOFT)
            self.c.setFont("Sans", 5.4)
            self.c.drawRightString(LEFT + hour_col - 1.6 * mm, y + row_h / 2 - 1.4 * mm, hour_label(hour))
            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.28 if hour not in (12, 0) else 0.5)
            self.c.line(LEFT, y, content_right, y)

        self.c.setStrokeColor(hex_color(accent, 0.7))
        self.c.setLineWidth(0.4)
        self.c.line(LEFT + hour_col, hours_bot, LEFT + hour_col, hours_top)
        self.new_page()

    def graph_page(self, index: int, total: int = 10, last: bool = False) -> None:
        accent = MONTH_PASTELS[2]
        self.paint_paper(accent)
        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 9)
        self.c.drawString(LEFT, PAGE_H - TOP - 4.0 * mm, "Notas")
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Sans", 6)
        self.c.drawRightString(PAGE_W - 4.2 * mm, PAGE_H - TOP - 3.6 * mm, f"{index + 1} / {total}")

        grid_top = PAGE_H - TOP - 6.8 * mm
        grid_bot = BOTTOM
        grid_left = LEFT
        grid_right = PAGE_W - 4.2 * mm
        n_cols = 22
        n_rows = 31
        step_x = (grid_right - grid_left) / n_cols
        step_y = (grid_top - grid_bot) / n_rows

        for row in range(n_rows + 1):
            y = grid_top - row * step_y
            if row % 5 == 0:
                self.c.setStrokeColor(hex_color(MONTH_PASTELS[5], 0.8))
                self.c.setLineWidth(0.35)
            else:
                self.c.setStrokeColor(hex_color(MONTH_PASTELS[2], 0.5))
                self.c.setLineWidth(0.2)
            self.c.line(grid_left, y, grid_right, y)

        for col in range(n_cols + 1):
            x = grid_left + col * step_x
            if col % 5 == 0:
                self.c.setStrokeColor(hex_color(MONTH_PASTELS[5], 0.8))
                self.c.setLineWidth(0.35)
            else:
                self.c.setStrokeColor(hex_color(MONTH_PASTELS[2], 0.5))
                self.c.setLineWidth(0.2)
            self.c.line(x, grid_bot, x, grid_top)
        if not last:
            self.new_page()

    def build(self) -> None:
        self.cover()
        self.year_overview()
        self.personal_page()
        weeks = weeks_of_year(self.year)
        for i, week in enumerate(weeks):
            self.weekly_spread(week, i, len(weeks))
        for month in range(12):
            self.monthly_page(month, "left")
            self.monthly_page(month, "right")
        current = date(self.year, 1, 1)
        end = date(self.year, 12, 31)
        while current <= end:
            self.daily_page(current)
            current += timedelta(days=1)
        for i in range(10):
            self.graph_page(i, last=(i == 9))
        self.save()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera um techō A6 para imprimir.")
    parser.add_argument("year", nargs="?", type=int, default=YEAR, help="Ano (padrão: 2027)")
    parser.add_argument(
        "--nome",
        default=DEFAULT_TITLE,
        help='Nome na capa. Se omitido, usa o padrão "Techō".',
    )
    parser.add_argument("-o", "--output", type=Path, help="Caminho do PDF de saída")
    args = parser.parse_args()
    year = args.year
    title = (args.nome or DEFAULT_TITLE).strip() or DEFAULT_TITLE
    out = args.output or (Path(__file__).resolve().parent / f"techo-{year}-A6.pdf")
    register_fonts()
    print(f"Gerando {out.name} ({year}, A6, capa: {title})…")
    Techo(out, year, title=title).build()
    public = Path(__file__).resolve().parent / "public"
    if public.is_dir() and out.resolve() != (public / out.name).resolve():
        public.mkdir(exist_ok=True)
        shutil.copy2(out, public / out.name)
    print(f"Pronto: {out}")


if __name__ == "__main__":
    main()
