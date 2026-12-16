#!/usr/bin/env python3
"""Gera um techō B6, A5 ou A6 para imprimir, no espírito Hobonichi / Kinbor."""

from __future__ import annotations

import argparse
import calendar
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

YEAR = 2027
# Layout desenhado em A6; os outros tamanhos só escalam o canvas.
PAGE_W = 105 * mm
PAGE_H = 148 * mm
PAGE_B6_W = 125 * mm
PAGE_B6_H = 176 * mm
PAGE_A5_W = 148 * mm
PAGE_A5_H = 210 * mm
DEFAULT_SIZE = "b6"
SIZE_INFO = {
    "a6": {
        "label": "A6",
        "dims": "105 × 148 mm",
        "pagesize": (PAGE_W, PAGE_H),
        "scale_x": 1.0,
        "scale_y": 1.0,
    },
    "b6": {
        "label": "B6",
        "dims": "125 × 176 mm",
        "pagesize": (PAGE_B6_W, PAGE_B6_H),
        "scale_x": PAGE_B6_W / PAGE_W,
        "scale_y": PAGE_B6_H / PAGE_H,
    },
    "a5": {
        "label": "A5",
        "dims": "148 × 210 mm",
        "pagesize": (PAGE_A5_W, PAGE_A5_H),
        "scale_x": PAGE_A5_W / PAGE_W,
        "scale_y": PAGE_A5_H / PAGE_H,
    },
}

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

# Debian/Ubuntu: /usr/share/fonts/truetype/...
# Arch:          /usr/share/fonts/noto, /usr/share/fonts/TTF, /usr/share/fonts/wenquanyi
# Fedora:        /usr/share/fonts/google-noto, /usr/share/fonts/dejavu
FONT_ROOTS = [
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path.home() / ".local/share/fonts",
    Path.home() / ".fonts",
]

FONT_FILES = {
    "Serif": [
        "NotoSerifDisplay-Regular.ttf",
        "NotoSerif-Regular.ttf",
        "DejaVuSerif.ttf",
        "LiberationSerif-Regular.ttf",
        "FreeSerif.ttf",
    ],
    "Serif-Bold": [
        "NotoSerifDisplay-Bold.ttf",
        "NotoSerif-Bold.ttf",
        "DejaVuSerif-Bold.ttf",
        "LiberationSerif-Bold.ttf",
        "FreeSerifBold.ttf",
    ],
    "Serif-Italic": [
        "NotoSerifDisplay-Italic.ttf",
        "NotoSerif-Italic.ttf",
        "DejaVuSerif-Italic.ttf",
        "LiberationSerif-Italic.ttf",
        "FreeSerifItalic.ttf",
    ],
    "Sans": [
        "NotoSans-Regular.ttf",
        "DejaVuSans.ttf",
        "LiberationSans-Regular.ttf",
        "FreeSans.ttf",
    ],
    "Sans-Bold": [
        "NotoSans-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "LiberationSans-Bold.ttf",
        "FreeSansBold.ttf",
    ],
}

FC_MATCH = {
    "Serif": ["Noto Serif Display:style=Regular", "Noto Serif:style=Regular", "DejaVu Serif"],
    "Serif-Bold": ["Noto Serif Display:style=Bold", "Noto Serif:style=Bold", "DejaVu Serif:style=Bold"],
    "Serif-Italic": [
        "Noto Serif Display:style=Italic",
        "Noto Serif:style=Italic",
        "DejaVu Serif:style=Italic",
    ],
    "Sans": ["Noto Sans:style=Regular", "DejaVu Sans"],
    "Sans-Bold": ["Noto Sans:style=Bold", "DejaVu Sans:style=Bold"],
}

JP_FILES = [
    "wqy-microhei.ttc",
    "NotoSansCJK-Regular.ttc",
    "NotoSansCJKjp-Regular.otf",
    "NotoSansCJK-Regular.otf",
    "NotoSerifCJK-Regular.ttc",
    "NotoSerifCJKjp-Regular.otf",
    "DroidSansFallbackFull.ttf",
    "SourceHanSansJP-Regular.otf",
    "SourceHanSans-Regular.otf",
]

