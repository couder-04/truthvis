"""Answer key computed at generation time.

This module is the writer of the stored answer. ``oracle.py`` recomputes the
same quantity with separate code. Verify requires the two strings to match.
"""

from __future__ import annotations

from truthvis.spec import ANSWER_TYPE, tolerance_for


def canonical(template: str, facts: dict) -> str:
    if template == "bar_tallest":
        winner = facts["categories"][0]
        best = facts["values"][0]
        for cat, val in zip(facts["categories"], facts["values"]):
            if val > best:
                best = val
                winner = cat
        return str(winner)
    if template == "bar_shortest":
        winner = facts["categories"][0]
        best = facts["values"][0]
        for cat, val in zip(facts["categories"], facts["values"]):
            if val < best:
                best = val
                winner = cat
        return str(winner)
    if template == "bar_value":
        cat = facts["query_category"]
        index = list(facts["categories"]).index(cat)
        return str(int(facts["values"][index]))
    if template == "line_max":
        name = facts["query_series"]
        for series in facts["series"]:
            if series["name"] == name:
                peak = series["ys"][0]
                for value in series["ys"]:
                    if value > peak:
                        peak = value
                return str(int(peak))
        raise KeyError(name)
    if template == "pie_largest":
        winner = facts["categories"][0]
        best = facts["values"][0]
        for cat, val in zip(facts["categories"], facts["values"]):
            if val > best:
                best = val
                winner = cat
        return str(winner)
    if template == "table_cell":
        row = list(facts["rows"]).index(facts["query_row"])
        col = list(facts["columns"]).index(facts["query_col"])
        return str(int(facts["values"][row][col]))
    if template == "gauge_read":
        return str(int(facts["value"]))
    if template == "count_objects":
        total = 0
        for obj in facts["objects"]:
            if obj["shape"] == facts["query_shape"] and obj["color_name"] == facts["query_color_name"]:
                total += 1
        return str(total)
    if template == "spatial_relation":
        by_id = {obj["id"]: obj for obj in facts["objects"]}
        left = by_id[facts["query_a"]]
        right = by_id[facts["query_b"]]
        if facts["relation"] == "left_of":
            a_pos = left["x"] + left["w"] / 2.0
            b_pos = right["x"] + right["w"] / 2.0
            return "yes" if a_pos < b_pos else "no"
        a_pos = left["y"] + left["h"] / 2.0
        b_pos = right["y"] + right["h"] / 2.0
        return "yes" if a_pos < b_pos else "no"
    raise KeyError(template)


def aliases_for(template: str, answer: str) -> list[str]:
    if template in {"bar_tallest", "bar_shortest"}:
        return [answer, f"bar {answer}", f"Bar {answer}", f"category {answer}", f"Category {answer}"]
    if template == "pie_largest":
        return [answer, f"slice {answer}", f"Slice {answer}", f"category {answer}", f"Category {answer}"]
    if template == "spatial_relation":
        if answer == "yes":
            return ["yes", "Yes", "true", "True"]
        return ["no", "No", "false", "False"]
    aliases = [answer]
    if answer.isdigit():
        aliases.append(f"{answer}.0")
    return aliases


def package(template: str, facts: dict) -> dict:
    answer = canonical(template, facts)
    return {
        "answer": answer,
        "answer_type": ANSWER_TYPE[template],
        "aliases": aliases_for(template, answer),
        "tolerance": tolerance_for(template),
    }
