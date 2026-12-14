#!/usr/bin/env python3
"""Render a sourced USD financial summary from JSON, without network access.

Usage: python scripts/render_financial_summary.py input.json output.png
       python scripts/render_financial_summary.py input.json output.png --record audit.json

Values use USD millions, USD per share, fractional percentages (0.15 = 15%),
or multiples. No values are fetched, inferred, scaled, or filled by this script.
See assets/example-financial-summary.json for the complete input shape.
"""
from __future__ import annotations

import argparse
from datetime import date
import ipaddress
import json
import math
from pathlib import Path
import re
import sys
import textwrap
from urllib.parse import urlsplit

# Stable report order; labels may preserve a more precise issuer definition.
METRICS = (
    ("Revenue", "USDm"), ("Revenue YoY", "%"),
    ("Gross profit", "USDm"), ("Gross margin", "%"),
    ("EBITDA", "USDm"), ("EBITDA YoY", "%"), ("EBITDA margin", "%"),
    ("EBIT", "USDm"), ("EBIT margin", "%"),
    ("Net income", "USDm"), ("Net margin", "%"), ("Diluted EPS", "USD"), ("EPS YoY", "%"),
    ("Net debt", "USDm"), ("Net debt / EBITDA", "x"), ("Capex", "USDm"),
    ("Capex YoY", "%"), ("Capex / revenue", "%"), ("Free cash flow", "USDm"),
    ("FCF / EBITDA", "%"), ("Market capitalization", "USDm"),
    ("Enterprise value", "USDm"), ("EV / revenue", "x"),
    ("EV / EBITDA", "x"), ("P/E", "x"),
)
UNITS = dict(METRICS)
DISPLAY_LABELS = {
    "Revenue YoY": "YoY", "Gross profit": "Gross Profit", "Gross margin": "Gross Margin",
    "EBITDA YoY": "YoY", "EBITDA margin": "EBITDA Margin", "EBIT margin": "EBIT Margin",
    "Net income": "Net Income", "Net margin": "Net Margin", "Net debt": "Net Debt",
    "Net debt / EBITDA": "Net Debt/EBITDA", "Capex / revenue": "Capex/Revenue",
    "Free cash flow": "FCF", "FCF / EBITDA": "FCF/EBITDA",
    "Market capitalization": "Market Cap", "Enterprise value": "EV",
    "EV / revenue": "EV/Revenue", "EV / EBITDA": "EV/EBITDA",
}
DISPLAY_UNITS = {"USDm": "USD m", "USD": "USD/share", "%": "%", "x": "x"}
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
NAVY, ESTIMATE_BLUE, BAND = "#18344D", "#476D8B", "#F0F3F5"
MISSING, NONMEANINGFUL = "n.a.", "n.m."


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean_text(value, name, maximum=160):
    require(isinstance(value, str) and 0 < len(value.strip()) <= maximum, f"{name}: expected nonempty text up to {maximum} characters")
    require(not any(ord(char) < 32 for char in value), f"{name}: control characters are not allowed")
    return value.strip()


def public_url(value):
    require(isinstance(value, str), "Source URL must be text")
    parsed = urlsplit(value)
    require(parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username and not parsed.password, "Source URL must be a public HTTP(S) link without credentials")
    host = parsed.hostname.lower()
    require("." in host and not host.endswith((".local", ".internal", ".localhost")), "Source URLs must use public hosts")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    require(address is None or address.is_global, "Source URLs must not point to private or loopback IP addresses")
    require(not re.search(r"(?:api.?key|token|secret|signature|authorization)=", parsed.query, re.I), "Source URL must not contain credentials")
    return value


def cell_value(value):
    if value is None or value == MISSING:
        return MISSING
    require(number(value) or value == NONMEANINGFUL, "Cell values must be finite numbers, null, n.a., or n.m.; booleans and numeric strings are not accepted")
    return value


def period_year(period):
    value = period.get("year")
    require(isinstance(value, int) and not isinstance(value, bool) and 1900 <= value <= 2200, f"Period {period['key']}: actual and estimate periods require an integer year")
    return value