JP_FC = [
    "WenQuanYi Micro Hei",
    "Noto Sans CJK JP:style=Regular",
    "Noto Sans CJK:style=Regular",
    "Source Han Sans JP:style=Regular",
]

_FONT_INDEX: dict[str, Path] | None = None


def _font_index() -> dict[str, Path]:
    """Mapa nome-do-arquivo (minúsculo) → caminho, em /usr/share/fonts e pastas do usuário."""
    global _FONT_INDEX
    if _FONT_INDEX is not None:
        return _FONT_INDEX
    index: dict[str, Path] = {}
    for root in FONT_ROOTS:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() in {".ttf", ".otf", ".ttc"} and path.is_file():
                index.setdefault(path.name.lower(), path)
    _FONT_INDEX = index
    return index


def _fc_match(query: str) -> Path | None:
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{file}", query],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (FileNotFoundError, subprocess.CalledProcessError, OSError):
        return None
    if not out:
        return None
    path = Path(out)
    return path if path.is_file() else None


def pick_font(role: str) -> Path:
    names = FONT_FILES[role]
    index = _font_index()
    for name in names:
        found = index.get(name.lower())
        if found:
            return found
    for query in FC_MATCH.get(role, []):
        found = _fc_match(query)
        if found:
            return found
    raise FileNotFoundError(
        f"Nenhuma fonte para {role}. Procurei {names} em {FONT_ROOTS}. "
        "No Arch: pacman -S noto-fonts ttf-dejavu noto-fonts-cjk wqy-microhei"
    )


def pick_jp_font() -> tuple[Path, int]:
    index = _font_index()
    for name in JP_FILES:
        found = index.get(name.lower())
        if found:
            return found, 0
    for query in JP_FC:
        found = _fc_match(query)
        if found:
            return found, 0
    raise FileNotFoundError(
        "Fonte japonesa (WenQuanYi / Noto CJK / Source Han) não encontrada. "
        "No Arch: pacman -S noto-fonts-cjk wqy-microhei"
    )


def normalize_size(value: str) -> str:
    key = (value or DEFAULT_SIZE).strip().lower()
    if key not in SIZE_INFO:
        raise argparse.ArgumentTypeError("tamanho deve ser B6, A5 ou A6")
    return key


def add_paper_size_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--tamanho",
        default=DEFAULT_SIZE,
        type=normalize_size,
        choices=sorted(SIZE_INFO),
        metavar="B6|A5|A6",
        help="Tamanho da página: b6 (125 × 176 mm), a5 (148 × 210 mm) ou a6 (105 × 148 mm). Padrão: b6.",
    )


def hex_color(value: str, alpha: float = 1.0) -> Color:
    base = HexColor(value)
    if alpha >= 0.999:
        return base
    return Color(base.red, base.green, base.blue, alpha=alpha)


