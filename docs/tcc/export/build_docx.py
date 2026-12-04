"""Exporta o manuscrito no padrão do Manual de TCC do IFTM (Resolução 06/2012)."""

from __future__ import annotations

import re
import struct
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Twips
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "manuscrito.md"
FIGURES = ROOT / "figuras"
OUTPUT = ROOT / "Aquele_Trem.docx"
FONT = "Times New Roman"
MONO = "Courier New"
WIDTH = 16.0
USABLE = 24.7

FONT_FILE = {
    "regular": "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "bold": "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "italic": "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "mono": "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
}
_FONTS = {name: ImageFont.truetype(path, 64) for name, path in FONT_FILE.items()}

TITLE = (
    "Aquele Trem: análise, agrupamento e predição da produção agrícola "
    "municipal de Minas Gerais com aprendizado de máquina e consulta "
    "fundamentada em dados"
)
AUTHOR = "André Luiz Vicente Silva"
ORIENTADOR = "Carlos Magno Queiroz"
COORIENTADOR = "Clarimundo Machado Jr."
COURSE = "[NOME DO CURSO]"


def text_width(text: str, size: float, kind: str = "regular") -> float:
    if not text:
        return 0.0
    pixels = _FONTS[kind].getlength(text) * (size / 64)
    return pixels * 2.54 / 72


def line_height(size: float, spacing: float) -> float:
    if size == 12 and spacing == 1.5:
        points = 18
    elif size == 14 and spacing == 1.5:
        points = 21
    elif size == 12 and spacing == 1.0:
        points = 14
    elif size == 10 and spacing == 1.0:
        points = 12
    else:
        points = size * spacing
    return points * 2.54 / 72


def wrap_count(text: str, size: float, width: float, kind: str = "regular", first_width: float | None = None) -> int:
    words = text.split()
    if not words:
        return 1
    limit = first_width if first_width is not None else width
    lines = 1
    current = ""
    for word in words:
        trial = word if not current else f"{current} {word}"
        if text_width(trial, size, kind) <= limit:
            current = trial
            continue
        lines += 1
        current = word
        limit = width
    return lines


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        handle.read(16)
        width, height = struct.unpack(">II", handle.read(8))
    return width, height


def set_run_font(run, name: str, size: float, *, bold: bool = False, italic: bool = False) -> None:
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    props = run._element.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        props.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), name)
    if not bold:
        for tag in ("w:b", "w:bCs"):
            node = props.find(qn(tag))
            if node is None:
                node = OxmlElement(tag)
                props.append(node)
            node.set(qn("w:val"), "0")


def add_inline(paragraph, text: str, *, size: float = 12, bold: bool = False, italic: bool = False, font: str = FONT) -> None:
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, font, size, bold=True, italic=italic)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, MONO, size, bold=bold, italic=italic)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, font, size, bold=bold, italic=italic)


def apply_spacing(paragraph, *, size: float, spacing: float, before: float = 0, after: float = 0, indent: float = 0, align=WD_ALIGN_PARAGRAPH.JUSTIFY) -> None:
    paragraph.alignment = align
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    fmt.line_spacing = Pt(line_height(size, spacing) * 72 / 2.54)
    fmt.first_line_indent = Cm(indent) if indent > 0 else Cm(0)
    fmt.left_indent = Cm(0)


def border(edge: str, visible: bool) -> OxmlElement:
    node = OxmlElement(f"w:{edge}")
    if visible:
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "8")
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), "000000")
    else:
        node.set(qn("w:val"), "nil")
    return node


def set_cell_borders(cell, *, top: bool = False, bottom: bool = False) -> None:
    props = cell._tc.get_or_add_tcPr()
    existing = props.find(qn("w:tcBorders"))
    if existing is not None:
        props.remove(existing)
    borders = OxmlElement("w:tcBorders")
    borders.append(border("top", top))
    borders.append(border("left", False))
    borders.append(border("bottom", bottom))
    borders.append(border("right", False))
    props.append(borders)