def calculate(formula, inputs, output_unit):
    """An allowlist of arithmetic operations; never evaluates code or expressions."""
    require(isinstance(formula, dict), "Calculated cell needs a formula object")
    op = formula.get("op")
    values = [item["value"] for item in inputs]
    units = [item["unit"] for item in inputs]
    require(all(number(value) for value in values), "Formula inputs must be numeric observations")
    if op == "sum":
        require(len(values) >= 2 and all(unit == output_unit for unit in units), "sum needs at least two inputs with the output unit")
        result = sum(values)
    elif op == "subtract":
        require(len(values) == 2 and units == [output_unit, output_unit], "subtract needs two inputs with the output unit")
        result = values[0] - values[1]
    elif op == "absolute":
        require(len(values) == 1 and units == [output_unit], "absolute needs one input with the output unit")
        result = abs(values[0])
    elif op in {"divide", "positive_ratio", "growth"}:
        require(len(values) == 2 and units[0] == units[1] and output_unit in {"%", "x"}, f"{op} needs two same-unit inputs and a % or x output")
        if op == "growth":
            require(output_unit == "%", "growth output must be a fractional percentage")
        bad_denominator = values[1] == 0 or (op in {"positive_ratio", "growth"} and values[1] < 0)
        result = NONMEANINGFUL if bad_denominator else values[0] / values[1] - (1 if op == "growth" else 0)
    elif op == "multiply":
        require(len(values) == 2 and ((units[0] == output_unit and units[1] in {"%", "x"}) or (units[1] == output_unit and units[0] in {"%", "x"})), "multiply needs one output-unit input and one dimensionless % or x input")
        result = values[0] * values[1]
    else:
        raise ValueError(f"Unsupported formula operation: {op!r}")
    require(result == NONMEANINGFUL or number(result), "Formula result is not finite")
    return result


