"""
Tooling to convert a model into Graphviz, Mermaid or Bokeh diagrams.
"""

import json
import sys
from textwrap import wrap

from graphviz import Digraph
from graphviz import escape as dot_escape

from . import lexer, parse
from .errors import ParseException


def _stock_label(stock):
    return (
        f"{stock.name}\nstart: {lexer.readable(stock.initial.lexed)}"
        f"\nmax: {lexer.readable(stock.maximum.lexed)}"
    )


def _flow_label(flow):
    rate = f"{type(flow.rate).__name__}({lexer.readable(flow.rate.formula.lexed)})"
    return f"{flow.label}\n{rate}" if flow.label is not None else rate


def _mermaid_label(text):
    return text.translate(
        str.maketrans({c: f"#{ord(c)};" for c in '&"<>|#\\`\r'})
    ).replace("\n", "<br/>")


def as_mermaid(model):
    """Return a left-to-right Mermaid flowchart with the model's stocks and flows."""
    stocks = {stock.name: stock for stock in model.stocks}
    mapping = {name: f"s{i}" for i, name in enumerate(stocks)}
    lines = ["flowchart LR"]
    for stock in stocks.values():
        label = _mermaid_label(_stock_label(stock))
        lines.append(f'    {mapping[stock.name]}["{label}"]')
    for i, flow in enumerate(model.flows):
        label = _mermaid_label(_flow_label(flow))
        source = mapping[flow.source.name]
        destination = mapping[flow.destination.name]
        references = list(dict.fromkeys(flow.rate.formula.references()))
        if references:
            lines.append(f'    f{i}((" "))')
            lines.append(f"    {source} --> f{i}")
            lines.append(f'    f{i} -->|"{label}"| {destination}')
            for name in references:
                lines.append(f"    {mapping[name]} -.-> f{i}")
            continue
        lines.append(f'    {source} -->|"{label}"| {destination}')
    return "\n".join(lines)


def _diagram_flow_label(label):
    return "\n".join(
        part
        for line in label.split("\n")
        for part in (
            wrap(line, width=30, break_long_words=False, break_on_hyphens=False) or [""]
        )
    )


def _bokeh_layout(model):
    stocks = {stock.name: stock for stock in model.stocks}
    ids = {name: f"s{i}" for i, name in enumerate(stocks)}
    graph = Digraph(engine="dot")
    graph.attr(rankdir="LR", nodesep="0.5", ranksep="0.55", splines="spline")
    graph.attr(
        "node",
        shape="box",
        fontsize="14",
        fontname="Arial",
        margin="0.2,0.12",
        width="1.25",
    )
    graph.attr("edge", fontsize="12", fontname="Arial")
    for name, stock in stocks.items():
        graph.node(ids[name], label=dot_escape(_stock_label(stock)), stock=name)
    for i, flow in enumerate(model.flows):
        label = _flow_label(flow)
        references = list(dict.fromkeys(flow.rate.formula.references()))
        source, destination = ids[flow.source.name], ids[flow.destination.name]
        attrs = dict(kind="transfer", flow_label=label, weight="3")
        if references:
            junction = f"flow:{i}"
            junction_id = f"f{i}"
            graph.node(
                junction_id,
                label="",
                shape="diamond",
                width="0.12",
                height="0.12",
                fixedsize="true",
                flow_label=label,
            )
            graph.edge(
                source, junction_id, start=flow.source.name, end=junction, **attrs
            )
            graph.edge(
                junction_id,
                destination,
                label=dot_escape(_diagram_flow_label(label)),
                start=junction,
                end=flow.destination.name,
                **attrs,
            )
            for name in references:
                graph.edge(
                    ids[name],
                    junction_id,
                    constraint="false",
                    weight="0",
                    kind="influence",
                    start=name,
                    end=junction,
                    flow_label=label,
                )
        else:
            graph.edge(
                source,
                destination,
                label=dot_escape(_diagram_flow_label(label)),
                start=flow.source.name,
                end=flow.destination.name,
                **attrs,
            )
    return json.loads(graph.pipe(format="json"))


def _point(position):
    return tuple(float(value) / 72 for value in position.split(","))


