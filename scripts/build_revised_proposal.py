#!/usr/bin/env python3
"""Create editable DOCX and print-ready PDF copies of the revised proposal."""

from pathlib import Path
from xml.sax.saxutils import escape
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent.parent / "docs" / "proposals"
SRC = ROOT / "Revised_Employee_Workforce_Management_Proposal.md"
DOCX = ROOT / "Revised_Employee_Workforce_Management_Proposal.docx"
ROFF = ROOT / "Revised_Employee_Workforce_Management_Proposal.ms"
PDF = ROOT / "Revised_Employee_Workforce_Management_Proposal.pdf"
FENCE = chr(96) * 3


def parse(text):
    lines, blocks, i = text.splitlines(), [], 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s == "<!-- pagebreak -->":
            blocks.append(("break", None)); i += 1; continue
        if s == "<br>":
            blocks.append(("space", None)); i += 1; continue
        if s.startswith(FENCE):
            i += 1; content = []
            while i < len(lines) and not lines[i].strip().startswith(FENCE):
                content.append(lines[i]); i += 1
            blocks.append(("code", "\n".join(content))); i += 1; continue
        m = re.match(r"^(#{1,6})\s+(.*)$", lines[i])
        if m:
            blocks.append(("head", (len(m.group(1)), m.group(2)))); i += 1; continue
        if s.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"[|:\- ]+", lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [x.strip() for x in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", x.replace(" ", "")) for x in cells):
                    rows.append(cells)
                i += 1
            blocks.append(("table", rows)); continue
        if re.match(r"^-\s+", s):
            items = []
            while i < len(lines) and re.match(r"^-\s+", lines[i].strip()):
                items.append(re.sub(r"^-\s+", "", lines[i].strip())); i += 1
            blocks.append(("ul", items)); continue
        if re.match(r"^\d+\.\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[i].strip())); i += 1
            blocks.append(("ol", items)); continue
        paragraph = [lines[i].rstrip()]; i += 1
        while i < len(lines):
            n = lines[i].strip()
            if (not n or n in {"<!-- pagebreak -->", "<br>"} or n.startswith(("#", FENCE, "|", "- "))
                    or re.match(r"^\d+\.\s+", n)):
                break
            paragraph.append(lines[i].rstrip()); i += 1
        blocks.append(("p", "\n".join(paragraph)))
    return blocks


def plain(text):
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    return re.sub(chr(96) + r"([^" + chr(96) + r"]+)" + chr(96), r"\1", text)


def runs(text, bold=False, mono=False):
    pieces = []
    for idx, line in enumerate(plain(text).splitlines()):
        if idx:
            pieces.append("<w:r><w:br/></w:r>")
        props = []
        if bold:
            props.append("<w:b/><w:bCs/>")
        if mono:
            props.append('<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="18"/>')
        rpr = "<w:rPr>" + "".join(props) + "</w:rPr>" if props else ""
        pieces.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(line)}</w:t></w:r>')
    return "".join(pieces)


def para(text="", style="Normal", align=None, left=None, hanging=None, bold=False, shade=None, mono=False):
    pp = [f'<w:pStyle w:val="{style}"/>']
    if align:
        pp.append(f'<w:jc w:val="{align}"/>')
    if left is not None:
        h = f' w:hanging="{hanging}"' if hanging else ""
        pp.append(f'<w:ind w:left="{left}"{h}/>')
    if shade:
        pp.append(f'<w:shd w:val="clear" w:fill="{shade}"/>')
    return f"<w:p><w:pPr>{''.join(pp)}</w:pPr>{runs(text, bold, mono)}</w:p>"


def table(rows):
    cols = max(map(len, rows))
    widths = {2: [3600, 5760], 3: [1800, 2920, 4640]}.get(cols, [9360 // cols] * cols)
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    trs = []
    for rno, row in enumerate(rows):
        cells = []
        for cno in range(cols):
            value = row[cno] if cno < len(row) else ""
            fill = '<w:shd w:val="clear" w:fill="D9EAF7"/>' if rno == 0 else ""
            cells.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{widths[cno]}" w:type="dxa"/>{fill}'
                '<w:tcMar><w:top w:w="70" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
                '<w:bottom w:w="70" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tcMar></w:tcPr>'
                f'{para(value, bold=(rno == 0))}</w:tc>'
            )
        trs.append("<w:tr>" + "".join(cells) + "</w:tr>")
    borders = "".join(f'<w:{x} w:val="single" w:sz="4" w:color="AAB7C4"/>'
                      for x in ("top", "left", "bottom", "right", "insideH", "insideV"))
    return (f'<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            f'<w:tblBorders>{borders}</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>'
            + "".join(trs) + "</w:tbl>")


def document(blocks):
    body, cover = [], True
    for kind, value in blocks:
        if kind == "break":
            if cover:
                body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
                cover = False
        elif kind == "space":
            body.append('<w:p><w:pPr><w:spacing w:after="480"/></w:pPr></w:p>')
        elif kind == "head":
            level, title = value
            if cover:
                style = {1: "CoverTitle", 2: "CoverSub", 3: "CoverSmall"}.get(level, "CoverSmall")
                body.append(para(title, style, "center"))
            else:
                body.append(para(title, {1: "Heading1", 2: "Heading2"}.get(level, "Heading3")))
        elif kind == "p":
            body.append(para(value, "CoverBody" if cover else "Normal", "center" if cover else "both"))
        elif kind in {"ul", "ol"}:
            for n, item in enumerate(value, 1):
                marker = "•  " if kind == "ul" else f"{n}.  "
                body.append(para(marker + item, "CoverBody" if cover else "List",
                                 "center" if cover else None, None if cover else 540,
                                 None if cover else 300))
        elif kind == "table":
            body.extend([table(value), "<w:p/>"])
        elif kind == "code":
            body.append(para(value, "Code", left=240, shade="F3F6F8", mono=True))
    sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rId2"/>'
            '<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1080" w:right="1080" '
            'w:bottom="1080" w:left="1080" w:header="540" w:footer="540" w:gutter="0"/>'
            '<w:cols w:space="720"/></w:sectPr>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<w:body>' + "".join(body) + sect + "</w:body></w:document>")


STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Aptos" w:hAnsi="Aptos"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="1F4E79"/><w:sz w:val="32"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="220" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="2F75B5"/><w:sz w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="180" w:after="60"/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:color w:val="365F91"/><w:sz w:val="22"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="List"><w:name w:val="List"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="70" w:line="250" w:lineRule="auto"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="Code"><w:name w:val="Code"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="80" w:after="140"/></w:pPr></w:style>
<w:style w:type="paragraph" w:styleId="CoverTitle"><w:name w:val="Cover Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="150" w:after="120"/></w:pPr><w:rPr><w:b/><w:color w:val="17365D"/><w:sz w:val="40"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="CoverSub"><w:name w:val="Cover Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="80" w:after="100"/></w:pPr><w:rPr><w:b/><w:color w:val="1F4E79"/><w:sz w:val="28"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="CoverSmall"><w:name w:val="Cover Small"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="CoverBody"><w:name w:val="Cover Body"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="70"/></w:pPr></w:style>
</w:styles>'''


def make_docx(blocks):
    files = {
        "[Content_Types].xml": '''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>''',
        "_rels/.rels": '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/></Relationships>''',
        "word/document.xml": document(blocks),
        "word/_rels/document.xml.rels": '''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/><Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/></Relationships>''',
        "word/styles.xml": STYLES,
        "word/settings.xml": '''<?xml version="1.0" encoding="UTF-8"?><w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:updateFields w:val="true"/><w:compat/></w:settings>''',
        "word/footer1.xml": '''<?xml version="1.0" encoding="UTF-8"?><w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>''',
        "docProps/core.xml": '''<?xml version="1.0" encoding="UTF-8"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Employee's Workforce Management System</dc:title><dc:subject>SDP-II Project Proposal</dc:subject><dc:creator>Md. Abu Sayed and team</dc:creator></cp:coreProperties>''',
        "docProps/app.xml": '''<?xml version="1.0" encoding="UTF-8"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Microsoft Office Word</Application><Company>BUBT</Company></Properties>''',
    }
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data.encode())