def prepare(document):
    """Validate provenance and arithmetic, then select supported report rows/periods."""
    require(isinstance(document, dict), "Input must be a JSON object")
    require(document.get("currency") == "USD" and document.get("money_unit") == "USDm", "currency must be USD and money_unit must be USDm; convert and document inputs before rendering")
    title = clean_text(document.get("title"), "title", 120)
    subtitle = clean_text(document["subtitle"], "subtitle", 200) if document.get("subtitle") else ""
    notes = document.get("notes", [])
    require(isinstance(notes, list) and len(notes) <= 8, "notes must be a list of up to eight short notes")
    notes = [clean_text(note, "note", 350) for note in notes]

    source_catalog = {}
    require(isinstance(document.get("sources"), list), "sources must be a list")
    for source in document["sources"]:
        require(isinstance(source, dict), "Each source must be an object")
        key = clean_text(source.get("id"), "source id", 120)
        require(key not in source_catalog, f"Duplicate source id: {key}")
        label = clean_text(source.get("label"), "source label", 240)
        if source.get("kind") == "attachment":
            require("url" not in source, "Use a public source entry for URLs")
            source_catalog[key] = {"id": key, "label": label, "kind": "attachment"}
        else:
            source_catalog[key] = {"id": key, "label": label, "url": public_url(source.get("url"))}

    periods = document.get("periods")
    require(isinstance(periods, list) and 0 < len(periods) <= 30, "periods must contain 1–30 objects")
    period_keys, yearly_keys = set(), set()
    for period in periods:
        require(isinstance(period, dict), "Each period must be an object")
        key = clean_text(period.get("key"), "period key", 80)
        require(key not in period_keys, f"Duplicate period key: {key}")
        period_keys.add(key)
        clean_text(period.get("label"), "period label", 40)
        kind = period.get("kind")
        require(kind in {"actual", "ttm", "estimate"}, f"Period {key}: unknown kind")
        if kind != "ttm":
            year = period_year(period)
            require((kind, year) not in yearly_keys, "Use one actual/estimate period per year; calendarize consistently before rendering")
            yearly_keys.add((kind, year))
        if kind == "ttm" or "period_end" in period:
            try:
                date.fromisoformat(period["period_end"])
            except (KeyError, TypeError, ValueError):
                raise ValueError(f"Period {key}: period_end must be an ISO date (YYYY-MM-DD)") from None

    rows = document.get("rows")
    require(isinstance(rows, list) and 0 < len(rows) <= len(METRICS), f"rows must contain 1–{len(METRICS)} supported metrics")
    by_metric, observations, cell_ids = {}, {}, {}

    def register(identifier, value, unit, provenance, metric="", period=""):
        identifier = clean_text(identifier, "observation id", 160)
        require(identifier not in observations, f"Duplicate observation id: {identifier}")
        observations[identifier] = {"id": identifier, "value": value, "unit": unit, "provenance": provenance, "metric": metric, "period": period}
        return identifier

    extra = document.get("observations", [])
    require(isinstance(extra, list) and len(extra) <= 500, "observations must be a list of up to 500 supporting inputs")
    for observation in extra:
        require(isinstance(observation, dict) and number(observation.get("value")), "Supporting observations require finite numeric values")
        unit = observation.get("unit")
        require(unit in {"USDm", "USD", "%", "x"}, "Unknown supporting observation unit")
        provenance = {field: observation[field] for field in ("source_id", "formula") if field in observation}
        provenance["kind"] = "calculated" if "formula" in provenance else "sourced"
        register(observation.get("id"), observation["value"], unit, provenance,
                 observation.get("metric", ""), observation.get("period", ""))

    for row in rows:
        require(isinstance(row, dict), "Each row must be an object")
        metric = row.get("metric")
        require(metric in UNITS and metric not in by_metric, f"Unknown or duplicate metric: {metric!r}")
        require(row.get("unit") == UNITS[metric], f"{metric}: unit must be {UNITS[metric]}")
        label = clean_text(row.get("label", metric), f"{metric} label", 100)
        values, provenance = row.get("values"), row.get("provenance", {})
        require(isinstance(values, dict) and isinstance(provenance, dict), f"{metric}: values and provenance must be objects")
        require(set(values) <= period_keys and set(provenance) <= period_keys, f"{metric}: unknown period key")
        normalized = {}
        for key, raw in values.items():
            value = cell_value(raw)
            normalized[key] = value
            if value == MISSING:
                continue
            if metric == "Capex":
                require(number(value) and value >= 0, f"Capex/{key}: cash expenditure must be a nonnegative amount")
            prov = provenance.get(key)
            require(isinstance(prov, dict), f"{metric}/{key}: a supported cell requires provenance")
            identifier = register(prov.get("id"), value, row["unit"], prov, metric, key)
            cell_ids[(metric, key)] = identifier
        by_metric[metric] = {"metric": metric, "label": label, "unit": row["unit"], "values": normalized, "provenance": provenance}

    states = {}

    def verify(identifier):
        require(identifier in observations, f"Unknown formula input: {identifier}")
        require(states.get(identifier) != "visiting", f"Cyclic formula reference: {identifier}")
        if states.get(identifier) == "verified":
            return observations[identifier]
        states[identifier] = "visiting"
        item = observations[identifier]
        prov = item["provenance"]
        kind = prov.get("kind")
        if kind == "sourced":
            source_id = prov.get("source_id")
            require(source_id in source_catalog, f"{identifier}: source_id must reference sources")
            require("formula" not in prov, f"{identifier}: sourced cells must not also claim a formula")
            if item["value"] == NONMEANINGFUL:
                clean_text(prov.get("reason"), f"{identifier} n.m. reason", 240)
        elif kind == "calculated":
            require("source_id" not in prov, f"{identifier}: calculated cells must reference their source inputs through a formula")
            formula = prov.get("formula")
            require(isinstance(formula, dict), f"{identifier}: missing formula")
            references = formula.get("inputs")
            require(isinstance(references, list) and 0 < len(references) <= 40 and all(isinstance(ref, str) for ref in references), f"{identifier}: formula inputs must be observation IDs")
            inputs = [verify(ref) for ref in references]
            expected = calculate(formula, inputs, item["unit"])
            matches = item["value"] == expected if isinstance(expected, str) else number(item["value"]) and math.isclose(item["value"], expected, rel_tol=1e-9, abs_tol=1e-9)
            require(matches, f"{identifier}: supplied value does not match formula; supply full precision, rounding is only for display")
        else:
            raise ValueError(f"{identifier}: provenance kind must be sourced or calculated")
        states[identifier] = "verified"
        return item

    for identifier in observations:
        verify(identifier)

    fcf = by_metric.get("Free cash flow", {})
    for key, value in fcf.get("values", {}).items():
        if value == MISSING:
            continue
        provenance = fcf["provenance"][key]
        formula = provenance.get("formula", {})
        require(provenance["kind"] == "calculated" and formula.get("op") == "subtract",
                f"Free cash flow/{key}: calculate FCF as CFO minus Capex")
        cfo_id, capex_id = formula["inputs"]
        cfo = observations[cfo_id]
        require(str(cfo["metric"]).strip().casefold() in {"cfo", "operating cash flow", "cash flow from operations"}
                and cfo["period"] == key, f"Free cash flow/{key}: first input must be same-period CFO")
        require(capex_id == cell_ids.get(("Capex", key)),
                f"Free cash flow/{key}: subtract the Capex cell displayed for the same period")

    conversion = by_metric.get("FCF / EBITDA", {})
    for key, value in conversion.get("values", {}).items():
        if value == MISSING:
            continue
        formula = conversion["provenance"][key].get("formula", {})
        required_inputs = [cell_ids.get(("Free cash flow", key)), cell_ids.get(("EBITDA", key))]
        require(formula.get("op") in {"divide", "positive_ratio"} and formula.get("inputs") == required_inputs,
                f"FCF / EBITDA/{key}: divide the displayed same-period FCF by EBITDA")

    for metric, denominator in (("Net debt / EBITDA", "EBITDA"), ("FCF / EBITDA", "EBITDA"),
                                ("EV / EBITDA", "EBITDA"), ("EV / revenue", "Revenue"),
                                ("P/E", "Net income")):
        if metric not in by_metric or denominator not in by_metric:
            continue
        for key, value in by_metric[metric]["values"].items():
            bottom = by_metric[denominator]["values"].get(key, MISSING)
            require(not (number(value) and number(bottom) and bottom <= 0),
                    f"{metric}/{key}: a known nonpositive denominator requires n.m. or n.a.")

    # "Calculated EBITDA" is a specific EBIT + D&A claim, not a cosmetic label.
    ebitda = by_metric.get("EBITDA")
    if ebitda and "calculated" in ebitda["label"].casefold():
        for key, value in ebitda["values"].items():
            if value == MISSING:
                continue
            prov = ebitda["provenance"][key]
            formula = prov.get("formula", {})
            inputs = [observations[ref] for ref in formula.get("inputs", [])]
            roles = {str(item["metric"]).casefold() for item in inputs}
            require(prov.get("kind") == "calculated" and formula.get("op") == "sum" and len(inputs) == 2 and roles >= {"ebit", "d&a"} and all(item["period"] == key for item in inputs), "Calculated EBITDA needs a same-period EBIT + D&A sum bridge")

    # Select among supported periods so an empty recent year cannot displace
    # an earlier supported year. Valuation-only columns do not prove coverage.
    fundamental_metrics = set(UNITS) - {"Market capitalization", "Enterprise value", "EV / revenue", "EV / EBITDA", "P/E"}
    supported = [p for p in periods if any(row["values"].get(p["key"], MISSING) != MISSING for metric, row in by_metric.items() if metric in fundamental_metrics)]
    actuals = sorted((p for p in supported if p["kind"] == "actual"), key=period_year)[-3:]
    latest_actual = max((period_year(p) for p in actuals), default=0)
    estimates = sorted((p for p in supported if p["kind"] == "estimate" and period_year(p) > latest_actual), key=period_year)[:2]
    ttms = sorted((p for p in supported if p["kind"] == "ttm"), key=lambda p: p["period_end"])[-1:]
    selected = actuals + ttms + estimates
    require(selected, "No supported financial periods remain")
    selected_rows = [by_metric[metric] for metric, _ in METRICS if metric in by_metric and any(by_metric[metric]["values"].get(p["key"], MISSING) != MISSING for p in selected)]
    selected_keys = {p["key"] for p in selected}
    displayed_ids = [cell_ids[(row["metric"], p["key"])] for row in selected_rows for p in selected if (row["metric"], p["key"]) in cell_ids]
    linked_sources = set()

    def linked(identifier):
        prov = observations[identifier]["provenance"]
        if prov["kind"] == "sourced":
            linked_sources.add(prov["source_id"])
        else:
            for ref in prov["formula"]["inputs"]:
                linked(ref)

    for identifier in displayed_ids:
        linked(identifier)

    revenue_growth = by_metric.get("Revenue YoY", {}).get("values", {})
    review_periods = []
    for period in actuals + ttms:
        rate = revenue_growth.get(period["key"])
        # 140 / 100 - 1 falls just below 0.40 in floating-point arithmetic.
        if number(rate) and (rate >= 0.40 or math.isclose(rate, 0.40, rel_tol=1e-15)):
            review_periods.append(period["key"])

    return {
        "title": title, "subtitle": subtitle, "currency": "USD", "money_unit": "USDm",
        "periods": selected, "rows": selected_rows, "notes": notes,
        "revenue_growth_review_periods": review_periods,
        "sources": list(source_catalog.values()),
        "displayed_source_ids": [key for key in source_catalog if key in linked_sources],
        "observations": observations,
        "omitted_periods": [p["key"] for p in periods if p["key"] not in selected_keys],
        "omitted_metrics": [metric for metric, _ in METRICS if not any(row["metric"] == metric for row in selected_rows)],
        "validation": "Provenance references, units, and supplied arithmetic checked; source document accuracy was not independently verified.",
    }


