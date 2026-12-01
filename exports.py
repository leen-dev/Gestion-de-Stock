"""Exports Excel, CSV et PDF."""
from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BLEU = "#1F4E9C"


def excel(feuilles: dict) -> bytes:
    """feuilles = {nom de feuille: DataFrame}. Mise en forme simple et lisible."""
    tampon = BytesIO()
    with pd.ExcelWriter(tampon, engine="openpyxl") as writer:
        for nom, df in feuilles.items():
            df.to_excel(writer, sheet_name=nom[:31], index=False)
            ws = writer.sheets[nom[:31]]
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor=BLEU[1:])
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            for i, col in enumerate(df.columns, 1):
                largeur = max([len(str(col))] + [len(str(v)) for v in df[col].head(200)]) + 2
                ws.column_dimensions[get_column_letter(i)].width = min(largeur, 45)
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
    return tampon.getvalue()


def csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False, sep=";").encode("utf-8-sig")


def pdf_stock(df: pd.DataFrame, titre: str = "État du stock") -> bytes:
    tampon = BytesIO()
    doc = SimpleDocTemplate(tampon, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=titre)
    st_titre = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=16, textColor=colors.HexColor(BLEU), spaceAfter=4)
    st_meta = ParagraphStyle("m", fontName="Helvetica", fontSize=9, textColor=colors.grey, spaceAfter=10)
    entetes = ["Réf.", "Produit", "Catégorie", "Fournisseur", "Stock", "Seuil", "Valeur (FCFA)", "Statut"]
    lignes = [entetes]
    for _, r in df.iterrows():
        lignes.append([r["reference"], r["nom"], r["categorie"], r["fournisseur"] or "", f"{int(r['stock'])}",
                       f"{int(r['seuil'])}", f"{r['valeur']:,.0f}".replace(",", " "), r["statut"]])
    table = Table(lignes, repeatRows=1, colWidths=[1.6 * cm, 6.5 * cm, 4 * cm, 4.5 * cm, 1.6 * cm, 1.6 * cm, 3.4 * cm, 2.8 * cm])
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(BLEU)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (4, 0), (6, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF3FA")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D0D7E5")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for i, r in enumerate(df.itertuples(), 1):
        if r.statut == "Rupture":
            style.append(("TEXTCOLOR", (7, i), (7, i), colors.HexColor("#C0392B")))
        elif r.statut == "À commander":
            style.append(("TEXTCOLOR", (7, i), (7, i), colors.HexColor("#B9770E")))
    table.setStyle(TableStyle(style))
    total = f"{df['valeur'].sum():,.0f}".replace(",", " ")
    doc.build([
        Paragraph(titre, st_titre),
        Paragraph(f"Édité le {datetime.now():%d/%m/%Y à %H:%M} | {len(df)} produits | Valeur du stock : {total} FCFA", st_meta),
        table,
        Spacer(1, 6),
    ])
    return tampon.getvalue()
