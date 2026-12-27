import html
import math
from pathlib import Path

PAGE_WIDTH = 595
PAGE_HEIGHT = 842


def rgb(color):
    value = color.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(color, factor):
    values = [max(0, min(255, round(int(color.lstrip('#')[i:i + 2], 16) * factor))) for i in (0, 2, 4)]
    return '#' + ''.join(f'{value:02X}' for value in values)


def pdf_escape(text):
    output = []
    for char in str(text):
        for value in char.encode('cp1252', errors='replace'):
            if 32 <= value <= 126 and value not in (40, 41, 92):
                output.append(chr(value))
            else:
                output.append(f'\\{value:03o}')
    return ''.join(output)


def text_width(text, size, bold=False):
    total = 0.0
    for char in str(text):
        if char == ' ':
            total += 0.28
        elif char in 'iljI.,;:\'|![]()':
            total += 0.27
        elif char in 'mwMW@':
            total += 0.86
        elif char.isupper():
            total += 0.64 if not bold else 0.68
        else:
            total += 0.50 if not bold else 0.53
    return total * size


class Canvas:
    WIDTH = 600
    HEIGHT = 340

    def __init__(self):
        self.items = []

    def polygon(self, points, fill, stroke=None, width=1):
        self.items.append(('polygon', points, fill, stroke, width))

    def rect(self, x, y, width, height, fill, stroke=None, line_width=1):
        self.items.append(('rect', x, y, width, height, fill, stroke, line_width))

    def ellipse(self, cx, cy, rx, ry, fill, stroke=None, line_width=1):
        self.items.append(('ellipse', cx, cy, rx, ry, fill, stroke, line_width))

    def line(self, points, stroke, width=1):
        self.items.append(('line', points, stroke, width))

    def text(self, x, y, value, size=12, color='#123C32', bold=False, anchor='start'):
        self.items.append(('text', x, y, str(value), size, color, bold, anchor))

    def to_svg(self, title):
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="680" viewBox="0 0 {self.WIDTH} {self.HEIGHT}" role="img" aria-labelledby="title">',
            f'<title id="title">{html.escape(title)}</title>',
        ]
        for item in self.items:
            kind = item[0]
            if kind == 'polygon':
                _, points, fill, stroke, width = item
                coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
                stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ''
                parts.append(f'<polygon points="{coords}" fill="{fill}"{stroke_attr} stroke-linejoin="round"/>')
            elif kind == 'rect':
                _, x, y, width, height, fill, stroke, line_width = item
                stroke_attr = f' stroke="{stroke}" stroke-width="{line_width}"' if stroke else ''
                parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"{stroke_attr}/>')
            elif kind == 'ellipse':
                _, cx, cy, rx, ry, fill, stroke, line_width = item
                stroke_attr = f' stroke="{stroke}" stroke-width="{line_width}"' if stroke else ''
                parts.append(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{fill}"{stroke_attr}/>')
            elif kind == 'line':
                _, points, stroke, width = item
                coords = ' '.join(f'{x:.2f},{y:.2f}' for x, y in points)
                parts.append(f'<polyline points="{coords}" fill="none" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')
            elif kind == 'text':
                _, x, y, value, size, color, bold, anchor = item
                weight = '700' if bold else '400'
                parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{html.escape(value)}</text>')
        parts.append('</svg>')
        return '\n'.join(parts)

    def pdf_commands(self, x0, y0, scale=1.0):
        commands = ['q', f'{x0:.2f} {y0:.2f} {self.WIDTH * scale:.2f} {self.HEIGHT * scale:.2f} re W n']

        def point(x, y):
            return x0 + x * scale, y0 + (self.HEIGHT - y) * scale

        for item in self.items:
            kind = item[0]
            if kind == 'polygon':
                _, points, fill, stroke, width = item
                mapped = [point(x, y) for x, y in points]
                commands.append(f'{rgb(fill)[0]:.3f} {rgb(fill)[1]:.3f} {rgb(fill)[2]:.3f} rg')
                if stroke:
                    commands.append(f'{rgb(stroke)[0]:.3f} {rgb(stroke)[1]:.3f} {rgb(stroke)[2]:.3f} RG {width * scale:.2f} w')
                commands.append(f'{mapped[0][0]:.2f} {mapped[0][1]:.2f} m')
                commands.extend(f'{x:.2f} {y:.2f} l' for x, y in mapped[1:])
                commands.append('h B' if stroke else 'h f')
            elif kind == 'rect':
                _, x, y, width, height, fill, stroke, line_width = item
                px, py = point(x, y + height)
                commands.append(f'{rgb(fill)[0]:.3f} {rgb(fill)[1]:.3f} {rgb(fill)[2]:.3f} rg')
                if stroke:
                    commands.append(f'{rgb(stroke)[0]:.3f} {rgb(stroke)[1]:.3f} {rgb(stroke)[2]:.3f} RG {line_width * scale:.2f} w')
                commands.append(f'{px:.2f} {py:.2f} {width * scale:.2f} {height * scale:.2f} re {"B" if stroke else "f"}')
            elif kind == 'ellipse':
                _, cx, cy, rx, ry, fill, stroke, line_width = item
                px, py = point(cx, cy)
                rx *= scale
                ry *= scale
                k = 0.5522847498
                commands.append(f'{rgb(fill)[0]:.3f} {rgb(fill)[1]:.3f} {rgb(fill)[2]:.3f} rg')
                if stroke:
                    commands.append(f'{rgb(stroke)[0]:.3f} {rgb(stroke)[1]:.3f} {rgb(stroke)[2]:.3f} RG {line_width * scale:.2f} w')
                commands.extend([
                    f'{px + rx:.2f} {py:.2f} m',
                    f'{px + rx:.2f} {py + k * ry:.2f} {px + k * rx:.2f} {py + ry:.2f} {px:.2f} {py + ry:.2f} c',
                    f'{px - k * rx:.2f} {py + ry:.2f} {px - rx:.2f} {py + k * ry:.2f} {px - rx:.2f} {py:.2f} c',
                    f'{px - rx:.2f} {py - k * ry:.2f} {px - k * rx:.2f} {py - ry:.2f} {px:.2f} {py - ry:.2f} c',
                    f'{px + k * rx:.2f} {py - ry:.2f} {px + rx:.2f} {py - k * ry:.2f} {px + rx:.2f} {py:.2f} c',
                    'B' if stroke else 'f',
                ])
            elif kind == 'line':
                _, points, stroke, width = item
                mapped = [point(x, y) for x, y in points]
                commands.append(f'{rgb(stroke)[0]:.3f} {rgb(stroke)[1]:.3f} {rgb(stroke)[2]:.3f} RG {width * scale:.2f} w')
                commands.append(f'{mapped[0][0]:.2f} {mapped[0][1]:.2f} m')
                commands.extend(f'{x:.2f} {y:.2f} l' for x, y in mapped[1:])
                commands.append('S')
            elif kind == 'text':
                _, x, y, value, size, color, bold, anchor = item
                px, py = point(x, y)
                font_size = size * scale
                if anchor == 'middle':
                    px -= text_width(value, font_size, bold) / 2
                elif anchor == 'end':
                    px -= text_width(value, font_size, bold)
                commands.append(f'BT /{"F2" if bold else "F1"} {font_size:.2f} Tf {rgb(color)[0]:.3f} {rgb(color)[1]:.3f} {rgb(color)[2]:.3f} rg 1 0 0 1 {px:.2f} {py:.2f} Tm ({pdf_escape(value)}) Tj ET')
        commands.append('Q')
        return '\n'.join(commands)


class Iso:
    def __init__(self, ox=300, oy=192, scale=2.0):
        self.ox = ox
        self.oy = oy
        self.scale = scale

    def p(self, x, y, z=0):
        return self.ox + (x - y) * 0.8660254 * self.scale, self.oy + (x + y) * 0.5 * self.scale - z * self.scale


def iso_box(canvas, iso, x, y, z, width, depth, height, color, shadow=True):
    if shadow:
        canvas.polygon([
            iso.p(x + 4, y + 4, 0), iso.p(x + width + 4, y + 4, 0),
            iso.p(x + width + 4, y + depth + 4, 0), iso.p(x + 4, y + depth + 4, 0),
        ], '#D8D1C4')
    face_x = [iso.p(x + width, y, z), iso.p(x + width, y + depth, z), iso.p(x + width, y + depth, z + height), iso.p(x + width, y, z + height)]
    face_y = [iso.p(x, y + depth, z), iso.p(x + width, y + depth, z), iso.p(x + width, y + depth, z + height), iso.p(x, y + depth, z + height)]
    top = [iso.p(x, y, z + height), iso.p(x + width, y, z + height), iso.p(x + width, y + depth, z + height), iso.p(x, y + depth, z + height)]
    canvas.polygon(face_x, shade(color, 0.72), shade(color, 0.55))
    canvas.polygon(face_y, shade(color, 0.86), shade(color, 0.62))
    canvas.polygon(top, shade(color, 1.12), shade(color, 0.72))


def iso_cylinder(canvas, iso, x, y, z, radius, height, color, segments=24):
    bottom = [iso.p(x + radius * math.cos(2 * math.pi * i / segments), y + radius * math.sin(2 * math.pi * i / segments), z) for i in range(segments)]
    top = [iso.p(x + radius * math.cos(2 * math.pi * i / segments), y + radius * math.sin(2 * math.pi * i / segments), z + height) for i in range(segments)]
    canvas.polygon(bottom, shade(color, 0.55))
    for i in range(segments):
        j = (i + 1) % segments
        angle = 2 * math.pi * (i + 0.5) / segments
        if math.cos(angle) + math.sin(angle) >= -0.15:
            factor = 0.68 + 0.22 * (math.cos(angle) + 1) / 2
            canvas.polygon([bottom[i], bottom[j], top[j], top[i]], shade(color, factor))
    canvas.polygon(top, shade(color, 1.15), shade(color, 0.78))


def iso_sphere(canvas, iso, x, y, z, radius, color, shadow=True):
    if shadow:
        ground = iso.p(x, y, 0)
        canvas.ellipse(ground[0], ground[1], radius * iso.scale * 1.1, radius * iso.scale * 0.42, '#D8D1C4')
    center = iso.p(x, y, z)
    r = radius * iso.scale
    canvas.ellipse(center[0], center[1], r, r, color, shade(color, 0.72))
    canvas.ellipse(center[0] - r * 0.28, center[1] - r * 0.32, r * 0.42, r * 0.36, shade(color, 1.22))
    canvas.ellipse(center[0] - r * 0.38, center[1] - r * 0.45, r * 0.14, r * 0.12, '#FFFFFF')


def chicken(canvas, iso, x, y, z=0, size=1.0, color='#F7F1E3', chick=False):
    px, py = iso.p(x, y, z)
    s = iso.scale * size * (0.62 if chick else 1.0)
    body = '#F2C94C' if chick else color
    canvas.ellipse(px, py + 18 * s, 25 * s, 7 * s, '#D8D1C4')
    canvas.line([(px - 7 * s, py + 12 * s), (px - 9 * s, py + 27 * s)], '#C67A32', 2 * s)
    canvas.line([(px + 7 * s, py + 12 * s), (px + 10 * s, py + 27 * s)], '#C67A32', 2 * s)
    canvas.polygon([(px - 18 * s, py), (px - 38 * s, py - 18 * s), (px - 12 * s, py - 12 * s)], shade(body, 0.78), shade(body, 0.62))
    canvas.ellipse(px, py, 25 * s, 19 * s, body, shade(body, 0.72), 1)
    canvas.ellipse(px - 7 * s, py - 6 * s, 12 * s, 8 * s, shade(body, 1.12))
    canvas.ellipse(px - 3 * s, py + 1 * s, 13 * s, 10 * s, shade(body, 0.88), shade(body, 0.68))
    canvas.ellipse(px + 18 * s, py - 18 * s, 13 * s, 13 * s, shade(body, 1.06), shade(body, 0.72))
    canvas.ellipse(px + 14 * s, py - 23 * s, 5 * s, 4 * s, shade(body, 1.2))
    canvas.polygon([(px + 29 * s, py - 19 * s), (px + 40 * s, py - 15 * s), (px + 29 * s, py - 11 * s)], '#E89B38', '#B96D25')
    if not chick:
        canvas.ellipse(px + 14 * s, py - 32 * s, 4 * s, 5 * s, '#C94F45')
        canvas.ellipse(px + 21 * s, py - 32 * s, 4 * s, 5 * s, '#C94F45')
    canvas.ellipse(px + 22 * s, py - 21 * s, 2.2 * s, 2.2 * s, '#17251F')
    canvas.ellipse(px + 22.7 * s, py - 21.8 * s, 0.7 * s, 0.7 * s, '#FFFFFF')


def egg(canvas, iso, x, y, z, size=1.0):
    px, py = iso.p(x, y, z)
    s = iso.scale * size
    canvas.ellipse(px, py, 6 * s, 8 * s, '#FFF9EC', '#D8CBB4', 0.8)
    canvas.ellipse(px - 2 * s, py - 3 * s, 2 * s, 3 * s, '#FFFFFF')


def house(canvas, iso, x, y, width=70, depth=50, height=35, wall='#E8D8B8', roof='#C65D3B'):
    iso_box(canvas, iso, x, y, 0, width, depth, height, wall)
    gable = [iso.p(x + width, y, height), iso.p(x + width, y + depth, height), iso.p(x + width, y + depth / 2, height + 22)]
    canvas.polygon(gable, shade(wall, 0.78), shade(wall, 0.58))
    back_roof = [iso.p(x, y, height), iso.p(x + width, y, height), iso.p(x + width, y + depth / 2, height + 22), iso.p(x, y + depth / 2, height + 22)]
    front_roof = [iso.p(x, y + depth, height), iso.p(x + width, y + depth, height), iso.p(x + width, y + depth / 2, height + 22), iso.p(x, y + depth / 2, height + 22)]
    canvas.polygon(back_roof, shade(roof, 1.12), shade(roof, 0.72))
    canvas.polygon(front_roof, roof, shade(roof, 0.62))
    door = [iso.p(x + width * 0.42, y + depth + 0.2, 0), iso.p(x + width * 0.62, y + depth + 0.2, 0), iso.p(x + width * 0.62, y + depth + 0.2, height * 0.58), iso.p(x + width * 0.42, y + depth + 0.2, height * 0.58)]
    canvas.polygon(door, '#5B4636', '#3E3128')
    window = [iso.p(x + width * 0.12, y + depth + 0.25, height * 0.42), iso.p(x + width * 0.30, y + depth + 0.25, height * 0.42), iso.p(x + width * 0.30, y + depth + 0.25, height * 0.68), iso.p(x + width * 0.12, y + depth + 0.25, height * 0.68)]
    canvas.polygon(window, '#8FC7D4', '#557F88')


def tree(canvas, iso, x, y, size=1.0):
    iso_cylinder(canvas, iso, x, y, 0, 4 * size, 24 * size, '#8A5A3B', 16)
    iso_sphere(canvas, iso, x, y, 34 * size, 15 * size, '#4E8B57', False)
    iso_sphere(canvas, iso, x - 8 * size, y + 3 * size, 29 * size, 10 * size, '#67A866', False)


def solar_panel(canvas, iso, x, y, z=18, width=42, depth=28):
    iso_box(canvas, iso, x, y, z, width, depth, 3, '#274C68', False)
    for i in range(1, 4):
        canvas.line([iso.p(x + width * i / 4, y, z + 3.2), iso.p(x + width * i / 4, y + depth, z + 3.2)], '#6E9AB5', 0.8)
    for i in range(1, 3):
        canvas.line([iso.p(x, y + depth * i / 3, z + 3.2), iso.p(x + width, y + depth * i / 3, z + 3.2)], '#6E9AB5', 0.8)


def bar_chart(canvas, iso, x, y, values=(18, 30, 44), color='#2E7D5B'):
    iso_box(canvas, iso, x - 5, y - 5, 0, 65, 35, 4, '#D9CBB5', False)
    for i, value in enumerate(values):
        iso_box(canvas, iso, x + i * 18, y, 4, 11, 20, value, shade(color, 0.85 + i * 0.12), False)


def coin_stack(canvas, iso, x, y, count=4):
    for i in range(count):
        iso_cylinder(canvas, iso, x, y, i * 4, 10, 3.5, '#E8B84A', 20)


def egg_tray(canvas, iso, x, y, z=0):
    iso_box(canvas, iso, x, y, z, 58, 38, 7, '#B9A98E')
    for row in range(2):
        for column in range(4):
            egg(canvas, iso, x + 8 + column * 14, y + 10 + row * 18, z + 10, 0.75)


def tablet(canvas, iso, x, y, z=12):
    iso_box(canvas, iso, x, y, z, 58, 40, 4, '#31443D')
    screen = [iso.p(x + 4, y + 4, z + 4.2), iso.p(x + 54, y + 4, z + 4.2), iso.p(x + 54, y + 36, z + 4.2), iso.p(x + 4, y + 36, z + 4.2)]
    canvas.polygon(screen, '#DDF2EC', '#1F5B49')
    for i, height in enumerate((8, 15, 23)):
        points = [iso.p(x + 10 + i * 13, y + 28, z + 4.5), iso.p(x + 18 + i * 13, y + 28, z + 4.5), iso.p(x + 18 + i * 13, y + 28 - height, z + 4.5), iso.p(x + 10 + i * 13, y + 28 - height, z + 4.5)]
        canvas.polygon(points, '#2E7D5B')


def scene_base(accent='#2E7D5B'):
    canvas = Canvas()
    canvas.rect(0, 0, 600, 340, '#F8F5EE')
    canvas.ellipse(510, 62, 72, 72, shade(accent, 1.65))
    canvas.ellipse(72, 292, 110, 42, '#EEE7DA')
    iso = Iso(300, 192, 2.0)
    canvas.polygon([iso.p(-72, -52, 0), iso.p(92, -52, 0), iso.p(92, 82, 0), iso.p(-72, 82, 0)], '#E9E2D5')
    return canvas, iso


def scene_chapter(number):
    canvas, iso = scene_base()
    if number == 1:
        iso_box(canvas, iso, -62, -12, 0, 34, 34, 12, '#8FC7A5')
        chicken(canvas, iso, -45, 5, 12, 0.85)
        iso_box(canvas, iso, -5, -42, 0, 36, 36, 18, '#E8B84A')
        egg_tray(canvas, iso, 0, -36, 18)
        iso_box(canvas, iso, 52, 18, 0, 34, 34, 12, '#D98B6A')
        chicken(canvas, iso, 69, 35, 12, 0.85, '#D9C7A7')
    elif number == 2:
        bar_chart(canvas, iso, -48, -20, (16, 28, 42, 55))
        coin_stack(canvas, iso, 48, 22, 5)
        coin_stack(canvas, iso, 68, 5, 3)
        tablet(canvas, iso, -58, 30, 8)
    elif number == 3:
        house(canvas, iso, -48, -38, 76, 54, 36)
        iso_cylinder(canvas, iso, 48, 22, 0, 8, 18, '#6FA8B5')
        iso_cylinder(canvas, iso, 66, 38, 0, 8, 18, '#6FA8B5')
        iso_box(canvas, iso, 30, -22, 0, 34, 12, 8, '#B9A98E')
    elif number == 4:
        iso_box(canvas, iso, -52, -5, 0, 30, 24, 34, '#D9B36C')
        iso_box(canvas, iso, -12, 18, 0, 30, 24, 28, '#C99B55')
        iso_box(canvas, iso, 28, -18, 0, 30, 24, 38, '#E0C384')
        iso_cylinder(canvas, iso, 52, 30, 0, 18, 10, '#8A5A3B')
        for x, y in [(-20, -30), (0, -35), (20, -30), (40, -35)]:
            iso_sphere(canvas, iso, x, y, 5, 4, '#E8B84A', False)
    elif number == 5:
        house(canvas, iso, -55, -35, 68, 48, 30, '#E8D8B8', '#D98B4A')
        iso_cylinder(canvas, iso, 30, -20, 30, 8, 12, '#596A63')
        iso_sphere(canvas, iso, 30, -20, 26, 7, '#F2C94C', False)
        chicken(canvas, iso, 5, 20, 0, 0.75, chick=True)
        chicken(canvas, iso, 35, 35, 0, 0.75, chick=True)
        chicken(canvas, iso, 60, 12, 0, 0.75, chick=True)
    elif number == 6:
        house(canvas, iso, -58, -38, 70, 48, 32, '#E8D8B8', '#C65D3B')
        chicken(canvas, iso, 25, -5, 8, 0.9, '#F7F1E3')
        chicken(canvas, iso, 52, 18, 8, 0.9, '#D9C7A7')
        egg_tray(canvas, iso, 5, 32, 0)
    elif number == 7:
        iso_box(canvas, iso, -48, -20, 0, 70, 45, 12, '#8FC7A5')
        canvas.polygon([iso.p(-20, 5, 12), iso.p(20, 5, 12), iso.p(20, 5, 65), iso.p(-20, 5, 65)], '#2E7D5B', '#174C38')
        canvas.line([iso.p(0, 4, 28), iso.p(0, 4, 50)], '#FFFFFF', 5)
        canvas.line([iso.p(-10, 4, 39), iso.p(10, 4, 39)], '#FFFFFF', 5)
        iso_cylinder(canvas, iso, 48, 28, 0, 13, 8, '#6FA8B5')
        iso_cylinder(canvas, iso, -55, 35, 0, 10, 16, '#D98B6A')
    elif number == 8:
        iso_box(canvas, iso, -52, -30, 0, 82, 55, 38, '#D9E2DF')
        door = [iso.p(-30, 25.2, 4), iso.p(18, 25.2, 4), iso.p(18, 25.2, 30), iso.p(-30, 25.2, 30)]
        canvas.polygon(door, '#8FC7D4', '#557F88')
        egg_tray(canvas, iso, -25, 35, 0)
        iso_cylinder(canvas, iso, 48, -5, 20, 10, 16, '#F2C94C')
    elif number == 9:
        tablet(canvas, iso, -58, -25, 12)
        bar_chart(canvas, iso, 20, -15, (14, 24, 36, 48))
        iso_box(canvas, iso, -20, 35, 0, 42, 28, 5, '#D9B36C')
        coin_stack(canvas, iso, 62, 30, 3)
    elif number == 10:
        egg_tray(canvas, iso, -58, -5, 0)
        iso_box(canvas, iso, 5, -25, 0, 45, 35, 20, '#B9A98E')
        iso_box(canvas, iso, 48, 5, 0, 38, 30, 16, '#D98B6A')
        iso_cylinder(canvas, iso, -25, 35, 0, 18, 8, '#6FA8B5')
        egg(canvas, iso, -25, 35, 12, 1.2)
    elif number == 11:
        bar_chart(canvas, iso, -55, -25, (12, 22, 34, 50), '#C65D3B')
        coin_stack(canvas, iso, 15, 15, 6)
        coin_stack(canvas, iso, 45, 30, 4)
        tablet(canvas, iso, 25, -35, 12)
    elif number == 12:
        house(canvas, iso, -58, -35, 66, 46, 30, '#E8D8B8', '#2E7D5B')
        solar_panel(canvas, iso, -45, -25, 55)
        tree(canvas, iso, 45, -15, 1.1)
        iso_cylinder(canvas, iso, 45, 35, 0, 14, 28, '#6FA8B5')
    return canvas


def cover_scene():
    canvas, iso = scene_base('#C65D3B')
    house(canvas, iso, -58, -38, 78, 54, 38, '#E8D8B8', '#C65D3B')
    chicken(canvas, iso, 30, 5, 0, 1.0)
    chicken(canvas, iso, 58, 28, 0, 0.9, '#D9C7A7')
    chicken(canvas, iso, 5, 38, 0, 0.75, chick=True)
    egg_tray(canvas, iso, 45, -35, 0)
    tree(canvas, iso, -65, 35, 0.9)
    return canvas


def conclusion_scene():
    canvas, iso = scene_base()
    for i, (x, color) in enumerate([(-55, '#8FC7A5'), (0, '#E8B84A'), (55, '#D98B6A')]):
        iso_box(canvas, iso, x - 15, -10, 0, 30, 30, 10 + i * 8, color)
        canvas.text(*iso.p(x, 5, 12 + i * 8), str(i + 1), 18, '#123C32', True, 'middle')
    return canvas