def register_fonts() -> None:
    chosen: dict[str, Path] = {}
    for name in FONT_FILES:
        path = pick_font(name)
        chosen[name] = path
        pdfmetrics.registerFont(TTFont(name, str(path)))
    jp_path, sub = pick_jp_font()
    chosen["JP"] = jp_path
    pdfmetrics.registerFont(TTFont("JP", str(jp_path), subfontIndex=sub))
    summary = ", ".join(f"{k}={v}" for k, v in chosen.items())
    print(f"Fontes: {summary}")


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
    def __init__(
        self,
        path: Path,
        year: int = YEAR,
        title: str = DEFAULT_TITLE,
        size: str = DEFAULT_SIZE,
    ) -> None:
        self.year = year
        self.title = (title or DEFAULT_TITLE).strip() or DEFAULT_TITLE
        self.path = path
        self.size_key = normalize_size(size)
        info = SIZE_INFO[self.size_key]
        self.size_label = info["label"]
        self.size_dims = info["dims"]
        self.scale_x = info["scale_x"]
        self.scale_y = info["scale_y"]
        self.c = canvas.Canvas(str(path), pagesize=info["pagesize"])
        self.c.setTitle(f"{self.title} {year}")
        self.c.setAuthor(self.title)
        self.c.setSubject(f"Agenda {self.size_label} · {year}")
        self._apply_scale()

    @property
    def paper_caption(self) -> str:
        return f"{self.size_label}  ·  {self.size_dims}"

    def _needs_scale(self) -> bool:
        return self.scale_x != 1.0 or self.scale_y != 1.0

    def _apply_scale(self) -> None:
        if self._needs_scale():
            self.c.saveState()
            self.c.scale(self.scale_x, self.scale_y)

    def save(self) -> None:
        if self._needs_scale():
            self.c.restoreState()
        self.c.save()

    def new_page(self) -> None:
        if self._needs_scale():
            self.c.restoreState()
        self.c.showPage()
        self._apply_scale()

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

    def cream_veil(self, x: float, y: float, w: float, h: float, r: float, alpha: float = 0.50) -> None:
        self.c.saveState()
        self.c.setFillColor(Color(PAPER.red, PAPER.green, PAPER.blue, alpha=alpha))
        self.c.roundRect(x, y, w, h, r, fill=1, stroke=0)
        self.c.restoreState()

    def cover(self) -> None:
        self.paint_paper()
        self.draw_seigaiha()

        cx = PAGE_W / 2
        title_size = self.fit_title_size(self.title, 46 * mm, max_size=22, min_size=11)
        year_size = 16
        kanji_size = 7
        motto_size = 7
        motto_lines = ("Work hard.", "Dream big.", "Never give up.")
        motto_lead = 3.6 * mm
        kanji_y = 92.4 * mm
        title_y = 84.2 * mm
        rule_y = 81.4 * mm
        year_y = 73.6 * mm
        motto_y = 65.4 * mm

        kanji_w = self.c.stringWidth("手帳", "JP", kanji_size)
        title_w = self.c.stringWidth(self.title, "Serif-Bold", title_size)
        year_w = self.c.stringWidth(str(self.year), "Serif", year_size)
        motto_w = max(self.c.stringWidth(line, "Serif-Italic", motto_size) for line in motto_lines)
        block_w = max(kanji_w, title_w, year_w, motto_w)
        pad_x = 2.8 * mm
        veil_w = block_w + 2 * pad_x
        veil_top = kanji_y + kanji_size * 0.82 + 1.7 * mm
        veil_bot = motto_y - 2 * motto_lead - 1.2 * mm
        self.cream_veil(cx - veil_w / 2, veil_bot, veil_w, veil_top - veil_bot, 1.4 * mm)

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("JP", kanji_size)
        self.c.drawCentredString(cx, kanji_y, "手帳")

        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", title_size)
        self.c.drawCentredString(cx, title_y, self.title)

        rule_half = title_w / 2 + 1.2 * mm
        self.c.setStrokeColor(hex_color(MONTH_PASTELS[5], 0.9))
        self.c.setLineWidth(0.5)
        self.c.line(cx - rule_half, rule_y, cx + rule_half, rule_y)

        self.c.setFillColor(INK)
        self.c.setFont("Serif", year_size)
        self.c.drawCentredString(cx, year_y, str(self.year))

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Serif-Italic", motto_size)
        for i, line in enumerate(motto_lines):
            self.c.drawCentredString(cx, motto_y - i * motto_lead, line)

        self.c.setFont("Sans", 6)
        self.c.drawCentredString(cx, 18 * mm, self.paper_caption)
        self.c.setFont("JP", 8)
        self.c.setFillColor(INK_SOFT)
        self.c.drawCentredString(cx, 12.2 * mm, "日々是好日")
        self.new_page()

    def year_overview(self, year: int | None = None) -> None:
        """Uma página: 3 meses por linha, 12 meses no ano."""
        year = self.year if year is None else year
        self.paint_paper(MONTH_PASTELS[5])
        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 12)
        self.c.drawString(LEFT, PAGE_H - TOP - 4.2 * mm, str(year))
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
                year,
                month,
                size=cal_size,
                compact=True,
            )
        self.new_page()

    def monthly_page(self, month: int) -> None:
        """Uma folha mensal: calendário + prioridades, tarefas e datas importantes."""
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)
        content_right = PAGE_W - RIGHT
        content_w = content_right - LEFT

        self.c.setFillColor(INK)
        self.c.setFont("Sans", 7)
        self.c.drawString(LEFT, PAGE_H - TOP - 3.8 * mm, str(self.year))
        self.c.setFont("Sans-Bold", 8)
        self.c.drawRightString(content_right, PAGE_H - TOP - 3.8 * mm, MONTHS_PT[month].upper())

        header_y = PAGE_H - TOP - 5.6 * mm
        self.c.setStrokeColor(INK)
        self.c.setLineWidth(0.5)
        self.c.line(LEFT, header_y, content_right, header_y)

        wd_h = 3.6 * mm
        cal_top = header_y - wd_h
        notes_h = 46.5 * mm
        cal_bot = BOTTOM + notes_h
        cols = 7
        rows = 6
        cell_w = content_w / cols
        cell_h = (cal_top - cal_bot) / rows

        for i, wd in enumerate(WEEKDAYS_PT_SUN):
            self.c.setFillColor(SUNDAY_RED if i == 0 else INK_SOFT)
            self.c.setFont("Sans-Bold", 4.4)
            self.c.drawCentredString(LEFT + (i + 0.5) * cell_w, header_y - 2.7 * mm, wd)

        weeks = month_weeks(self.year, month + 1)
        while len(weeks) < rows:
            weeks.append([None] * cols)

        self.c.setStrokeColor(INK)
        self.c.setLineWidth(0.4)
        self.c.rect(LEFT, cal_bot, content_w, cal_top - cal_bot, fill=0, stroke=1)
        for col in range(1, cols):
            x = LEFT + col * cell_w
            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.28)
            self.c.line(x, cal_bot, x, cal_top)
        for row in range(1, rows):
            y = cal_top - row * cell_h
            self.c.setStrokeColor(INK)
            self.c.setLineWidth(0.4)
            self.c.line(LEFT, y, content_right, y)

        for r, week in enumerate(weeks[:rows]):
            for col, day in enumerate(week):
                if not day:
                    continue
                x = LEFT + col * cell_w
                y_top = cal_top - r * cell_h
                is_sun = col == 0
                self.c.setFillColor(SUNDAY_RED if is_sun else INK)
                self.c.setFont("Sans", 5.2)
                self.c.drawRightString(x + cell_w - 0.9 * mm, y_top - 3.2 * mm, f"{day:02d}")

        # bloco de notas embaixo, no espírito da referência
        notes_top = cal_bot - 2.4 * mm
        mid_gap = 2.8 * mm
        left_w = content_w * 0.48
        right_x = LEFT + left_w + mid_gap
        right_w = content_right - right_x
        line_h = 3.85 * mm

        self.c.setFillColor(INK)
        self.c.setFont("Sans-Bold", 6)
        self.c.drawString(LEFT, notes_top - 0.2 * mm, "Prioridades")
        prio_lines = 4
        prio_top = notes_top - 1.1 * mm
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.28)
        for i in range(1, prio_lines + 1):
            y = prio_top - i * line_h
            self.c.line(LEFT, y, LEFT + left_w, y)

        dates_top = prio_top - prio_lines * line_h - 3.4 * mm
        self.c.setFillColor(INK)
        self.c.setFont("Sans-Bold", 6)
        self.c.drawString(LEFT, dates_top - 0.2 * mm, "Datas importantes")
        dates_line_top = dates_top - 1.1 * mm
        n_date_lines = max(3, int((dates_line_top - BOTTOM - 0.4 * mm) / line_h))
        gutter = LEFT + 7.2 * mm
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.28)
        for i in range(1, n_date_lines + 1):
            y = dates_line_top - i * line_h
            self.c.line(LEFT, y, LEFT + left_w, y)
        self.c.line(gutter, dates_line_top - n_date_lines * line_h, gutter, dates_line_top - 0.4 * mm)

        self.c.setFillColor(INK)
        self.c.setFont("Sans-Bold", 6)
        self.c.drawString(right_x, notes_top - 0.2 * mm, "Tarefas")
        task_top = notes_top - 1.1 * mm
        n_task = max(4, int((task_top - BOTTOM - 0.4 * mm) / line_h))
        task_gutter = right_x + 4.4 * mm
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.28)
        for i in range(1, n_task + 1):
            y = task_top - i * line_h
            self.c.line(right_x, y, right_x + right_w, y)
        self.c.line(task_gutter, task_top - n_task * line_h, task_gutter, task_top - 0.4 * mm)

        self.new_page()

    def habit_tracker_page(self, month: int) -> None:
        """Uma folha de hábitos ao fim de cada mês, com círculos para os dias."""
        accent = MONTH_PASTELS[month]
        self.paint_paper(accent)
        self.draw_tabs(month)
        content_right = PAGE_W - RIGHT
        content_w = content_right - LEFT
        n_days = calendar.monthrange(self.year, month + 1)[1]

        title = "HÁBITOS"
        self.c.setFillColor(INK)
        self.c.setFont("Sans", 11)
        title_w = self.c.stringWidth(title, "Sans", 11)
        tracking = 1.15 * mm
        total_w = title_w + tracking * (len(title) - 1)
        tx = (LEFT + content_right) / 2 - total_w / 2
        for ch in title:
            self.c.drawString(tx, PAGE_H - TOP - 4.8 * mm, ch)
            tx += self.c.stringWidth(ch, "Sans", 11) + tracking

        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Sans", 5.4)
        month_label = f"MÊS DE {MONTHS_PT[month].upper()}  ·  {self.year}"
        self.c.drawCentredString(
            (LEFT + content_right) / 2,
            PAGE_H - TOP - 9.2 * mm,
            month_label,
        )

        n_habits = 5
        circ_cols = 11
        circ_slots = 33
        block_top = PAGE_H - TOP - 11.4 * mm
        block_bot = BOTTOM
        block_h = (block_top - block_bot) / n_habits
        circ_pitch = 3.7 * mm
        circ_r = 1.55 * mm
        grid_w = circ_cols * circ_pitch
        grid_x0 = content_right - grid_w + circ_pitch / 2

        for slot in range(n_habits):
            y_top = block_top - slot * block_h
            y_bot = y_top - block_h
            self.c.setFillColor(INK)
            self.c.setFont("Sans-Bold", 5.4)
            self.c.drawString(LEFT, y_top - 3.4 * mm, "Hábito:")
            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.28)
            label_right = grid_x0 - circ_pitch * 0.85
            self.c.line(LEFT, y_top - 8.2 * mm, max(LEFT + 28 * mm, label_right), y_top - 8.2 * mm)

            for n in range(1, circ_slots + 1):
                idx = n - 1
                col = idx % circ_cols
                row = idx // circ_cols
                cx = grid_x0 + col * circ_pitch
                cy = y_top - 4.0 * mm - row * (circ_pitch + 0.2 * mm)
                self.c.setStrokeColor(INK_SOFT)
                self.c.setLineWidth(0.35)
                self.c.circle(cx, cy, circ_r, stroke=1, fill=0)
                if n > n_days:
                    continue
                day_date = date(self.year, month + 1, n)
                is_sun = day_date.weekday() == 6
                self.c.setStrokeColor(SUNDAY_RED if is_sun else INK_SOFT)
                self.c.circle(cx, cy, circ_r, stroke=1, fill=0)
                self.c.setFillColor(SUNDAY_RED if is_sun else INK)
                self.c.setFont("Sans", 3.5)
                self.c.drawCentredString(cx, cy - 1.1 * mm, str(n))

            meta_y = y_bot + 1.15 * mm
            self.c.setStrokeColor(INK_SOFT)
            self.c.setLineWidth(0.4)
            self.c.line(LEFT, meta_y - 0.9 * mm, content_right, meta_y - 0.9 * mm)
            self.c.setFillColor(INK)
            self.c.setFont("Sans-Bold", 5)
            self.c.drawString(LEFT, meta_y, "Meta:")
            self.c.drawString(LEFT + content_w * 0.48, meta_y, "Recompensa:")
            self.c.setStrokeColor(RULE)
            self.c.setLineWidth(0.28)
            self.c.line(LEFT + 9.2 * mm, meta_y - 0.35 * mm, LEFT + content_w * 0.45, meta_y - 0.35 * mm)
            self.c.line(
                LEFT + content_w * 0.48 + 18.6 * mm,
                meta_y - 0.35 * mm,
                content_right,
                meta_y - 0.35 * mm,
            )

        self.new_page()

    def checkoff_365(self) -> None:
        """Uma folha para marcar os 365 dias: círculos, triângulos a cada 50."""
        accent = MONTH_PASTELS[5]
        self.paint_paper(accent)
        days = 366 if calendar.isleap(self.year) else 365
        milestones = {50, 100, 150, 200, 250, 300, 350}

        self.c.setFillColor(INK)
        self.c.setFont("Serif-Bold", 10)
        title = "365 dias"
        self.c.drawString(LEFT, PAGE_H - TOP - 4.2 * mm, title)
        title_w = self.c.stringWidth(title, "Serif-Bold", 10)
        self.c.setFillColor(INK_SOFT)
        self.c.setFont("Sans", 6)
        self.c.drawString(
            LEFT + title_w + 2.2 * mm,
            PAGE_H - TOP - 3.8 * mm,
            "páginas de check-off",
        )
        self.c.setFont("Serif-Italic", 5.5)
        self.c.drawRightString(PAGE_W - 4.2 * mm, PAGE_H - TOP - 3.6 * mm, str(self.year))

        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.3)
        self.c.line(LEFT, PAGE_H - TOP - 6.0 * mm, PAGE_W - 4.2 * mm, PAGE_H - TOP - 6.0 * mm)

        cols = 15
        rows = 25
        grid_top = PAGE_H - TOP - 7.2 * mm
        grid_bot = BOTTOM
        grid_left = LEFT
        grid_right = PAGE_W - 4.2 * mm
        cell_w = (grid_right - grid_left) / cols
        cell_h = (grid_top - grid_bot) / rows
        radius = min(cell_w, cell_h) * 0.36

        for n in range(1, days + 1):
            idx = n - 1
            col = idx % cols
            row = idx // cols
            if row >= rows:
                break
            cx = grid_left + (col + 0.5) * cell_w
            cy = grid_top - (row + 0.5) * cell_h
            self.c.setStrokeColor(TAB_DARK if n in milestones else INK_SOFT)
            self.c.setLineWidth(0.55 if n in milestones else 0.35)
            if n in milestones:
                h = radius * 1.25
                p = self.c.beginPath()
                p.moveTo(cx, cy + h)
                p.lineTo(cx - radius * 1.05, cy - 0.62 * h)
                p.lineTo(cx + radius * 1.05, cy - 0.62 * h)
                p.close()
                self.c.drawPath(p, stroke=1, fill=0)
            else:
                self.c.circle(cx, cy, radius, stroke=1, fill=0)
            self.c.setFillColor(INK)
            self.c.setFont("Sans-Bold" if n in milestones else "Sans", 3.6 if n >= 100 else 3.8)
            self.c.drawCentredString(cx, cy - 1.15 * mm, str(n))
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
        for month in range(12):
            self.monthly_page(month)
        self.checkoff_365()
        current = date(self.year, 1, 1)
        end = date(self.year, 12, 31)
        while current <= end:
            self.daily_page(current)
            nxt = current + timedelta(days=1)
            if nxt > end or nxt.month != current.month:
                self.habit_tracker_page(current.month - 1)
            current = nxt
        self.year_overview(self.year + 1)
        for i in range(10):
            self.graph_page(i, last=(i == 9))
        self.save()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera um techō B6, A5 ou A6 para imprimir.")
    parser.add_argument("year", nargs="?", type=int, default=YEAR, help="Ano (padrão: 2027)")
    parser.add_argument(
        "--nome",
        default=DEFAULT_TITLE,
        help='Nome na capa. Se omitido, usa o padrão "Techō".',
    )
    add_paper_size_argument(parser)
    parser.add_argument("-o", "--output", type=Path, help="Caminho do PDF de saída")
    args = parser.parse_args()
    year = args.year
    title = (args.nome or DEFAULT_TITLE).strip() or DEFAULT_TITLE
    size = args.tamanho
    label = SIZE_INFO[size]["label"]
    out = args.output or (Path(__file__).resolve().parent / f"techo-{year}-{label}.pdf")
    register_fonts()
    print(f"Gerando {out.name} ({year}, {label}, capa: {title})…")
    Techo(out, year, title=title, size=size).build()
    public = Path(__file__).resolve().parent / "public"
    if public.is_dir() and out.resolve() != (public / out.name).resolve():
        public.mkdir(exist_ok=True)
        shutil.copy2(out, public / out.name)
    print(f"Pronto: {out}")


if __name__ == "__main__":
    main()
