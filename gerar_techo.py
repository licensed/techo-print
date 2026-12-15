#!/usr/bin/env python3
"""Gera um techō B6, A5 ou A6 na paleta da marca IFPE (verde, vermelho, preto)."""

from __future__ import annotations

import argparse
import base64
import calendar
import io
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import ifpe_logos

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
ASSETS = Path(__file__).resolve().parent / "assets"
LOGO_VERTICAL = ASSETS / "ifpe-logo-vertical.png"
LOGO_HORIZONTAL = ASSETS / "ifpe-logo-horizontal.png"

LEFT = 4.6 * mm
RIGHT = 5.8 * mm  # espaço das abas
TOP = 4.2 * mm
BOTTOM = 3.8 * mm

TAB_W = 4.2 * mm
TAB_H = 10.2 * mm
TAB_GAP = 0.35 * mm
TAB_TOP = PAGE_H - 11 * mm
DEFAULT_TITLE = "Techō"

# Manual de Aplicação da Marca do IFPE (2015): verde, vermelho, preto.
IFPE_GREEN = "#2F9E41"
IFPE_RED = "#CD191E"
IFPE_BLACK = "#000000"

SUNDAY_RED = HexColor(IFPE_RED)

PAPER = HexColor("#F3F6F1")
INK = HexColor(IFPE_BLACK)
INK_SOFT = HexColor("#3D4F40")
INK_FAINT = HexColor("#8A9B8E")
RULE = HexColor("#C5D8C8")
RULE_SOFT = HexColor("#DCE8DD")
TAB_DARK = HexColor(IFPE_BLACK)
COVER_INK = HexColor(IFPE_BLACK)

