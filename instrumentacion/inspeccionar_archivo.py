"""Describe un archivo candidato sin importarlo ni interpretar niveles acústicos."""

import argparse
import codecs
import csv
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

SAMPLE_BYTES = 64 * 1024
OLE_SIGNATURE = bytes.fromhex("d0cf11e0a1b11ae1")
BOM_ENCODINGS = (
    (codecs.BOM_UTF32_LE, "utf-32"),
    (codecs.BOM_UTF32_BE, "utf-32"),
    (codecs.BOM_UTF8, "utf-8-sig"),
    (codecs.BOM_UTF16_LE, "utf-16"),
    (codecs.BOM_UTF16_BE, "utf-16"),
)


def describe_zip(source):
    try:
        with zipfile.ZipFile(source) as archive:
            entries = archive.infolist()
            names = {entry.filename for entry in entries}
            workbook = "[Content_Types].xml" in names and "xl/workbook.xml" in names
            return {
                "contenedor": "libro OOXML" if workbook else "ZIP sin libro OOXML reconocido",
                "miembros_zip": len(entries),
                "bytes_descomprimidos_declarados": sum(entry.file_size for entry in entries),
                "hojas_de_datos_declaradas": sum(
                    bool(re.fullmatch(r"xl/worksheets/sheet\d+\.xml", name)) for name in names
                ),
                "macros_declaradas": any(name.lower().endswith("/vbaproject.bin") for name in names),
                "entradas_cifradas": any(entry.flag_bits & 1 for entry in entries),
            }
    except (zipfile.BadZipFile, UnicodeError):
        return {"contenedor": "firma ZIP con directorio central ilegible"}


def describe_text(sample):
    encoding = next((name for bom, name in BOM_ENCODINGS if sample.startswith(bom)), "utf-8")
    try:
        text = codecs.getincrementaldecoder(encoding)(errors="strict").decode(sample, final=False)
    except UnicodeError:
        return {"contenedor": "no identificado"}
    if not text or any(ord(ch) < 32 and ch not in "\r\n\t" for ch in text):
        return {"contenedor": "no identificado"}

    lines = text.splitlines()
    if len(sample) == SAMPLE_BYTES and not text.endswith(("\r", "\n")):
        lines = lines[:-1]

    result = {"contenedor": "texto", "codificacion_compatible": encoding}
    if len(lines) >= 2:
        try:
            dialect = csv.Sniffer().sniff("\n".join(lines[:30]), delimiters=",;\t|")
        except csv.Error:
            pass
        else:
            result["delimitador_candidato"] = dialect.delimiter
    return result


def inspect_file(path):
    sha = hashlib.sha256()
    with path.open("rb") as source:
        original = os.fstat(source.fileno())
        sample = source.read(SAMPLE_BYTES)
        sha.update(sample)
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)

        if sample.startswith(OLE_SIGNATURE):
            details = {"contenedor": "OLE/CFB (puede contener XLS; contenido aún sin identificar)"}
        elif sample.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
            details = describe_zip(source)
        else:
            details = describe_text(sample)

        current = os.fstat(source.fileno())
        if (current.st_size, current.st_mtime_ns) != (original.st_size, original.st_mtime_ns):
            raise ValueError("El archivo cambió durante la lectura.")

    return {
        "extension_declarada": path.suffix.lower(),
        "bytes": original.st_size,
        "sha256": sha.hexdigest(),
        "procedencia": "sin certificar mediante esta herramienta",
        **details,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path, help="Copia local del archivo original generado por el exportador")
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_file(args.archivo), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        print(f"No se pudo inspeccionar la muestra ({type(error).__name__}).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
