# Ebook – Élevage de volailles en Afrique

Support pratique et commercialisable consacré à l’élevage de volailles en Afrique.

## Téléchargement

**[Ebook_Elevage_Volailles_Afrique.pdf](./Ebook_Elevage_Volailles_Afrique.pdf)**

- 33 pages au format A4
- 12 chapitres pratiques
- 12 illustrations 3D vectorielles originales, plus la couverture et le plan d’action
- Check-lists, formules de calcul, glossaire et sources institutionnelles

## Sources

- `src/ebook_content.py` : contenu rédactionnel
- `src/ebook_pdf.py` : moteur PDF et illustrations 3D vectorielles
- `src/generate_ebook.py` : mise en page et génération
- `illustrations/` : illustrations SVG autonomes

## Régénérer le PDF

```bash
python3 src/generate_ebook.py
```

Le script utilise uniquement la bibliothèque standard de Python 3.