def format_value(value, unit):
    if not number(value):
        return value
    scaled = value * 100 if unit == "%" else value
    decimals = 0 if unit == "USDm" else 2 if unit == "USD" else 1
    # Rounding to zero is displayed without a misleading negative sign.
    rendered = f"{abs(scaled):,.{decimals}f}"
    suffix = "%" if unit == "%" else "x" if unit == "x" else ""
    return f"({rendered}{suffix})" if scaled < 0 and round(abs(scaled), decimals) != 0 else rendered + suffix


def period_headers(periods):
    """Use fiscal-year offsets and show the verified closing month when available."""
    latest_actual = max((p["year"] for p in periods if p["kind"] == "actual"), default=None)
    if latest_actual is None:
        first_estimate = min((p["year"] for p in periods if p["kind"] == "estimate"), default=1)
        latest_actual = first_estimate - 1
    headers = []
    for period in periods:
        kind = period["kind"]
        if kind == "actual":
            role = f"FY-{latest_actual - period['year'] + 1}A"
        elif kind == "estimate":
            role = f"FY+{period['year'] - latest_actual}E"
        else:
            role = "TTM"
        if "period_end" in period:
            end = date.fromisoformat(period["period_end"])
            closing = f"{MONTHS[end.month - 1]} {end.year}"
        else:
            closing = str(period["year"])
        headers.append(f"{role}\n{closing}")
    return headers


