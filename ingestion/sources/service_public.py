"""Reader for the official open-data export of Service-Public.gouv.fr procedure sheets.

Dataset (Licence Ouverte / Etalab 2.0, updated daily):
https://www.data.gouv.fr/datasets/fiches-pratiques-et-ressources-de-service-public-gouv-fr-particuliers
Source: Service-Public.gouv.fr / DILA.
"""
import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import requests

EXPORT_URL = "https://www.data.gouv.fr/api/1/datasets/r/0ed10f28-d197-4324-97b3-037f625095ac"
SHEET_URL = "https://www.service-public.gouv.fr/particuliers/vosdroits/{id}"
DC = "{http://purl.org/dc/elements/1.1/}"


def download_export(target: Path) -> Path:
    """Download the export file once and keep it locally."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(EXPORT_URL, stream=True, timeout=120) as response:
        response.raise_for_status()
        with open(target, "wb") as handle:
            for chunk in response.iter_content(chunk_size=1 << 20):
                handle.write(chunk)
    return target


def parse_sheet(xml_bytes: bytes) -> dict | None:
    """Extract the useful fields of one <Publication> XML document."""
    root = ET.fromstring(xml_bytes)
    if root.tag != "Publication":
        return None
    sheet_id = root.get("ID", "")
    # The breadcrumb starts with the site root ("Accueil particuliers"); the theme comes next.
    breadcrumb = [
        n.text.strip()
        for n in root.iter("Niveau")
        if n.text and n.text.strip() and not n.text.strip().lower().startswith("accueil")
    ]
    modified = None
    for date in root.iter(f"{DC}date"):
        text = (date.text or "").strip()
        if text.lower().startswith("modified"):
            modified = text.split()[-1]
    return {
        "source_id": sheet_id,
        "title": (root.findtext(f"{DC}title") or "").strip(),
        "description": (root.findtext(f"{DC}description") or "").strip(),
        "sheet_type": root.get("type", ""),
        "category": breadcrumb[0] if breadcrumb else "",
        "subjects": [s.text.strip() for s in root.iter(f"{DC}subject") if s.text and s.text.strip()],
        "url": SHEET_URL.format(id=sheet_id),
        "modified_at": modified,
    }


def iter_sheets(export_path: Path, only_prefix: str = "F"):
    """Yield the raw sheets found in the export (a zip of XML files, or a single XML file)."""
    data = export_path.read_bytes()
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for name in archive.namelist():
                base = Path(name).name
                if base.startswith(only_prefix) and base.endswith(".xml"):
                    sheet = parse_sheet(archive.read(name))
                    if sheet:
                        yield sheet
    else:
        sheet = parse_sheet(data)
        if sheet:
            yield sheet
