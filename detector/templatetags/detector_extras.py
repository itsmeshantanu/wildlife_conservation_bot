from django import template

register = template.Library()

# Real IUCN Red List categories mapped to their standard short codes.
# https://www.iucnredlist.org/resources/categories-and-criteria
_IUCN_CODES = {
    "least concern": "LC",
    "near threatened": "NT",
    "vulnerable": "VU",
    "endangered": "EN",
    "critically endangered": "CR",
    "extinct in the wild": "EW",
    "extinct": "EX",
    "data deficient": "DD",
}

# CSS modifier class per status, used for the stamp badge color.
_IUCN_CLASS = {
    "least concern": "stamp--lc",
    "near threatened": "stamp--nt",
    "vulnerable": "stamp--vu",
    "endangered": "stamp--en",
    "critically endangered": "stamp--cr",
    "extinct in the wild": "stamp--cr",
    "extinct": "stamp--cr",
    "data deficient": "stamp--dd",
}


@register.filter
def iucn_code(status):
    """'Critically Endangered' -> 'CR'. Falls back to '?' if unknown."""
    if not status:
        return "?"
    return _IUCN_CODES.get(status.strip().lower(), "?")


@register.filter
def iucn_class(status):
    """'Critically Endangered' -> 'stamp--cr'. Falls back to a neutral class."""
    if not status:
        return "stamp--dd"
    return _IUCN_CLASS.get(status.strip().lower(), "stamp--dd")