def set_table_width(table, width_cm: float) -> None:
    table.autofit = False
    table.allow_autofit = False
    props = table._tbl.tblPr
    width = props.find(qn("w:tblW"))
    if width is None:
        width = OxmlElement("w:tblW")
        props.append(width)
    width.set(qn("w:type"), "dxa")
    width.set(qn("w:w"), str(int(width_cm * 567)))
    layout = props.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        props.append(layout)
    layout.set(qn("w:type"), "fixed")
    borders = props.find(qn("w:tblBorders"))
    if borders is not None:
        props.remove(borders)
    fresh = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        fresh.append(border(edge, False))
    props.append(fresh)


def page_field(paragraph) -> None:
    run = paragraph.add_run()
    for kind in ("begin", "separate", "end"):
        if kind == "separate":
            instruction = OxmlElement("w:instrText")
            instruction.set(qn("xml:space"), "preserve")
            instruction.text = " PAGE "
            run._r.append(instruction)
        node = OxmlElement("w:fldChar")
        node.set(qn("w:fldCharType"), kind if kind != "separate" else "separate")
        if kind == "begin":
            run._r.append(node)
        elif kind == "end":
            run._r.append(node)
    # The loop above appends begin, then instruction is inserted before separate incorrectly.
    # Rebuild the field in order.
    run._r.clear()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend((begin, instruction, separate, end))
    set_run_font(run, FONT, 12)


def configure_section(section, *, numbered: bool) -> None:
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(3)
    section.bottom_margin = Cm(2)
    section.header_distance = Cm(2)
    section.footer_distance = Cm(1)
    section.different_first_page_header_footer = False
    header = section.header
    header.is_linked_to_previous = False
    paragraph = header.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    apply_spacing(paragraph, size=12, spacing=1.0, align=WD_ALIGN_PARAGRAPH.RIGHT)
    if paragraph.runs:
        paragraph.runs[0].text = ""
    if numbered:
        page_field(paragraph)
    footer = section.footer
    footer.is_linked_to_previous = False
    footer.paragraphs[0].text = ""


