"""Validate only the Wikidata evidence fields used by the pilot."""
import re

QID = r"Q[1-9][0-9]*"
UUID = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"


def require(ok, field):
    if not ok:
        raise ValueError(field)


def entity(data, q):
    require(isinstance(data, dict) and isinstance(data.get("entities"), dict), "entities")
    item = data["entities"].get(q)
    require(isinstance(item, dict), "entities.expected")
    require(re.fullmatch(QID, q) and item.get("id") == q, "entity.id")
    require(item.get("type") == "item", "entity.type")
    return item


def english(item, key, notes):
    values = item.get(key, {})
    require(isinstance(values, dict), key)
    if "en" not in values:
        notes.append(key+".en absent")
        return None
    entry = values["en"]
    field = key+".en.value"
    require(isinstance(entry, dict) and isinstance(entry.get("value"), str)
            and entry["value"].strip(), field)
    return entry["value"]


def accepted(item, prop, notes):
    if "claims" not in item:
        raise KeyError("claims")
    require(isinstance(item["claims"], dict), "claims")
    rows = item["claims"].get(prop, [])
    require(isinstance(rows, list), "claims."+prop)
    result = []
    for i, statement in enumerate(rows):
        field = f"claims.{prop}[{i}]"
        require(isinstance(statement, dict) and statement.get("type") == "statement", field+".type")
        rank = statement.get("rank")
        require(rank in ("normal", "preferred", "deprecated"), field+".rank")
        refs = statement.get("references", [])
        require(isinstance(refs, list) and all(isinstance(r, dict) and
                isinstance(r.get("snaks"), dict) for r in refs), field+".references")
        snak = statement.get("mainsnak")
        field += ".mainsnak"
        require(isinstance(snak, dict) and snak.get("property") == prop, field+".property")
        kind = snak.get("snaktype")
        if rank == "deprecated":
            notes.append(field+" deprecated")
        if kind in ("novalue", "somevalue"):
            require("datavalue" not in snak, field+".datavalue")
            notes.append(field+" "+kind)
            continue
        require(kind == "value", field+".snaktype")
        dv = snak.get("datavalue")
        field += ".datavalue"
        require(isinstance(dv, dict), field)
        value = dv.get("value")
        if prop in ("P136", "P31"):
            require(dv.get("type") == "wikibase-entityid" and isinstance(value, dict)
                    and value.get("entity-type") == "item", field+".value.entity-type")
            code = value.get("id")
            require(isinstance(code, str) and re.fullmatch(QID, code), field+".value.id")
            if "numeric-id" in value:
                require(type(value["numeric-id"]) is int and str(value["numeric-id"]) == code[1:],
                        field+".value.numeric-id")
        else:
            code = value
            require(dv.get("type") == "string" and isinstance(code, str)
                    and re.fullmatch(UUID, code), field+".value")
        if rank != "deprecated":
            result.append([code, rank, len(refs)])
    return result


def diagnostic(exc):
    if type(exc) in (KeyError, ValueError) and exc.args and isinstance(exc.args[0], str):
        field = exc.args[0]
        if field.startswith(("claims", "entity.", "entities", "labels", "descriptions", "lastrevid", "sitelinks")):
            return field
    return type(exc).__name__
