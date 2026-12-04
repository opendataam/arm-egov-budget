import json
import re
from dataclasses import dataclass
from pathlib import Path

from lxml import etree


@dataclass
class ParsedXML:
    fields: list[dict]
    rows: list[dict]
    source_rows: int
    errors: list[str]

    @property
    def status(self) -> str:
        return "recovered" if self.errors else "ok"


def parse_xml_bytes(raw: bytes, source) -> ParsedXML:
    def parse(data: bytes):
        parser = etree.XMLParser(recover=False, resolve_entities=False, no_network=True, huge_tree=True)
        return etree.fromstring(data, parser=parser)

    errors = []
    try:
        root = parse(raw)
    except etree.XMLSyntaxError:
        cleaned, n_controls = re.subn(br"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)
        if not n_controls:
            raise
        root = parse(cleaned)
        errors.append(f"Removed {n_controls} forbidden XML 1.0 control bytes; original bytes are retained in data/raw")
    if root is None or root.tag != "DATAPACKET":
        raise ValueError(f"Not an e-gov XML datapacket: {source}")
    fields = [
        {
            "field_index": index,
            "name": element.get("attrname"),
            "field_type": element.get("fieldtype"),
            "width": element.get("WIDTH"),
            "subtype": element.get("SUBTYPE"),
        }
        for index, element in enumerate(root.xpath("./METADATA/FIELDS/FIELD"), 1)
    ]
    rows = [dict(element.attrib) for element in root.xpath("./ROWDATA/ROW")]
    source_rows = len(re.findall(br"<ROW(?:\s|>)", raw))
    if source_rows != len(rows):
        raise ValueError(f"XML parsing lost rows in {source}: {source_rows} source rows, {len(rows)} parsed rows")
    return ParsedXML(fields=fields, rows=rows, source_rows=source_rows, errors=errors)


def parse_xml(path: Path) -> ParsedXML:
    return parse_xml_bytes(path.read_bytes(), path)


def attributes_json(attributes: dict) -> str:
    return json.dumps(attributes, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