def configure_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.font.bold = False
    props = normal.element.get_or_add_rPr()
    fonts = props.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        props.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FONT)
    fmt = normal.paragraph_format
    fmt.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    fmt.line_spacing = Pt(18)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.first_line_indent = Cm(1.25)
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name, bold in (("Heading 1", True), ("Heading 2", False), ("Heading 3", True)):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = Pt(12)
        style.font.bold = bold
        style.font.italic = False
        style.font.color.rgb = RGBColor(0, 0, 0)
        style_props = style.element.get_or_add_rPr()
        style_fonts = style_props.find(qn("w:rFonts"))
        if style_fonts is None:
            style_fonts = OxmlElement("w:rFonts")
            style_props.append(style_fonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            style_fonts.set(qn(attr), FONT)
        style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        style.paragraph_format.line_spacing = Pt(18)
        style.paragraph_format.space_before = Pt(18)
        style.paragraph_format.space_after = Pt(0)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.page_break_before = False
    configure_section(doc.sections[0], numbered=False)
    core = doc.core_properties
    core.author = AUTHOR
    core.title = TITLE
    core.language = "pt-BR"
    core.category = "TCC"
    core.subject = "Manual de normatização de TCC do IFTM, Resolução 06/2012"


class Flow:
    def __init__(self) -> None:
        self.page = 1
        self.used = 0.0
        self.marks: dict[str, int] = {}

    def break_page(self) -> None:
        if self.used <= 0.01:
            return
        self.page += 1
        self.used = 0.0

    def add(self, height: float, mark: str | None = None) -> None:
        if height > USABLE:
            if self.used > 0.05:
                self.break_page()
            if mark:
                self.marks[mark] = self.page
            self.used += height
            while self.used > USABLE:
                self.page += 1
                self.used -= USABLE
            return
        if self.used > 0.05 and self.used + height > USABLE + 0.02:
            self.break_page()
        if mark:
            self.marks[mark] = self.page
        self.used += height


def display_heading(level: int, text: str) -> tuple[str, str]:
    if re.search(r"refer[eê]ncias", text, re.I):
        return "REFERÊNCIAS", "center"
    if re.match(r"ap[eê]ndice", text, re.I):
        letter = "A"
        found = re.search(r"ap[eê]ndice\s+([A-Za-z])", text, re.I)
        if found:
            letter = found.group(1).upper()
        title = re.split(r"\s+[—–-]\s+", text, maxsplit=1)[-1]
        return f"APÊNDICE {letter} – {title}", "center"
    numbered = re.match(r"^(\d+(?:\.\d+)*)\s+(.*)$", text)
    if level == 1 and numbered:
        return f"{numbered.group(1)} {numbered.group(2).upper()}", "primary"
    if level == 2 and numbered:
        return f"{numbered.group(1)} {numbered.group(2).upper()}", "secondary"
    if level == 1:
        return text.upper(), "center"
    if level >= 3:
        return text, "tertiary"
    return text.upper(), "secondary"


def caption_text(raw: str) -> str:
    match = re.match(r"(Figura|Tabela)\s+(\d+)\s+[—–-]\s+(.*)", raw)
    if not match:
        return raw
    kind, number, title = match.groups()
    if kind == "Tabela":
        return f"Tabela {number}. {title}"
    return f"Figura {number}: {title}"


def keyword_line(raw: str) -> str:
    label, body = raw.split(":", 1)
    label = "Keywords" if label.strip().lower().startswith("keyword") else "Palavras-chave"
    parts = [part.strip(" .") for part in re.split(r"\s*;\s*", body.strip()) if part.strip(" .")]
    formatted = ". ".join(part[:1].upper() + part[1:] if part else part for part in parts)
    return f"{label}: {formatted}."


def parse_blocks(text: str) -> list[tuple]:
    body = text.split("# Parecer de revisão", maxsplit=1)[0]
    lines = body.splitlines()
    start = next(index for index, line in enumerate(lines) if line.startswith("# Resumo"))
    blocks: list[tuple] = []
    index = start
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        image = re.match(r"^!\[([^\]]+)\]\(([^)]+)\)\s*$", line.strip())
        if image:
            blocks.append(("image", image.group(1), image.group(2)))
            index += 1
            continue
        if line.startswith("```"):
            language = line[3:].strip()
            index += 1
            chunk: list[str] = []
            while index < len(lines) and not lines[index].startswith("```"):
                chunk.append(lines[index])
                index += 1
            index += 1
            blocks.append(("code", language, chunk))
            continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            blocks.append(("heading", level, line[level:].strip()))
            index += 1
            continue
        chunk = [line]
        index += 1
        while index < len(lines) and lines[index].strip() and not lines[index].startswith(("#", "```")):
            chunk.append(lines[index])
            index += 1
        if chunk[0].lstrip().startswith("|"):
            blocks.append(("table", chunk))
        elif all(re.match(r"^(\d+\.|-)\s+", item) for item in chunk):
            blocks.append(("list", chunk))
        else:
            blocks.append(("para", " ".join(item.strip() for item in chunk)))
    return blocks


def parse_table(lines: list[str]) -> tuple[list[str], list[list[str]], list[str]]:
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
    header, separator, body = rows[0], rows[1], rows[2:]
    aligns = []
    for cell in separator:
        token = cell.replace(" ", "")
        if token.startswith(":") and token.endswith(":"):
            aligns.append("center")
        elif token.endswith(":"):
            aligns.append("right")
        else:
            aligns.append("left")
    width = len(header)
    aligns = (aligns + ["left"] * width)[:width]
    body = [row + [""] * (width - len(row)) for row in body]
    return header, body, aligns


class Thesis:
    def __init__(self, doc: Document | None, pages: dict[str, int] | None) -> None:
        self.doc = doc
        self.flow = Flow()
        self.pages = pages or {}
        self.figures: list[tuple[str, str]] = []
        self.tables: list[tuple[str, str]] = []
        self.last_author: str | None = None

    def page_of(self, mark: str) -> str:
        number = self.pages.get(mark)
        if number is None:
            return "00"
        return f"{number:02d}"

    def blanks(self, count: int) -> None:
        for _ in range(count):
            if self.doc is not None:
                paragraph = self.doc.add_paragraph()
                apply_spacing(paragraph, size=12, spacing=1.5, align=WD_ALIGN_PARAGRAPH.CENTER)
            self.flow.add(line_height(12, 1.5))

    def center(self, text: str, size: float, *, bold: bool = False, spacing: float = 1.5) -> None:
        lines = wrap_count(text, size, WIDTH, "bold" if bold else "regular")
        self.flow.add(lines * line_height(size, spacing))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=size, spacing=spacing, align=WD_ALIGN_PARAGRAPH.CENTER)
        run = paragraph.add_run(text)
        set_run_font(run, FONT, size, bold=bold)

    def body(self, text: str, *, size: float = 12, spacing: float = 1.5, indent: float = 1.25, before: float = 0, mark: str | None = None) -> None:
        first = WIDTH - indent if indent else WIDTH
        lines = wrap_count(text, size, WIDTH, first_width=first)
        height = lines * line_height(size, spacing) + before * 2.54 / 72
        self.flow.add(height, mark)
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(
            paragraph,
            size=size,
            spacing=spacing,
            before=before,
            indent=indent,
            align=WD_ALIGN_PARAGRAPH.JUSTIFY,
        )
        add_inline(paragraph, text, size=size)

    def right_block(self, text: str) -> None:
        width = 8.0
        lines = wrap_count(text, 12, width)
        self.flow.add(lines * line_height(12, 1.0))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=12, spacing=1.0, align=WD_ALIGN_PARAGRAPH.LEFT)
        paragraph.paragraph_format.left_indent = Cm(8)
        add_inline(paragraph, text, size=12)

    def heading(self, level: int, text: str, *, in_summary: bool) -> str:
        shown, kind = display_heading(level, text)
        if not in_summary:
            return shown
        before = 0.0 if self.flow.used <= 0.05 else line_height(12, 1.5)
        lines = wrap_count(shown, 12, WIDTH, "bold" if kind != "secondary" else "regular")
        self.flow.add(before + lines * line_height(12, 1.5), shown)
        if self.doc is None:
            return shown
        style = {1: "Heading 1", 2: "Heading 2"}.get(level, "Heading 3")
        if kind == "center":
            style = "Heading 1"
        paragraph = self.doc.add_paragraph(style=style)
        paragraph.clear()
        align = WD_ALIGN_PARAGRAPH.CENTER if kind == "center" else WD_ALIGN_PARAGRAPH.LEFT
        apply_spacing(paragraph, size=12, spacing=1.5, before=0 if self.flow.used <= line_height(12, 1.5) + 0.05 else 18, align=align)
        # space_before is suppressed by the flow when the heading opens the page.
        if self.pages and shown in self.pages and False:
            pass
        paragraph.paragraph_format.space_before = Pt(0 if before == 0 else 18)
        run = paragraph.add_run(shown)
        set_run_font(run, FONT, 12, bold=kind != "secondary")
        return shown

    def begin(self) -> None:
        self.flow.break_page()
        if self.doc is not None:
            self.doc.add_page_break()

    def cover(self) -> None:
        self.center("INSTITUTO FEDERAL DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA", 12, bold=True)
        self.center("DO TRIÂNGULO MINEIRO – CAMPUS UBERLÂNDIA CENTRO", 12, bold=True)
        self.center(COURSE, 12, bold=True)
        self.blanks(3)
        self.center(AUTHOR.upper(), 12, bold=True)
        self.blanks(6)
        self.center(TITLE, 14, bold=True)
        self.blanks(11)
        self.center("UBERLÂNDIA, MG", 12, bold=True)
        self.center("2026", 12, bold=True)

    def title_page(self) -> None:
        self.begin()
        self.blanks(2)
        self.center(AUTHOR.upper(), 12, bold=True)
        self.blanks(3)
        self.center(TITLE, 12, bold=True)
        self.blanks(5)
        self.right_block(
            "Trabalho de conclusão de curso apresentado ao Instituto Federal de "
            "Educação, Ciência e Tecnologia do Triângulo Mineiro, Campus "
            f"Uberlândia Centro, como requisito parcial para conclusão do {COURSE}."
        )
        self.right_block(f"Orientador: {ORIENTADOR}")
        self.right_block(f"Coorientador: {COORIENTADOR}")
        self.blanks(9)
        self.center("UBERLÂNDIA, MG", 12, bold=True)
        self.center("2026", 12, bold=True)

    def catalog_card(self, leaves: str) -> None:
        self.begin()
        note = (
            "Cutter e CDD são indicados pela Biblioteca do campus. "
            "O número de folhas é o deste arquivo."
        )
        note_h = wrap_count(note, 10, WIDTH) * line_height(10, 1.0) + 12 * 2.54 / 72
        leading = USABLE - 7.5 - note_h
        self.blanks(int(leading / line_height(12, 1.5)))
        self.flow.add(7.5 + note_h)
        if self.doc is None:
            return
        surname = AUTHOR.split()[-1]
        given = " ".join(AUTHOR.split()[:-1])
        lines = [
            f"{surname}, {given}.",
            f"{TITLE} / {AUTHOR}.--2026.",
            f"{int(leaves)} f.: il.",
            "",
            f"Orientador: {ORIENTADOR}.",
            f"Coorientador: {COORIENTADOR.rstrip('.')}.",
            "Trabalho de Conclusão de Curso "
            f"({COURSE}) – IFTM, Campus Uberlândia Centro, 2026.",
            "",
            "1. Inteligência artificial. 2. Aprendizado de máquina. "
            "3. Agricultura. I. Título.",
        ]
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_table_width(table, 12.5)
        row = table.rows[0]
        row.height = Cm(7.5)
        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        cell = row.cells[0]
        set_cell_borders(cell, top=True, bottom=True)
        props = cell._tc.get_or_add_tcPr()
        borders = props.find(qn("w:tcBorders"))
        if borders is not None:
            props.remove(borders)
        borders = OxmlElement("w:tcBorders")
        for edge in ("top", "left", "bottom", "right"):
            borders.append(border(edge, True))
        props.append(borders)
        margins = OxmlElement("w:tcMar")
        for edge in ("top", "left", "bottom", "right"):
            margin = OxmlElement(f"w:{edge}")
            margin.set(qn("w:w"), "80")
            margin.set(qn("w:type"), "dxa")
            margins.append(margin)
        props.append(margins)
        first = True
        for line in lines:
            paragraph = cell.paragraphs[0] if first else cell.add_paragraph()
            first = False
            apply_spacing(paragraph, size=10, spacing=1.0, align=WD_ALIGN_PARAGRAPH.LEFT)
            if line:
                run = paragraph.add_run(line)
                set_run_font(run, FONT, 10)
        note_paragraph = self.doc.add_paragraph()
        apply_spacing(note_paragraph, size=10, spacing=1.0, before=12, align=WD_ALIGN_PARAGRAPH.LEFT)
        run = note_paragraph.add_run(note)
        set_run_font(run, FONT, 10)

    def approval(self) -> None:
        self.begin()
        self.center("TERMO DE APROVAÇÃO", 12, bold=True)
        self.blanks(2)
        self.center(AUTHOR.upper(), 12, bold=True)
        self.blanks(2)
        self.center(TITLE, 12, bold=True)
        self.blanks(2)
        self.right_block(
            "Trabalho de conclusão de curso apresentado ao Instituto Federal de "
            "Educação, Ciência e Tecnologia do Triângulo Mineiro, Campus "
            "Uberlândia Centro, como exigência parcial para obtenção do diploma "
            f"do {COURSE}, sob a orientação de {ORIENTADOR}."
        )
        self.right_block(f"Coorientador: {COORIENTADOR}")
        self.blanks(2)
        self.center("Aprovado em XX de xxxxxxxxxx de 2026.", 12, bold=False)
        for role in (
            f"Prof. (titulação) {ORIENTADOR} (Prof. Orientador)",
            "Prof. (titulação) Nome Completo (Prof. Convidado)",
            "Prof. (titulação) Nome Completo (Prof. Convidado)",
        ):
            self.blanks(2)
            self.center("________________________________________________________", 12)
            self.center(role, 12)
        self.blanks(2)
        self.center("UBERLÂNDIA, MG", 12, bold=True)
        self.center("2026", 12, bold=True)

    def front_heading(self, text: str) -> None:
        self.flow.add(line_height(12, 1.5), text)
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph(text, style="Heading 1")
        paragraph.clear()
        apply_spacing(paragraph, size=12, spacing=1.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        paragraph.paragraph_format.space_before = Pt(0)
        run = paragraph.add_run(text)
        set_run_font(run, FONT, 12, bold=True)

    def keywords(self, raw: str) -> None:
        text = keyword_line(raw)
        lines = wrap_count(text, 12, WIDTH)
        self.flow.add(lines * line_height(12, 1.0))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=12, spacing=1.0, before=12, align=WD_ALIGN_PARAGRAPH.LEFT)
        add_inline(paragraph, text, size=12)

    def abstract_block(self, blocks: list[tuple], heading: str) -> None:
        self.begin()
        self.front_heading(heading)
        for block in blocks:
            if block[0] == "heading":
                continue
            if block[0] == "para" and (block[1].startswith("Palavras-chave") or block[1].startswith("Keywords")):
                self.keywords(block[1])
            elif block[0] == "para":
                self.body(block[1], spacing=1.0, indent=1.25)

    def dot_entry(self, label: str, mark: str, *, indent: float = 0, bold: bool = False) -> None:
        number = self.page_of(mark)
        width = WIDTH - indent - 1.4
        lines = wrap_count(label, 12, width, "bold" if bold else "regular")
        self.flow.add(lines * line_height(12, 1.5))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=12, spacing=1.5, align=WD_ALIGN_PARAGRAPH.LEFT)
        paragraph.paragraph_format.left_indent = Cm(indent)
        paragraph.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run = paragraph.add_run(label)
        set_run_font(run, FONT, 12, bold=bold)
        tab = paragraph.add_run("\t")
        set_run_font(tab, FONT, 12, bold=bold)
        page = paragraph.add_run(number)
        set_run_font(page, FONT, 12)

    def lists(self, figures: list[tuple[str, str]], tables: list[tuple[str, str]]) -> None:
        if len(figures) > 5:
            self.begin()
            self.front_heading("LISTA DE FIGURAS")
            for label, mark in figures:
                self.dot_entry(label, mark)
        if len(tables) > 5:
            self.begin()
            self.front_heading("LISTA DE TABELAS")
            for label, mark in tables:
                self.dot_entry(label, mark)

    def summary(self, entries: list[tuple[str, str, int]]) -> None:
        self.begin()
        self.front_heading("SUMÁRIO")
        for label, mark, level in entries:
            indent = 0 if level <= 1 else 0.75 if level == 2 else 1.5
            self.dot_entry(label, mark, indent=indent, bold=level == 1)

    def figure(self, raw: str) -> None:
        label = caption_text(raw)
        number = re.search(r"Figura\s+(\d+)", label)
        path = FIGURES / f"figura-{int(number.group(1)):02d}.png"
        width, height = png_size(path)
        image_h = 15.5 * height / width
        caption_lines = wrap_count(label, 10, WIDTH)
        caption_h = caption_lines * line_height(10, 1.0)
        self.flow.add(image_h + caption_h + 0.4, label)
        listed = re.sub(r"^(Figura\s+\d+):", r"\1.", label, count=1)
        self.figures.append((listed, label))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=12, spacing=1.0, before=12, align=WD_ALIGN_PARAGRAPH.CENTER)
        paragraph.paragraph_format.keep_with_next = True
        paragraph.add_run().add_picture(str(path), width=Cm(15.5))
        caption = self.doc.add_paragraph()
        apply_spacing(caption, size=10, spacing=1.0, before=6, after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
        add_inline(caption, label, size=10)

    def table(self, raw_caption: str, lines: list[str]) -> None:
        label = caption_text(raw_caption)
        header, body, aligns = parse_table(lines)
        col_w = WIDTH / len(header)
        alignments = {
            "left": WD_ALIGN_PARAGRAPH.LEFT,
            "center": WD_ALIGN_PARAGRAPH.CENTER,
            "right": WD_ALIGN_PARAGRAPH.RIGHT,
        }

        def row_height(row: list[str], bold: bool) -> float:
            kind = "bold" if bold else "regular"
            lines_needed = 1
            for value in row:
                lines_needed = max(lines_needed, wrap_count(value, 10, col_w - 0.3, kind))
            return lines_needed * line_height(10, 1.0) + 0.15

        caption_h = wrap_count(label, 10, WIDTH) * line_height(10, 1.0)
        table_h = row_height(header, True) + sum(row_height(row, False) for row in body)
        self.flow.add(caption_h + table_h + 0.5, label)
        self.tables.append((label, label))
        if self.doc is None:
            return
        caption = self.doc.add_paragraph()
        apply_spacing(caption, size=10, spacing=1.0, before=12, after=6, align=WD_ALIGN_PARAGRAPH.CENTER)
        caption.paragraph_format.keep_with_next = True
        add_inline(caption, label, size=10)
        table = self.doc.add_table(rows=1 + len(body), cols=len(header))
        table.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_table_width(table, WIDTH)
        for row_index, row in enumerate([header, *body]):
            last = row_index == len(body)
            for col_index, value in enumerate(row):
                cell = table.rows[row_index].cells[col_index]
                cell.width = Cm(col_w)
                set_cell_borders(cell, top=row_index == 0, bottom=row_index == 0 or last)
                paragraph = cell.paragraphs[0]
                apply_spacing(
                    paragraph,
                    size=10,
                    spacing=1.0,
                    align=alignments[aligns[col_index]],
                )
                add_inline(paragraph, value, size=10, bold=row_index == 0)
        header_props = table.rows[0]._tr.get_or_add_trPr()
        header_props.append(OxmlElement("w:tblHeader"))
        if caption_h + table_h < USABLE:
            for row in table.rows:
                row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    def item_list(self, lines: list[str]) -> None:
        for line in lines:
            numbered = re.match(r"^(\d+)\.\s+(.*)", line)
            bullet = re.match(r"^-\s+(.*)", line)
            text = line
            if numbered:
                text = f"{numbered.group(1)}. {numbered.group(2)}"
            elif bullet:
                text = bullet.group(1)
            lines_needed = wrap_count(text, 12, WIDTH - 1.25)
            self.flow.add(lines_needed * line_height(12, 1.5))
            if self.doc is None:
                continue
            paragraph = self.doc.add_paragraph()
            apply_spacing(paragraph, size=12, spacing=1.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            paragraph.paragraph_format.left_indent = Cm(1.25)
            add_inline(paragraph, text)

    def reference(self, text: str) -> None:
        author, separator, rest = text.partition(". ")
        if separator and author == self.last_author and rest:
            text = f"________. {rest}"
        else:
            self.last_author = author
        lines = wrap_count(text, 12, WIDTH)
        self.flow.add(lines * line_height(12, 1.0) + line_height(12, 1.0))
        if self.doc is None:
            return
        paragraph = self.doc.add_paragraph()
        apply_spacing(paragraph, size=12, spacing=1.0, after=14, align=WD_ALIGN_PARAGRAPH.LEFT)
        add_inline(paragraph, text, size=12)

    def walk_body(self, blocks: list[tuple]) -> list[tuple[str, str, int]]:
        entries: list[tuple[str, str, int]] = []
        references = False
        index = 0
        while index < len(blocks):
            kind = blocks[index][0]
            if kind == "heading":
                _kind, level, text = blocks[index]
                shown, kind_name = display_heading(level, text)
                references = shown == "REFERÊNCIAS"
                if references:
                    self.last_author = None
                if kind_name != "center" or shown in {"REFERÊNCIAS"} or shown.startswith("APÊNDICE"):
                    entries.append((shown, shown, 1 if kind_name in {"primary", "center"} else level))
                self.heading(level, text, in_summary=True)
                index += 1
                continue
            if kind == "image":
                nxt = blocks[index + 1] if index + 1 < len(blocks) else None
                if nxt and nxt[0] == "para" and nxt[1].startswith("Figura "):
                    self.figure(nxt[1])
                    index += 2
                else:
                    self.figure(blocks[index][1])
                    index += 1
                continue
            if kind == "para" and blocks[index][1].startswith("Figura "):
                nxt = blocks[index + 1] if index + 1 < len(blocks) else None
                if nxt and nxt[0] == "code":
                    self.figure(blocks[index][1])
                    index += 2
                    continue
                self.figure(blocks[index][1])
                index += 1
                continue
            if kind == "para" and blocks[index][1].startswith("Tabela "):
                nxt = blocks[index + 1] if index + 1 < len(blocks) else None
                if nxt and nxt[0] == "table":
                    self.table(blocks[index][1], nxt[1])
                    index += 2
                    continue
            if kind == "para":
                if references:
                    self.reference(blocks[index][1])
                else:
                    self.body(blocks[index][1])
            elif kind == "list":
                self.item_list(blocks[index][1])
            elif kind == "table":
                self.table("Tabela. Dados", blocks[index][1])
            index += 1
        return entries

    def compose(self, blocks: list[tuple], entries: list[tuple[str, str, int]] | None, leaves: str) -> list[tuple[str, str, int]]:
        intro = next(i for i, block in enumerate(blocks) if block[0] == "heading" and block[2].startswith("1 "))
        abstract = next(i for i, block in enumerate(blocks) if block[0] == "heading" and block[2] == "Abstract")
        self.cover()
        self.title_page()
        self.catalog_card(leaves)
        self.approval()
        self.abstract_block(blocks[:abstract], "RESUMO")
        self.abstract_block(blocks[abstract:intro], "ABSTRACT")
        # Collect figure and table labels by a dry body walk on a side flow.
        saved_doc = self.doc
        saved_flow = self.flow
        self.doc = None
        self.flow = Flow()
        collected = self.walk_body(blocks[intro:])
        figures = list(self.figures)
        tables = list(self.tables)
        self.figures.clear()
        self.tables.clear()
        self.doc = saved_doc
        self.flow = saved_flow
        self.lists(figures, tables)
        self.summary(entries if entries is not None else collected)
        if self.doc is not None:
            new_section = self.doc.add_section(WD_SECTION.NEW_PAGE)
            configure_section(new_section, numbered=True)
            start = self.pages.get("1 INTRODUÇÃO")
            if start:
                pg_num = new_section._sectPr.find(qn("w:pgNumType"))
                if pg_num is None:
                    pg_num = OxmlElement("w:pgNumType")
                    new_section._sectPr.append(pg_num)
                pg_num.set(qn("w:start"), str(start))
        self.flow.break_page()
        self.walk_body(blocks[intro:])
        return collected


def leaf_count(flow: Flow) -> int:
    if flow.used <= 0.05:
        return flow.page - 1
    return flow.page


def build(blocks: list[tuple], pages: dict[str, int] | None, leaves: str, entries: list[tuple[str, str, int]] | None) -> tuple[Flow, list[tuple[str, str, int]]]:
    doc = Document() if pages is not None else None
    if doc is not None:
        configure_document(doc)
    thesis = Thesis(doc, pages)
    collected = thesis.compose(blocks, entries, leaves)
    if doc is not None:
        doc.save(OUTPUT)
    return thesis.flow, collected


def main() -> None:
    blocks = parse_blocks(SOURCE.read_text(encoding="utf-8"))
    measured, entries = build(blocks, None, "00", None)
    leaves = f"{leaf_count(measured):02d}"
    flow, _entries = build(blocks, measured.marks, leaves, entries)
    drifted = [label for label, page in measured.marks.items() if flow.marks.get(label) != page]
    print(OUTPUT)
    print("folhas", leaf_count(flow))
    print("desvio", len(drifted))
    for label, page in flow.marks.items():
        if label.startswith(("1 ", "2 ", "3 ", "4 ", "5 ", "6 ", "REFER", "APÊND", "SUM", "RESUMO", "LISTA")):
            print(f"{page:02d}  {label}")


if __name__ == "__main__":
    main()
