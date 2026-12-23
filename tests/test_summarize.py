import json

import pytest

from tools.summarize import summarize


def row(kind, name, rid=1, digest="a", **details):
    return dict(kind=kind, name=name, id=rid, sha256=digest, details=details,
                parallax_token=bool(details.get("parallax_option")), height_token=True)


def report(first, second):
    lines = []
    for name, rows in [("one", first), ("two", second)]:
        lines.append(dict(catalog=name, sha256=name, entries=len(rows)))
        lines.extend(rows)
    return summarize(map(json.dumps, lines), {"one": "one", "two": "two"})


def test_split_must_match_id_and_catalog():
    base = row("image", "test.bimage7", format="Bc5Snorm", streamed=1)
    mip = row("image", "test.bimage7_mip0")
    assert report([base, mip], [])["missing_parts"] == 0
    for counts in (report([base], [mip]), report([base, dict(mip, id=2)], [])):
        assert counts["missing_parts"] == counts["extra_parts"] == 1
    assert report([base, mip, mip], [])["extra_parts"] == 1


def test_collisions_and_review_are_not_dropped():
    a = row("image", "A/A.bimage7", format=None, fields=[16, 5], streamed=0)
    b = dict(a, name="a\\a.bimage7", sha256="different")
    c = dict(row("image", ""), review="unnamed")
    result = report([a, c], [b])
    assert result["entries"] == 3
    assert result["case_or_separator_variants"] == result["different_payloads"] == {"image": 1}
    assert result["parse_review"] == {"image": 1}
    assert result["unknown_format_fields"] == {"[16, 5]": 2}


def test_height_binding_and_map_ids_are_catalog_local():
    height = row("image", "h.bimage7", format="Bc4Unorm", streamed=0)
    mat = row("material", "m", 2, program="arkDecal", parallax_option="1", slots=[["heightMap", "H.bimage7"]])
    route = row("File", "m.mapresources", 3, ids=[1, 2, 2, 4])
    result = report([mat, route], [height, route])
    assert result["parallax"]["option_1"] == 1
    assert not result["parallax_programs_with_height"]
    assert result["maps"][0]["unresolved_ids"] == [1, 4]
    assert result["maps"][1]["unresolved_ids"] == [2, 4]
    result = report([mat, height, route], [])
    assert result["maps"][0]["parallax_programs"] == {"arkdecal": 1}
    assert result["height_formats"] == {"Bc4Unorm": 1}


def test_wrong_sha_and_truncated_stream():
    header = json.dumps(dict(catalog="a", entries=1, sha256="abc"))
    with pytest.raises(ValueError, match="wrong catalog"):
        summarize([header], {"a": "def"})
    with pytest.raises(ValueError, match="truncated catalog"):
        summarize([header], {"a": "abc"})
