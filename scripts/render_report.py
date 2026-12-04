#!/usr/bin/env python3
"""Render the project Markdown report to a small, dependency-free PDF."""

import re
import struct
import sys
import textwrap
import zlib
from pathlib import Path

PAGE_W, PAGE_H = 595, 842
LEFT, RIGHT = 48, 48
CONTENT_W = PAGE_W - LEFT - RIGHT
REPORT = Path(__file__).resolve().parents[1] / "report.md"
OUTPUT = Path(sys.argv[1]) if len(sys.argv) > 1 else REPORT.parent / "SABATO123_CAT1.pdf"


def pdf_string(value):
    raw = value.encode("cp1252", "replace")
    escaped = bytearray(b"(")
    for byte in raw:
        if byte in (40, 41, 92):
            escaped.extend(b"\\" + bytes([byte]))
        elif byte < 32 or byte > 126:
            escaped.extend(("\\%03o" % byte).encode("ascii"))
        else:
            escaped.append(byte)
    escaped.extend(b")")
    return bytes(escaped)


def decode_png(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG image")
    offset = 8
    compressed = bytearray()
    width = height = bit_depth = color_type = interlace = None
    while offset < len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        chunk = data[offset + 8:offset + 8 + length]
        offset += length + 12
        if kind == b"IHDR":
            width, height, bit_depth, color_type, compression, filtering, interlace = (
                struct.unpack(">IIBBBBB", chunk)
            )
        elif kind == b"IDAT":
            compressed.extend(chunk)
        elif kind == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        raise ValueError("Only non-interlaced 8-bit RGB/RGBA screenshots are supported")

    channels = 3 if color_type == 2 else 4
    stride = width * channels
    raw = zlib.decompress(compressed)
    rows = []
    previous = bytearray(stride)
    cursor = 0
    for _ in range(height):
        filter_type = raw[cursor]
        cursor += 1
        source = raw[cursor:cursor + stride]
        cursor += stride
        row = bytearray(stride)
        for index, value in enumerate(source):
            left = row[index - channels] if index >= channels else 0
            above = previous[index]
            upper_left = previous[index - channels] if index >= channels else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = above
            elif filter_type == 3:
                predictor = (left + above) // 2
            elif filter_type == 4:
                base = left + above - upper_left
                distances = (abs(base - left), abs(base - above), abs(base - upper_left))
                predictor = (left, above, upper_left)[distances.index(min(distances))]
            else:
                raise ValueError(f"Unknown PNG row filter {filter_type}")
            row[index] = (value + predictor) & 255
        if channels == 4:
            rgb = bytearray(width * 3)
            for x in range(width):
                alpha = row[x * 4 + 3]
                for channel in range(3):
                    component = row[x * 4 + channel]
                    rgb[x * 3 + channel] = (component * alpha + 255 * (255 - alpha)) // 255
            rows.append(rgb)
        else:
            rows.append(row)
        previous = row
    return width, height, zlib.compress(b"".join(rows), 6)


class Renderer:
    def __init__(self):
        self.pages = []
        self.images = {}
        self.page = []
        self.y = 0
        self.new_page()

    def new_page(self):
        if self.page:
            self.pages.append(self.page)
        self.page = []
        self.y = PAGE_H - 58
        self.text(LEFT, PAGE_H - 34, "AMAZICARE  /  DEVOPS PROJECT REPORT", "F2", 8, (0.07, 0.36, 0.33))
        self.line(LEFT, PAGE_H - 43, PAGE_W - RIGHT, PAGE_H - 43, (0.78, 0.87, 0.84))

    def ensure(self, height):
        if self.y - height < 42:
            self.new_page()

    def text(self, x, y, value, font="F1", size=9, color=(0.12, 0.18, 0.18)):
        red, green, blue = color
        self.page.append(
            f"q {red:.3f} {green:.3f} {blue:.3f} rg BT /{font} {size:.2f} Tf "
            f"1 0 0 1 {x:.2f} {y:.2f} Tm ".encode("ascii")
            + pdf_string(value)
            + b" Tj ET Q\n"
        )

    def line(self, x1, y1, x2, y2, color=(0.78, 0.87, 0.84)):
        self.page.append(
            f"q {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG "
            f"0.6 w {x1} {y1} m {x2} {y2} l S Q\n".encode("ascii")
        )

    def rectangle(self, x, y, width, height, color):
        self.page.append(
            f"q {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg "
            f"{x:.2f} {y:.2f} {width:.2f} {height:.2f} re f Q\n".encode("ascii")
        )

    @staticmethod
    def clean_inline(value):
        value = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r"\1", value)
        value = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", value)
        return value.replace("**", "").replace("__", "").replace("`", "")

    def paragraph(self, value, font="F1", size=9, indent=0, color=(0.12, 0.18, 0.18)):
        cleaned = self.clean_inline(value)
        columns = max(25, int((CONTENT_W - indent) / (size * (0.60 if font.startswith("F3") else 0.52))))
        lines = textwrap.wrap(cleaned, width=columns, break_long_words=True, break_on_hyphens=False)
        if not lines:
            return
        line_height = size * 1.42
        self.ensure(len(lines) * line_height + 2)
        for line in lines:
            self.text(LEFT + indent, self.y, line, font, size, color)
            self.y -= line_height
        self.y -= 3

    def code_block(self, lines):
        wrapped = []
        for line in lines:
            wrapped.extend(textwrap.wrap(
                line, width=112, replace_whitespace=False, drop_whitespace=False,
                break_long_words=True, break_on_hyphens=False,
            ) or [""])
        line_height = 9.3
        index = 0
        while index < len(wrapped):
            available = max(1, int((self.y - 44) / line_height))
            chunk = wrapped[index:index + available]
            height = len(chunk) * line_height + 8
            self.rectangle(LEFT - 3, self.y - height + 5, CONTENT_W + 6, height, (0.955, 0.970, 0.965))
            self.y -= 3
            for line in chunk:
                self.text(LEFT, self.y, line.rstrip(), "F3", 7.15, (0.11, 0.20, 0.19))
                self.y -= line_height
            self.y -= 9
            index += len(chunk)
            if index < len(wrapped):
                self.new_page()

    def image(self, relative_path, caption):
        path = (REPORT.parent / relative_path).resolve()
        width, height, pixels = decode_png(path)
        image_id = f"Im{len(self.images) + 1}"
        self.images[image_id] = (width, height, pixels)
        max_width, max_height = CONTENT_W, 500
        scale = min(max_width / width, max_height / height)
        draw_width, draw_height = width * scale, height * scale
        if draw_height + 20 > self.y - 45:
            self.new_page()
        self.y -= 4
        self.page.append(
            f"q {draw_width:.2f} 0 0 {draw_height:.2f} "
            f"{(PAGE_W - draw_width) / 2:.2f} {self.y - draw_height:.2f} cm "
            f"/{image_id} Do Q\n".encode("ascii")
        )
        self.y -= draw_height + 10
        self.paragraph(caption, "F2", 8, color=(0.07, 0.36, 0.33))
        self.y -= 6

    def render_markdown(self, lines):
        i = 0
        while i < len(lines):
            raw = lines[i].rstrip()
            if not raw:
                self.y -= 4
                i += 1
                continue
            if raw.startswith("![") and "](" in raw:
                match = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", raw)
                if match:
                    self.image(match.group(2), match.group(1))
                    i += 1
                    continue
            if raw.startswith("```"):
                code = []
                i += 1
                while i < len(lines) and not lines[i].startswith("```"):
                    code.append(lines[i].rstrip())
                    i += 1
                self.code_block(code)
                i += 1
                continue
            if raw.startswith("#"):
                level = len(raw) - len(raw.lstrip("#"))
                heading = self.clean_inline(raw[level:].strip())
                styles = {
                    1: ("F2", 16, 24),
                    2: ("F2", 13, 19),
                    3: ("F2", 10.5, 15),
                    4: ("F2", 9.5, 13),
                }
                font, size, gap = styles.get(level, styles[4])
                self.ensure(gap + 5)
                self.y -= 4
                self.text(LEFT, self.y, heading, font, size, (0.07, 0.36, 0.33))
                self.y -= gap
                if level <= 2:
                    self.line(LEFT, self.y + 5, PAGE_W - RIGHT, self.y + 5, (0.78, 0.87, 0.84))
                i += 1
                continue
            if raw.strip() == "---":
                self.y -= 4
                self.line(LEFT, self.y, PAGE_W - RIGHT, self.y, (0.78, 0.87, 0.84))
                self.y -= 8
                i += 1
                continue
            if raw.startswith("|"):
                row = [part.strip() for part in raw.strip("|").split("|")]
                if not all(set(cell) <= set("-: ") for cell in row):
                    self.paragraph("  |  ".join(row), "F3", 7.1)
                i += 1
                continue
            if raw.startswith("- "):
                self.paragraph("- " + raw[2:], indent=8)
                i += 1
                continue
            if re.match(r"^\d+\.\s", raw):
                self.paragraph(raw, indent=8)
                i += 1
                continue
            paragraph = [raw]
            i += 1
            while i < len(lines):
                following = lines[i].rstrip()
                if (
                    not following
                    or following.startswith(("#", "```", "|", "- ", "---", "!["))
                    or re.match(r"^\d+\.\s", following)
                ):
                    break
                paragraph.append(following)
                i += 1
            self.paragraph(" ".join(paragraph))
        self.pages.append(self.page)

    def write_pdf(self, destination):
        objects = {}
        objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
        font_specs = [
            (3, "Helvetica"),
            (4, "Helvetica-Bold"),
            (5, "Courier"),
            (6, "Courier-Bold"),
        ]
        for number, name in font_specs:
            objects[number] = f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} >>".encode("ascii")

        image_refs = {}
        next_object = 7
        for name, (width, height, pixels) in self.images.items():
            image_refs[name] = next_object
            objects[next_object] = (
                f"<< /Type /XObject /Subtype /Image /Width {width} /Height {height} "
                f"/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode "
                f"/Length {len(pixels)} >>\nstream\n".encode("ascii")
                + pixels + b"\nendstream"
            )
            next_object += 1

        page_ids = list(range(next_object, next_object + len(self.pages)))
        content_ids = list(range(next_object + len(self.pages), next_object + 2 * len(self.pages)))
        objects[2] = (
            f"<< /Type /Pages /Kids [{' '.join(f'{item} 0 R' for item in page_ids)}] "
            f"/Count {len(page_ids)} >>"
        ).encode("ascii")
        for index, (commands, page_id, content_id) in enumerate(zip(self.pages, page_ids, content_ids), 1):
            commands = list(commands)
            commands.extend([
                f"q 0.40 0.48 0.47 rg BT /F1 8 Tf 1 0 0 1 {LEFT} 27 Tm "
                .encode("ascii") + pdf_string(f"AmaziCare | Page {index} of {len(self.pages)}")
                + b" Tj ET Q\n",
            ])
            xobjects = " ".join(f"/{name} {ref} 0 R" for name, ref in image_refs.items())
            resources = (
                "<< /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> "
                f"/XObject << {xobjects} >> /ProcSet [/PDF /Text /ImageC] >>"
            )
            stream = b"".join(commands)
            objects[page_id] = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] "
                f"/Resources {resources} /Contents {content_id} 0 R >>"
            ).encode("ascii")
            objects[content_id] = (
                f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
                + stream + b"endstream"
            )

        output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0] * (max(objects) + 1)
        for number in range(1, max(objects) + 1):
            offsets[number] = len(output)
            output.extend(f"{number} 0 obj\n".encode("ascii"))
            output.extend(objects[number])
            output.extend(b"\nendobj\n")
        xref = len(output)
        output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
        output.extend(b"0000000000 65535 f \n")
        for offset in offsets[1:]:
            output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
        output.extend(
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n".encode("ascii")
        )
        destination.write_bytes(output)


def main():
    renderer = Renderer()
    renderer.render_markdown(REPORT.read_text(encoding="utf-8").splitlines())
    renderer.write_pdf(OUTPUT)
    print(f"Created {OUTPUT} ({OUTPUT.stat().st_size} bytes, {len(renderer.pages)} pages)")


if __name__ == "__main__":
    main()
