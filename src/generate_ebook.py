from pathlib import Path

from ebook_content import CHAPTERS
from ebook_pdf import (
    PAGE_HEIGHT,
    PAGE_WIDTH,
    Canvas,
    conclusion_scene,
    cover_scene,
    pdf_escape,
    scene_chapter,
    text_width,
    rgb,
)

ROOT = Path(__file__).resolve().parents[1]
GREEN = '#123C32'
GREEN_2 = '#2E7D5B'
GOLD = '#E8B84A'
TERRA = '#C65D3B'
CREAM = '#F8F5EE'
INK = '#23332D'
MUTED = '#5F6F68'
LIGHT = '#E9E2D5'
PALE_GREEN = '#E4F0E9'
PALE_GOLD = '#FBF1D9'
WHITE = '#FFFFFF'


def wrap_text(text, width, size, bold=False):
    lines = []
    for raw_line in str(text).split('\n'):
        words = raw_line.split()
        if not words:
            lines.append('')
            continue
        current = words[0]
        for word in words[1:]:
            candidate = current + ' ' + word
            if text_width(candidate, size, bold) <= width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


class Page:
    def __init__(self, number, section, dark=False):
        self.number = number
        self.section = section
        self.dark = dark
        self.commands = []
        if dark:
            self.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, GREEN)
        else:
            self.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, CREAM)
            self.text(48, 26, 'Élevage de volailles en Afrique'.upper(), 7.5, MUTED)
            self.text(PAGE_WIDTH - 48, 26, section.upper(), 7.5, MUTED, anchor='end')
            self.line([(48, 42), (PAGE_WIDTH - 48, 42)], LIGHT, 0.8)

    def rect(self, x, y, width, height, fill, stroke=None, line_width=1):
        py = PAGE_HEIGHT - y - height
        stroke_command = ''
        if stroke:
            stroke_command = f' {rgb(stroke)[0]:.3f} {rgb(stroke)[1]:.3f} {rgb(stroke)[2]:.3f} RG {line_width:.2f} w'
        self.commands.append(f'{rgb(fill)[0]:.3f} {rgb(fill)[1]:.3f} {rgb(fill)[2]:.3f} rg{stroke_command} {x:.2f} {py:.2f} {width:.2f} {height:.2f} re {"B" if stroke else "f"}')

    def line(self, points, color, width=1):
        mapped = [(x, PAGE_HEIGHT - y) for x, y in points]
        self.commands.append(f'{rgb(color)[0]:.3f} {rgb(color)[1]:.3f} {rgb(color)[2]:.3f} RG {width:.2f} w')
        self.commands.append(f'{mapped[0][0]:.2f} {mapped[0][1]:.2f} m')
        self.commands.extend(f'{x:.2f} {y:.2f} l' for x, y in mapped[1:])
        self.commands.append('S')

    def text(self, x, y, value, size=10, color=INK, bold=False, italic=False, anchor='start'):
        if anchor == 'middle':
            x -= text_width(value, size, bold) / 2
        elif anchor == 'end':
            x -= text_width(value, size, bold)
        font = 'F2' if bold else ('F3' if italic else 'F1')
        self.commands.append(f'BT /{font} {size:.2f} Tf {rgb(color)[0]:.3f} {rgb(color)[1]:.3f} {rgb(color)[2]:.3f} rg 1 0 0 1 {x:.2f} {PAGE_HEIGHT - y - size:.2f} Tm ({pdf_escape(value)}) Tj ET')

    def paragraph(self, text, x, y, width, size=9, leading=12, color=INK, bold=False, italic=False):
        lines = wrap_text(text, width, size, bold)
        for index, line in enumerate(lines):
            self.text(x, y + index * leading, line, size, color, bold, italic)
        return y + len(lines) * leading

    def section_heading(self, text, x, y, width):
        self.rect(x, y + 3, 18, 3, GOLD)
        self.text(x + 26, y, text, 12, GREEN, True)
        return y + 22

    def bullets(self, items, x, y, width, size=8.8, leading=11.4, color=INK):
        for item in items:
            self.rect(x, y + 4, 4, 4, GOLD)
            y = self.paragraph(item, x + 13, y, width - 13, size, leading, color) + 4
        return y

    def checklist(self, items, x, y, width, size=8.8, leading=11.2):
        for item in items:
            self.rect(x, y + 2, 8, 8, CREAM, MUTED, 0.8)
            y = self.paragraph(item, x + 16, y, width - 16, size, leading, INK) + 5
        return y

    def callout(self, title, text, x, y, width, fill=PALE_GREEN, accent=GREEN_2):
        lines = wrap_text(text, width - 30, 8.8)
        height = 34 + len(lines) * 11.4 + 10
        self.rect(x, y, width, height, fill)
        self.rect(x, y, 4, height, accent)
        self.text(x + 14, y + 10, title, 9.5, GREEN, True)
        self.paragraph(text, x + 14, y + 27, width - 30, 8.8, 11.4, INK)
        return y + height

    def table(self, headers, rows, x, y, width, col_widths=None):
        if col_widths is None:
            col_widths = [width / len(headers)] * len(headers)
        scale = width / sum(col_widths)
        col_widths = [value * scale for value in col_widths]
        header_height = 22
        self.rect(x, y, width, header_height, GREEN)
        cursor = x
        for header, column_width in zip(headers, col_widths):
            self.text(cursor + 6, y + 6, header, 7.8, WHITE, True)
            cursor += column_width
        y += header_height
        for row_index, row in enumerate(rows):
            cell_lines = [wrap_text(str(cell), column_width - 12, 7.7) for cell, column_width in zip(row, col_widths)]
            row_height = max(22, max(len(lines) for lines in cell_lines) * 9.4 + 10)
            self.rect(x, y, width, row_height, WHITE if row_index % 2 == 0 else LIGHT)
            cursor = x
            for lines, column_width in zip(cell_lines, col_widths):
                for line_index, line in enumerate(lines):
                    self.text(cursor + 6, y + 5 + line_index * 9.4, line, 7.7, INK)
                cursor += column_width
            self.line([(x, y + row_height), (x + width, y + row_height)], '#D8D1C4', 0.5)
            y += row_height
        return y + 12

    def illustration(self, canvas, x, y, width):
        scale = width / canvas.WIDTH
        height = canvas.HEIGHT * scale
        self.commands.append(canvas.pdf_commands(x, PAGE_HEIGHT - y - height, scale))
        return y + height

    def finish(self):
        if not self.dark:
            self.line([(48, 804), (PAGE_WIDTH - 48, 804)], LIGHT, 0.8)
            self.text(48, 814, self.section, 7.5, MUTED)
            self.text(PAGE_WIDTH - 48, 814, str(self.number), 8, GREEN, True, anchor='end')
        return self.commands


