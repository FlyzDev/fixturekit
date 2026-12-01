"""Narrow Plugwise XML placeholder audit; not a privacy guarantee."""
import xml.etree.ElementTree as ET

# Exact local tag names and documented placeholder conventions.
EXPECTED = {
    "short_id": {"abcdefgh"},
    "wifi_ip": {"", "127.0.0.2"},
    "lan_ip": {"", "127.0.0.1"},
    "ip_addresses": {"127.0.0.3"},
    "hostname": {"smile000000", "stretch000000"},
    "longitude": {"4.49"},
    "latitude": {"52.21"},
    "city": {"Sassenheim"},
    "postal_code": {"2171"},
}


class _BoundedTree(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.depth = self.nodes = 0

    def start(self, tag, attrs):
        self.depth += 1
        self.nodes += 1
        if self.depth > 64 or self.nodes > 200_000:
            raise ValueError("XML complexity limit")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise ValueError("XML DTD not supported")


def has_unmasked_field(text):
    """Parse UTF-8 XML; reject malformed XML, DTDs and complex targets."""
    try:
        root = ET.fromstring(text, parser=ET.XMLParser(target=_BoundedTree()))
    except ET.ParseError as exc:
        raise ValueError("invalid XML") from exc
    for element in root.iter():
        key = element.tag.rsplit("}", 1)[-1]
        if key in EXPECTED:
            if len(element) or (element.text or "").strip() not in EXPECTED[key]:
                return True
    return False