def _spline_points(edge):
    points = []
    for drawing in edge["_draw_"]:
        if drawing["op"] != "b":
            continue
        controls = drawing["points"]
        for i in range(0, len(controls) - 1, 3):
            curve = controls[i : i + 4]
            for step in range(21):
                t = step / 20
                weights = ((1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3)
                points.append(
                    tuple(
                        sum(
                            weight * point[axis]
                            for weight, point in zip(weights, curve)
                        )
                        / 72
                        for axis in (0, 1)
                    )
                )
    # Graphviz splines stop before the arrowhead; Bokeh needs its tip as the endpoint.
    tip = edge["pos"].split()[0]
    if tip.startswith("e,"):
        points.append(_point(tip[2:]))
    return [point[0] for point in points], [point[1] for point in points]


def as_bokeh(model):
    """Return an interactive Bokeh figure; requires notebook dependencies and dot."""
    from bokeh.models import Arrow, ColumnDataSource, HoverTool, LabelSet, VeeHead
    from bokeh.plotting import figure

    layout = _bokeh_layout(model)
    stocks = [node for node in layout.get("objects", []) if "stock" in node]
    stock_labels = {stock.name: _stock_label(stock) for stock in model.stocks}
    left, bottom, right, top = (float(value) / 72 for value in layout["bb"].split(","))
    frame_width, frame_height = 1060, 490
    pixels_per_inch = min(
        frame_width / (right - left + 0.6), frame_height / (top - bottom + 0.6)
    )
    center_x, center_y = (left + right) / 2, (bottom + top) / 2
    half_width, half_height = (
        frame_width / pixels_per_inch / 2,
        frame_height / pixels_per_inch / 2,
    )
    font_scale = pixels_per_inch / 72
    plot = figure(
        title="Stock transfers (blue) and flow influences (dashed amber)",
        frame_width=frame_width,
        frame_height=frame_height,
        x_range=(center_x - half_width, center_x + half_width),
        y_range=(center_y - half_height, center_y + half_height),
        tools="pan,wheel_zoom,box_zoom,reset,save",
        active_scroll="wheel_zoom",
        background_fill_color="#f8fafc",
        match_aspect=True,
    )
    plot.axis.visible = False
    plot.grid.visible = False
    plot.outline_line_color = None
    stock_data = ColumnDataSource(
        dict(
            x=[_point(stock["pos"])[0] for stock in stocks],
            y=[_point(stock["pos"])[1] for stock in stocks],
            width=[float(stock["width"]) for stock in stocks],
            height=[float(stock["height"]) for stock in stocks],
            text=[stock_labels[stock["stock"]] for stock in stocks],
        )
    )
    cards = plot.rect(
        x="x",
        y="y",
        width="width",
        height="height",
        source=stock_data,
        fill_color="#dbeafe",
        line_color="#2563eb",
        name="stocks",
    )
    plot.add_layout(
        LabelSet(
            x="x",
            y="y",
            text="text",
            source=stock_data,
            text_align="center",
            text_baseline="middle",
            text_font="Arial",
            text_font_size=f"{14 * font_scale}px",
        )
    )
    plot.add_tools(HoverTool(renderers=[cards], tooltips=[("Stock", "@text")]))
    paths = {
        kind: dict(xs=[], ys=[], start=[], end=[], label=[])
        for kind in ("transfer", "influence")
    }
    junctions = dict(x=[], y=[], text=[])
    labels = dict(x=[], y=[], text=[])

    def add_path(kind, start, end, xs, ys, label):
        for key, value in dict(xs=xs, ys=ys, start=start, end=end, label=label).items():
            paths[kind][key].append(value)
        color = "#2563eb" if kind == "transfer" else "#d97706"
        plot.add_layout(
            Arrow(
                x_start=xs[-2],
                y_start=ys[-2],
                x_end=xs[-1],
                y_end=ys[-1],
                end=VeeHead(size=9, fill_color=color, line_color=color),
                line_alpha=0,
            )
        )

    for node in layout.get("objects", []):
        if "flow_label" in node:
            x, y = _point(node["pos"])
            junctions["x"].append(x)
            junctions["y"].append(y)
            junctions["text"].append(node["flow_label"])
    for edge in layout.get("edges", []):
        xs, ys = _spline_points(edge)
        add_path(edge["kind"], edge["start"], edge["end"], xs, ys, edge["flow_label"])
        if "lp" in edge:
            x, y = _point(edge["lp"])
            labels["x"].append(x)
            labels["y"].append(y)
            labels["text"].append(_diagram_flow_label(edge["flow_label"]))

    for kind, color, dash in (
        ("transfer", "#2563eb", "solid"),
        ("influence", "#d97706", "dashed"),
    ):
        lines = plot.multi_line(
            xs="xs",
            ys="ys",
            source=ColumnDataSource(paths[kind]),
            line_color=color,
            line_dash=dash,
            line_width=2 if kind == "transfer" else 1.5,
            line_alpha=1 if kind == "transfer" else 0.65,
            name=kind,
        )
        plot.add_tools(
            HoverTool(
                renderers=[lines],
                tooltips=[("From", "@start"), ("To", "@end"), ("Flow", "@label")],
            )
        )
    dots = plot.scatter(
        x="x",
        y="y",
        source=ColumnDataSource(junctions),
        size=12,
        marker="diamond",
        fill_color="#2563eb",
        line_color="white",
        name="junctions",
    )
    plot.add_tools(HoverTool(renderers=[dots], tooltips=[("Flow", "@text")]))
    plot.add_layout(
        LabelSet(
            x="x",
            y="y",
            text="text",
            source=ColumnDataSource(labels),
            text_align="center",
            text_baseline="middle",
            text_font="Arial",
            text_font_size=f"{12 * font_scale}px",
        )
    )
    return plot


def as_dot(model, rankdir="LR"):
    mapping = {s.name: str(i) for i, s in enumerate(model.stocks)}
    dot = Digraph(comment=model.name)
    dot.attr(rankdir=rankdir)

    for stock in model.stocks:
        dot.node(mapping[stock.name], dot_escape(_stock_label(stock)))

    for flow in model.flows:
        source_id = mapping[flow.source.name]
        destination_id = mapping[flow.destination.name]

        dot.edge(source_id, destination_id, label=dot_escape(_flow_label(flow)))

    return dot


def main():
    txt = sys.stdin.read()

    try:
        model = parse.parse(txt)
    except ParseException as pe:
        print(pe)
        return

    dot = as_dot(model)
    print(dot.source)


if __name__ == "__main__":
    main()