def write_pdf(path, pages, title):
    objects = [None] * 6
    objects[0] = b'<< /Type /Catalog /Pages 2 0 R >>'
    page_numbers = [7 + index for index in range(len(pages))]
    kids = ' '.join(f'{number} 0 R' for number in page_numbers)
    objects[1] = f'<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>'.encode()
    objects[2] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>'
    objects[3] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>'
    objects[4] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>'
    objects[5] = f'<< /Title ({pdf_escape(title)}) /Author ({pdf_escape("Édition originale")}) /Subject ({pdf_escape("Élevage de volailles en Afrique")}) /Creator (Generateur Python autonome) >>'.encode('ascii')
    page_objects = []
    content_objects = []
    for index, commands in enumerate(pages):
        content_number = 7 + len(pages) + index
        page_object = f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> /Contents {content_number} 0 R >>'.encode()
        stream = '\n'.join(commands).encode('ascii')
        content_object = f'<< /Length {len(stream)} >>\nstream\n'.encode() + stream + b'\nendstream'
        page_objects.append(page_object)
        content_objects.append(content_object)
    objects.extend(page_objects)
    objects.extend(content_objects)
    output = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        if obj is None:
            raise ValueError(f'Objet manquant {number}')
        offsets.append(len(output))
        output.extend(f'{number} 0 obj\n'.encode())
        output.extend(obj)
        output.extend(b'\nendobj\n')
    xref = len(output)
    output.extend(f'xref\n0 {len(objects) + 1}\n'.encode())
    output.extend(b'0000000000 65535 f \n')
    for offset in offsets[1:]:
        output.extend(f'{offset:010d} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R /Info 6 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    Path(path).write_bytes(output)


def cover_page():
    page = Page(1, 'Couverture', True)
    page.rect(48, 54, 54, 5, GOLD)
    page.text(48, 76, 'GUIDE PRATIQUE & BUSINESS PLAN', 10, GOLD, True)
    page.text(48, 122, 'Élevage de', 34, WHITE, True)
    page.text(48, 166, 'volailles', 40, WHITE, True)
    page.text(48, 214, 'en Afrique', 40, WHITE, True)
    page.paragraph('De la première poule au plan de vente : 12 chapitres pour structurer, gérer et développer votre exploitation.', 48, 272, 480, 12, 16, '#DCE8E1')
    page.illustration(cover_scene(), 48, 350, 499)
    page.rect(48, 664, 499, 1, '#3E6658')
    page.text(48, 684, '12 CHAPITRES  •  12 ILLUSTRATIONS 3D  •  ANNEXES PRATIQUES', 8.5, GOLD, True)
    page.text(48, 716, 'Édition originale', 10, WHITE, True)
    page.text(48, 736, 'Support de formation et d’aide à la décision', 9, '#DCE8E1')
    return page


def legal_page():
    page = Page(2, 'Notice éditoriale')
    y = 72
    y = page.section_heading('Avant de lire cet ebook', 48, y, 499) + 8
    y = page.paragraph('Cet ouvrage est un support d’formation et d’aide à la décision. Il ne remplace pas l’avis d’un vétérinaire, d’un nutritionniste, d’un technicien local ou d’un conseiller financier.', 48, y, 499, 10, 14) + 12
    y = page.paragraph('Les performances dépendent du pays, du climat, de la souche, de l’alimentation et des prix. Les exemples ne garantissent ni un niveau de production ni un bénéfice. Vérifiez les règles sanitaires, environnementales, fiscales et commerciales applicables là où vous élevez.', 48, y, 499, 10, 14) + 18
    y = page.section_heading('Comment utiliser le guide', 48, y, 499) + 4
    y = page.bullets([
        'Lisez les chapitres dans l’ordre pour construire votre projet.',
        'Utilisez les tableaux et check-lists comme supports de travail.',
        'Adaptez les formules à votre monnaie, à vos coûts et à vos clients.',
        'Consultez les annexes pour suivre chaque lot au quotidien.',
    ], 48, y, 499, 9.5, 13) + 16
    y = page.callout('Illustrations et droits', 'Les illustrations 3D sont des dessins vectoriels originaux créés pour cet ouvrage. Aucune image de stock n’est utilisée. Les sources institutionnelles sont mentionnées en fin de document.', 48, y, 499, PALE_GOLD, GOLD) + 16
    page.callout('Mention commerciale', 'Avant la vente, ajoutez les informations de votre éditeur, vos conditions de vente et, si vous en obtenez un, votre numéro ISBN. Les recommandations doivent être validées pour votre contexte local.', 48, y, 499, PALE_GREEN, GREEN_2)
    return page


def toc_page(number, entries, title):
    page = Page(number, 'Sommaire')
    y = 76
    y = page.section_heading(title, 48, y, 499) + 18
    for label, page_number in entries:
        lines = wrap_text(label, 405, 10.5, True)
        for index, line in enumerate(lines):
            page.text(48, y + index * 14, line, 10.5, GREEN, True)
        page.text(PAGE_WIDTH - 48, y, str(page_number), 10.5, TERRA, True, anchor='end')
        y += max(34, len(lines) * 14 + 12)
        page.line([(48, y - 8), (PAGE_WIDTH - 48, y - 8)], LIGHT, 0.6)
        y += 8
    return page


def chapter_first_page(chapter):
    number = 5 + (chapter['number'] - 1) * 2
    page = Page(number, f'Chapitre {chapter["number"]:02d}')
    y = 70
    page.text(48, y, f'CHAPITRE {chapter["number"]:02d}', 9, TERRA, True)
    y += 24
    title_lines = wrap_text(chapter['title'], 499, 22, True)
    for index, line in enumerate(title_lines):
        page.text(48, y + index * 27, line, 22, GREEN, True)
    y += len(title_lines) * 27 + 8
    y = page.paragraph(chapter['subtitle'], 48, y, 499, 10.5, 14, MUTED) + 14
    illustration_height = 499 * Canvas.HEIGHT / Canvas.WIDTH
    y = page.illustration(scene_chapter(chapter['number']), 48, y, 499) + 20
    left_y = page.section_heading('Objectifs', 48, y, 235)
    left_y = page.bullets(chapter['objectives'], 48, left_y, 235, 8.7, 11.2)
    right_y = page.section_heading('À retenir', 312, y, 235)
    right_y = page.bullets(chapter['key_points'], 312, right_y, 235, 8.7, 11.2)
    bottom = max(left_y, right_y) + 8
    page.callout('Conseil de terrain', chapter['tip'], 48, bottom, 499)
    if bottom + 90 > 795:
        raise ValueError(f'Débordement chapitre {chapter["number"]} page 1 : {bottom}')
    return page


def chapter_second_page(chapter):
    number = 6 + (chapter['number'] - 1) * 2
    page = Page(number, f'Chapitre {chapter["number"]:02d} · Pratique')
    y = 68
    page.text(48, y, chapter['title'], 16, GREEN, True)
    y += 30
    for section in chapter['sections']:
        y = page.section_heading(section['heading'], 48, y, 499) + 2
        for paragraph in section.get('paragraphs', []):
            y = page.paragraph(paragraph, 48, y, 499, 8.8, 11.5) + 5
        if section.get('bullets'):
            y = page.bullets(section['bullets'], 48, y, 499, 8.6, 11.1) + 8
        y += 6
    table = chapter['table']
    y = page.section_heading('Repères pratiques', 48, y, 499) + 2
    y = page.table(table['headers'], table['rows'], 48, y, 499, [130, 190, 179])
    y = page.section_heading('Check-list', 48, y, 499) + 2
    y = page.checklist(chapter['checklist'], 48, y, 499, 8.5, 10.8)
    y += 8
    page.callout('À retenir', chapter['tip'], 48, y, 499, PALE_GOLD, GOLD)
    if y + 90 > 795:
        raise ValueError(f'Débordement chapitre {chapter["number"]} page 2 : {y}')
    return page


def conclusion_page():
    page = Page(29, 'Plan d’action')
    y = 72
    y = page.section_heading('Conclusion', 48, y, 499) + 4
    y = page.paragraph('Réussir un élevage de volailles en Afrique repose sur une chaîne simple : choix éclairé, bâtiment adapté, alimentation sûre, santé préventive, registres rigoureux et vente régulière.', 48, y, 499, 10, 14) + 12
    y = page.illustration(conclusion_scene(), 48, y, 499) + 18
    phases = [
        ('Jours 1 à 30', 'Choisissez le produit, interrogez les clients, chiffrez le budget et préparez le site.'),
        ('Jours 31 à 60', 'Préparez le bâtiment, sécurisez l’eau et l’aliment, puis démarrez un lot pilote.'),
        ('Jours 61 à 90', 'Suivez les indicateurs, corrigez les dérives et organisez la première vente.'),
    ]
    for title, text in phases:
        y = page.section_heading(title, 48, y, 499) + 2
        y = page.paragraph(text, 48, y, 499, 9.2, 12) + 10
    page.callout('Règle d’or', 'N’augmentez la capacité qu’après un lot pilote stable, des clients identifiés et une trésorerie capable de financer le cycle suivant.', 48, y, 499)
    return page


def annex_a_page():
    page = Page(30, 'Annexe A · Check-lists')
    y = 72
    y = page.section_heading('Annexe A — Check-lists de démarrage', 48, y, 499) + 10
    sections = [
        ('Avant d’acheter', ['Client et prix identifiés', 'Budget et trésorerie calculés', 'Site et règles locales vérifiés']),
        ('Avant chaque lot', ['Bâtiment nettoyé et désinfecté', 'Eau et aliment contrôlés', 'Poussins ou œufs commandés avec traçabilité']),
        ('Chaque jour', ['Effectif et mortalités notés', 'Consommation d’eau et d’aliment observée', 'Problèmes sanitaires signalés']),
        ('Avant la vente', ['Produits triés et emballés', 'Transport et acheteur confirmés', 'Facturation et suivi des créances préparés']),
    ]
    for title, items in sections:
        y = page.section_heading(title, 48, y, 499) + 2
        y = page.checklist(items, 48, y, 499, 9, 12) + 10
    return page


def annex_b_page():
    page = Page(31, 'Annexe B · Formules')
    y = 72
    y = page.section_heading('Annexe B — Formules et fiche de suivi', 48, y, 499) + 10
    formulas = [
        ('Coût complet par unité', 'Total des coûts du lot / unités vendables'),
        ('Conversion alimentaire', 'Aliment distribué / gain de poids'),
        ('Mortalité', 'Animaux morts / effectif initial x 100'),
        ('Taux de ponte', 'Œufs collectés / poules en production x 100'),
        ('Marge unitaire', 'Prix de vente - coût variable par unité'),
        ('Seuil de rentabilité', 'Charges fixes / marge sur coût variable'),
    ]
    for title, formula in formulas:
        y = page.section_heading(title, 48, y, 499) + 2
        y = page.paragraph(formula, 48, y, 499, 9.2, 12) + 8
    y = page.section_heading('Fiche de lot — modèle à reproduire', 48, y, 499) + 4
    rows = [
        ['Date / lot', '________________', 'Effectif', '____________'],
        ['Aliment', '________________', 'Coût/kg', '____________'],
        ['Mortalités', '_______________', 'Ventes', '____________'],
        ['Recettes', '_______________', 'Dépenses', '____________'],
    ]
    y = page.table(['Champ', 'Valeur', 'Champ', 'Valeur'], rows, 48, y, 499, [90, 160, 90, 159])
    page.callout('Conseil', 'Conservez les fiches de tous les lots pour comparer les performances et documenter vos décisions.', 48, y, 499)
    return page


def annex_c_page():
    page = Page(32, 'Annexe C · Glossaire')
    y = 72
    y = page.section_heading('Annexe C — Glossaire', 48, y, 499) + 10
    terms = [
        ('Broiler', 'Volaile élevée pour la production de viande dans un cycle court.'),
        ('Poulette', 'Poule jeune élevée avant le début de la ponte.'),
        ('Pondeuse', 'Volaile suivie pour sa production d’œufs.'),
        ('Conversion alimentaire', 'Rapport entre l’aliment distribué et le gain de poids ou la production.'),
        ('Biosécurité', 'Ensemble des mesures empêchant l’introduction et la diffusion des agents pathogènes.'),
        ('Quarantaine', 'Isolement temporaire des nouveaux animaux pour les observer.'),
        ('Chaîne du froid', 'Conditions de température qui préservent l’efficacité d’un vaccin.'),
        ('Coût complet', 'Ensemble des coûts directement et indirectement liés à l’unité produite.'),
        ('Fonds de roulement', 'Trésorerie nécessaire pour financer le cycle d’exploitation.'),
        ('Traçabilité', 'Capacité de suivre l’origine, les étapes et la destination d’un lot.'),
    ]
    for term, definition in terms:
        y = page.section_heading(term, 48, y, 499) + 1
        y = page.paragraph(definition, 48, y, 499, 8.8, 11.2) + 7
    return page


def annex_d_page():
    page = Page(33, 'Annexe D · Sources')
    y = 72
    y = page.section_heading('Annexe D — Sources et mention éditoriale', 48, y, 499) + 10
    y = page.paragraph('Pour approfondir et actualiser les recommandations, consultez les institutions et les professionnels de votre pays.', 48, y, 499, 9.5, 13) + 12
    sources = [
        ('FAO — fao.org', 'Production animale, alimentation, santé animale et développement durable.'),
        ('WOAH — woah.org', 'Code sanitaire des animaux terrestres et mesures de biosécurité.'),
        ('Services vétérinaires nationaux', 'Réglementation, vaccination, diagnostic et gestion des maladies.'),
        ('Fournisseurs de souches et d’aliments', 'Recommandations techniques propres aux produits utilisés.'),
        ('Chambres d’agriculture et coopératives', 'Marchés, prix, organisation de la production et formation locale.'),
    ]
    for title, description in sources:
        y = page.section_heading(title, 48, y, 499) + 1
        y = page.paragraph(description, 48, y, 499, 9, 12) + 8
    y = page.callout('Mention éditoriale', 'Ouvrage pédagogique original. Les illustrations vectorielles 3D ont été créées pour ce PDF. Les recommandations doivent être adaptées au contexte local et validées par des professionnels qualifiés.', 48, y, 499, PALE_GOLD, GOLD) + 14
    page.callout('Pour vendre cet ebook', 'Ajoutez votre éditeur, vos conditions de vente et vos mentions légales. Si vous vendez le PDF avec les sources modifiables, précisez les droits d’adaptation et de redistribution.', 48, y, 499, PALE_GREEN, GREEN_2)
    return page


def build():
    pages = [cover_page(), legal_page()]
    first_entries = [(f'{chapter["number"]:02d}. {chapter["title"]}', 5 + (chapter['number'] - 1) * 2) for chapter in CHAPTERS[:7]]
    second_entries = [(f'{chapter["number"]:02d}. {chapter["title"]}', 5 + (chapter['number'] - 1) * 2) for chapter in CHAPTERS[7:]]
    second_entries += [('Plan d’action sur 90 jours', 29), ('Annexes A à D', 30)]
    pages.append(toc_page(3, first_entries, 'Sommaire — Chapitres 1 à 7'))
    pages.append(toc_page(4, second_entries, 'Sommaire — Chapitres 8 à 12 et annexes'))
    for chapter in CHAPTERS:
        pages.append(chapter_first_page(chapter))
        pages.append(chapter_second_page(chapter))
    pages.extend([conclusion_page(), annex_a_page(), annex_b_page(), annex_c_page(), annex_d_page()])
    if len(pages) != 33:
        raise ValueError(f'Nombre de pages inattendu : {len(pages)}')
    return [page.finish() for page in pages]


def main():
    illustrations = ROOT / 'illustrations'
    illustrations.mkdir(exist_ok=True)
    (ROOT / 'src').mkdir(exist_ok=True)
    (illustrations / 'couverture.svg').write_text(cover_scene().to_svg('Couverture — élevage de volailles en Afrique'))
    (illustrations / 'plan_action.svg').write_text(conclusion_scene().to_svg('Plan d’action sur 90 jours'))
    for chapter in CHAPTERS:
        canvas = scene_chapter(chapter['number'])
        (illustrations / f'chapitre_{chapter["number"]:02d}.svg').write_text(canvas.to_svg(f'Chapitre {chapter["number"]:02d} — {chapter["title"]}'))
    pages = build()
    output = ROOT / 'Ebook_Elevage_Volailles_Afrique.pdf'
    write_pdf(output, pages, 'Élevage de volailles en Afrique — Guide pratique et business plan')
    print(f'PDF généré : {output} ({output.stat().st_size} octets, {len(pages)} pages)')
    print(f'Illustrations SVG : {len(list(illustrations.glob("*.svg")))}')


if __name__ == '__main__':
    main()