def rescape(text):
    text = plain(text).replace("\\", r"\e").replace("-", r"\-")
    return "\n.br\n".join((r"\&" + x) if x.startswith((".", "'")) else x for x in text.splitlines())


def make_pdf(blocks):
    out = ['.\\" Generated proposal', ".nr PS 11", ".nr VS 14", ".po 0.75i", ".ll 7i",
           ".nr HM 0.65i", ".nr FM 0.65i", ".hy 1",
           ".de PP", ".in 0", ".sp 0.45v", ".ne 2", "..",
           ".de IP", ".sp 0.2v", ".in 0.35i", ".ti -0.35i", "\\\\$1\\h'0.12i'\\c", ".."]
    cover = True
    for kind, value in blocks:
        if kind == "break":
            if cover:
                out.append(".bp")
                cover = False
        elif kind == "space":
            out.append(".sp 2")
        elif kind == "head":
            level, title = value
            size = ({1: 18, 2: 15, 3: 12} if cover else {1: 16, 2: 13, 3: 11}).get(level, 11)
            out += [".in 0", ".sp 0.5", ".ce" if cover else ".ne 3", f".ps {size}", ".ft B",
                    rescape(title), ".ft R", ".ps 11", ".sp 0.2"]
        elif kind == "p":
            out += [f".ce {len(value.splitlines())}" if cover else ".PP", rescape(value)]
        elif kind in {"ul", "ol"}:
            for n, item in enumerate(value, 1):
                mark = r"\(bu" if kind == "ul" else f"{n}."
                out += [f'.IP "{mark}" 0.35i', rescape(item)]
        elif kind == "table":
            headers = value[0]
            out += [".in 0", ".sp 0.2"]
            for row in value[1:]:
                out += [".ne 4", ".sp 0.25"]
                for index, cell in enumerate(row):
                    label = headers[index] if index < len(headers) else f"Field {index + 1}"
                    out += [".ft B", rescape(label) + ":", ".ft R", rescape(cell), ".br"]
                out += [".sp 0.12"]
            out += [".sp 0.25"]
        elif kind == "code":
            out += [".in 0", ".nf", ".ft CW", ".ps 9"] + [rescape(x) for x in value.splitlines()] + [".ps 11", ".ft R", ".fi"]
    ROFF.write_text("\n".join(out) + "\n", encoding="utf-8")
    temp_ps = ROOT / "proposal.tmp.ps"
    cmd = f"preconv -e UTF-8 '{ROFF}' | tbl | groff -Tps > '{temp_ps}'"
    subprocess.run(["bash", "-lc", cmd], check=True)
    subprocess.run(["ps2pdf", str(temp_ps), str(PDF)], check=True)
    temp_ps.unlink()


if __name__ == "__main__":
    parsed = parse(SRC.read_text(encoding="utf-8"))
    make_docx(parsed)
    make_pdf(parsed)
    print(DOCX.name)
    print(PDF.name)
