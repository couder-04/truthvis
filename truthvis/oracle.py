"""Second answer computation.

The functions here do not call ``answers.py``. Verify treats agreement between
this module and the stored key as the symbolic check, then (where cheap) checks
pixels as well.
"""

from __future__ import annotations


def recompute(template: str, facts: dict) -> str:
    if template == "bar_tallest":
        ranking = sorted(enumerate(facts["values"]), key=lambda item: (-item[1], item[0]))
        return str(facts["categories"][ranking[0][0]])
    if template == "bar_shortest":
        ranking = sorted(enumerate(facts["values"]), key=lambda item: (item[1], item[0]))
        return str(facts["categories"][ranking[0][0]])
    if template == "bar_value":
        mapping = {cat: int(val) for cat, val in zip(facts["categories"], facts["values"])}
        return str(mapping[facts["query_category"]])
    if template == "line_max":
        series = {row["name"]: row["ys"] for row in facts["series"]}
        return str(int(max(series[facts["query_series"]])))
    if template == "pie_largest":
        ranking = sorted(enumerate(facts["values"]), key=lambda item: (-item[1], item[0]))
        return str(facts["categories"][ranking[0][0]])
    if template == "table_cell":
        row_index = {name: i for i, name in enumerate(facts["rows"])}[facts["query_row"]]
        col_index = {name: i for i, name in enumerate(facts["columns"])}[facts["query_col"]]
        return str(int(facts["values"][row_index][col_index]))
    if template == "gauge_read":
        return str(int(round(float(facts["value"]))))
    if template == "count_objects":
        wanted_shape = facts["query_shape"]
        wanted_color = facts["query_color_name"]
        matched = [
            obj
            for obj in facts["objects"]
            if obj["shape"] == wanted_shape and obj["color_name"] == wanted_color
        ]
        return str(len(matched))
    if template == "spatial_relation":
        by_id = {obj["id"]: obj for obj in facts["objects"]}
        first = by_id[facts["query_a"]]
        second = by_id[facts["query_b"]]
        if facts["relation"] == "left_of":
            delta = (first["x"] + first["w"] / 2.0) - (second["x"] + second["w"] / 2.0)
        else:
            delta = (first["y"] + first["h"] / 2.0) - (second["y"] + second["h"] / 2.0)
        return "yes" if delta < 0 else "no"
    raise KeyError(template)