def render(record, output_path, width=2800):
    """Draw the financial table. Report captions and source notes accompany the PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    require(isinstance(width, int) and 1200 <= width <= 6000, "width must be between 1200 and 6000 pixels")
    output_path = Path(output_path)
    require(output_path.suffix.lower() == ".png", "Output must use the .png extension")
    rows, periods = record["rows"], record["periods"]
    display_metrics = [
        DISPLAY_LABELS.get(row["metric"], row["metric"]) if row["label"] == row["metric"] else row["label"]
        for row in rows
    ]
    display_periods = period_headers(periods)
    wrapped = [textwrap.wrap(name, 30) for name in display_metrics]
    row_heights = [27.4 + (len(lines) - 1) * 17 for lines in wrapped]
    base_width, margin, header_height = 1100, 5, 50
    base_height = 2 * margin + header_height + sum(row_heights)
    metric_width, unit_width = 245, 85
    data_left = margin + metric_width + unit_width
    data_width = (base_width - margin - data_left) / len(periods)
    centers = [data_left + data_width * (index + 0.5) for index in range(len(periods))]

    dpi = 160
    height = round(width * base_height / base_width)
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, base_width)
    ax.set_ylim(base_height, 0)
    ax.set_axis_off()
    font_size = 13.2 * width / base_width * 72 / dpi

    def label(x, y, value, *, weight="normal", style="normal", align="center", color=NAVY):
        ax.text(x, y, value, fontsize=font_size, family="DejaVu Sans", color=color,
                weight=weight, style=style, ha=align, va="center", parse_math=False, linespacing=1.14)

    content_width = base_width - 2 * margin
    header_y = margin + header_height / 2
    ax.add_patch(Rectangle((margin, margin), content_width, header_height, facecolor=NAVY, linewidth=0))
    unit_center = margin + metric_width + unit_width / 2
    label(margin + metric_width / 2, header_y, "Metric", weight="bold", color="white")
    label(unit_center, header_y, "Unit", weight="bold", color="white")
    for center, period, header in zip(centers, periods, display_periods):
        if period["kind"] == "estimate":
            ax.add_patch(Rectangle((center - data_width / 2, margin), data_width, header_height,
                                   facecolor=ESTIMATE_BLUE, linewidth=0))
        label(center, header_y, header, weight="bold", color="white")

    y = margin + header_height
    for row, lines, row_height in zip(rows, wrapped, row_heights):
        principal = row["unit"] == "USDm"
        if principal:
            ax.add_patch(Rectangle((margin, y), content_width, row_height, facecolor=BAND, linewidth=0))
        weight = "bold" if principal else "normal"
        style = "italic" if row["unit"] in {"%", "x"} else "normal"
        center_y = y + row_height / 2
        label(margin + 3, center_y, "\n".join(lines), weight=weight, style=style, align="left")
        label(unit_center, center_y, DISPLAY_UNITS[row["unit"]], weight=weight, style=style)
        for center, period in zip(centers, periods):
            value = row["values"].get(period["key"], MISSING)
            label(center, center_y, format_value(value, row["unit"]), weight=weight, style=style)
        y += row_height

    details = {
        "metrics": [row["label"] for row in rows], "periods": [period["label"] for period in periods],
        "display_metrics": display_metrics, "display_periods": display_periods,
        "subtitle": record["subtitle"],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=dpi, facecolor="white",
                metadata={"Title": record["title"], "Description": json.dumps(details, ensure_ascii=False)})
    plt.close(fig)
    return {"output": str(output_path.resolve()), "width": width, "height": height, **details}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("input", type=Path, help="UTF-8 financial JSON; no network or provider access")
    parser.add_argument("output", type=Path, help="PNG image path")
    parser.add_argument("--record", type=Path, help="Optional normalized audit JSON with clickable source URLs, provenance, formulas, and omissions")
    parser.add_argument("--width", type=int, default=2800, help="PNG width in pixels (1200–6000; default 2800)")
    args = parser.parse_args(argv)
    try:
        require(args.input.resolve() != args.output.resolve(), "Input and output paths must differ")
        if args.record:
            require(args.record.resolve() not in {args.input.resolve(), args.output.resolve()}, "Audit record, input, and image paths must differ")
        require(args.input.stat().st_size <= 2_000_000, "Input JSON exceeds 2 MB")
        document = json.loads(args.input.read_text(encoding="utf-8-sig"), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(f"Invalid numeric constant: {value}")))
        record = prepare(document)
        result = render(record, args.output, args.width)
        if args.record:
            args.record.parent.mkdir(parents=True, exist_ok=True)
            args.record.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
            result["record"] = str(args.record.resolve())
        result["sources"] = [source for source in record["sources"] if source["id"] in record["displayed_source_ids"]]
        result["validation"] = record["validation"]
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except (ValueError, OSError, json.JSONDecodeError, ImportError, TypeError, KeyError, RecursionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