MONTH_PASTELS = [
    IFPE_GREEN if i % 2 == 0 else IFPE_RED for i in range(12)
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
        colors = [IFPE_GREEN, IFPE_RED, IFPE_GREEN, IFPE_BLACK]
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

    def logo_reader(self, path: Path, b64: str) -> ImageReader:
        if path.is_file():
            return ImageReader(str(path))
        return ImageReader(io.BytesIO(base64.b64decode(b64)))

    def opaque_logo_reader(self, path: Path, b64: str) -> ImageReader:
        """Logo RGB opaca, colada no creme do papel — sem canal alpha."""
        raw = path.read_bytes() if path.is_file() else base64.b64decode(b64)
        mark = Image.open(io.BytesIO(raw)).convert("RGBA")
        cream = (
            int(round(PAPER.red * 255)),
            int(round(PAPER.green * 255)),
            int(round(PAPER.blue * 255)),
        )
        plate = Image.new("RGB", mark.size, cream)
        plate.paste(mark, mask=mark.getchannel("A"))
        buf = io.BytesIO()
        plate.save(buf, format="PNG")
        buf.seek(0)
        return ImageReader(buf)

    def draw_png(self, reader: ImageReader, cx: float, y: float, width: float) -> float:
        """Desenha um PNG com transparência, centrado em cx, base em y. Devolve a altura."""
        iw, ih = reader.getSize()
        height = width * (ih / float(iw))
        self.c.drawImage(
            reader,
            cx - width / 2,
            y,
            width=width,
            height=height,
            mask="auto",
            preserveAspectRatio=True,
        )
        return height

    def cream_veil(self, x: float, y: float, w: float, h: float, r: float, alpha: float = 0.50) -> None:
        # alpha só no véu — restoreState evita vazar transparência para a logo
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
        self.c.setStrokeColor(hex_color(IFPE_GREEN, 0.95))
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
        self.c.drawString(LEFT + 1.2 * mm, 18 * mm, self.paper_caption)
        self.c.setFont("JP", 8)
        self.c.setFillColor(INK_SOFT)
        self.c.drawString(LEFT + 1.2 * mm, 12.2 * mm, "日々是好日")

        # logo vertical pequena no canto inferior direito (sem Campus Barreiros)
        # véu creme opaco; a marca em si vai RGB, sem transparência
        logo_v = self.opaque_logo_reader(LOGO_VERTICAL, ifpe_logos.VERTICAL)
        logo_w = 13.5 * mm
        iw, ih = logo_v.getSize()
        logo_h = logo_w * (ih / float(iw))
        x = PAGE_W - 5.2 * mm - logo_w
        y = 5.4 * mm
        pad = 1.1 * mm
        self.cream_veil(x - pad, y - pad, logo_w + 2 * pad, logo_h + 2 * pad, 1.0 * mm, alpha=1.0)
        self.c.drawImage(
            logo_v,
            x,
            y,
            width=logo_w,
            height=logo_h,
            preserveAspectRatio=True,
        )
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

    def draw_icon_glass(self, cx: float, cy: float, size: float, color: Color) -> None:
        s = size
        self.c.setStrokeColor(color)
        self.c.setLineWidth(0.35)
        p = self.c.beginPath()
        p.moveTo(cx - 0.38 * s, cy + 0.42 * s)
        p.lineTo(cx + 0.38 * s, cy + 0.42 * s)
        p.lineTo(cx + 0.26 * s, cy - 0.45 * s)
        p.lineTo(cx - 0.26 * s, cy - 0.45 * s)
        p.close()
        self.c.drawPath(p, stroke=1, fill=0)
        self.c.line(cx - 0.22 * s, cy + 0.05 * s, cx + 0.22 * s, cy + 0.05 * s)

    def draw_icon_dumbbell(self, cx: float, cy: float, size: float, color: Color) -> None:
        s = size
        self.c.setStrokeColor(color)
        self.c.setFillColor(color)
        self.c.setLineWidth(0.55)
        self.c.line(cx - 0.38 * s, cy, cx + 0.38 * s, cy)
        self.c.setLineWidth(0.35)
        self.c.roundRect(cx - 0.58 * s, cy - 0.28 * s, 0.2 * s, 0.56 * s, 0.3, fill=0, stroke=1)
        self.c.roundRect(cx + 0.38 * s, cy - 0.28 * s, 0.2 * s, 0.56 * s, 0.3, fill=0, stroke=1)
        self.c.circle(cx - 0.38 * s, cy, 0.16 * s, stroke=1, fill=0)
        self.c.circle(cx + 0.38 * s, cy, 0.16 * s, stroke=1, fill=0)

    def draw_icon_book(self, cx: float, cy: float, size: float, color: Color) -> None:
        s = size
        self.c.setStrokeColor(color)
        self.c.setLineWidth(0.35)
        p = self.c.beginPath()
        p.moveTo(cx, cy - 0.38 * s)
        p.lineTo(cx - 0.46 * s, cy - 0.18 * s)
        p.lineTo(cx - 0.46 * s, cy + 0.4 * s)
        p.lineTo(cx, cy + 0.2 * s)
        p.lineTo(cx + 0.46 * s, cy + 0.4 * s)
        p.lineTo(cx + 0.46 * s, cy - 0.18 * s)
        p.close()
        self.c.drawPath(p, stroke=1, fill=0)
        self.c.line(cx, cy - 0.38 * s, cx, cy + 0.2 * s)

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
        label_w = 21.2 * mm
        habits = [
            ("Água", self.draw_icon_glass),
            ("Exercício", self.draw_icon_dumbbell),
            ("Estudo", self.draw_icon_book),
        ]

        for i, d in enumerate(week):
            y_top = band_top - i * row_h
            y_bot = y_top - row_h
            is_sun = d.weekday() == 6
            ink = SUNDAY_RED if is_sun else INK
            color = ink if d.year == self.year else INK_FAINT

            if is_sun:
                self.c.setFillColor(hex_color(accent, 0.16))
                self.c.rect(LEFT, y_bot, content_right - LEFT, row_h, fill=1, stroke=0)

            self.c.setFillColor(color)
            self.c.setFont("Serif-Bold", 11)
            self.c.drawString(LEFT + 0.5 * mm, y_top - 5.0 * mm, str(d.day))
            self.c.setFont("JP", 5.4)
            self.c.drawString(LEFT + 0.5 * mm, y_top - 8.4 * mm, WEEKDAYS_JP_MON[i])
            self.c.setFont("Sans", 4.5)
            self.c.drawString(LEFT + 4.6 * mm, y_top - 8.2 * mm, WEEKDAYS_MON_SHORT[i])

            span = label_w - 1.6 * mm
            for j, (name, icon) in enumerate(habits):
                hx = LEFT + 0.8 * mm + (j + 0.5) * (span / 3)
                cy_dot = y_bot + 6.6 * mm
                self.c.setStrokeColor(color)
                self.c.setLineWidth(0.4)
                self.c.circle(hx, cy_dot, 1.05 * mm, stroke=1, fill=0)
                icon(hx, cy_dot - 3.35 * mm, 2.55 * mm, color)
                self.c.setFillColor(color)
                self.c.setFont("Sans", 2.9)
                self.c.drawCentredString(hx, y_bot + 0.55 * mm, name)

            grid_x = LEFT + label_w
            self.draw_graph(
                grid_x,
                y_bot + 0.15 * mm,
                content_right - grid_x,
                row_h - 0.35 * mm,
                step=3.15 * mm,
                accent=accent,
            )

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
        self.draw_graph(
            LEFT,
            BOTTOM,
            PAGE_W - RIGHT - LEFT,
            PAGE_H - TOP - BOTTOM,
            step=3.4 * mm,
            accent=accent,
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
        weeks = weeks_of_year(self.year)
        for i, week in enumerate(weeks):
            self.weekly_spread(week, i, len(weeks))
        self.checkoff_365()
        current = date(self.year, 1, 1)
        end = date(self.year, 12, 31)
        while current <= end:
            self.daily_page(current)
            current += timedelta(days=1)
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
