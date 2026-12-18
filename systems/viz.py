"""
Tooling to convert a model into Graphviz or Mermaid diagrams.
"""

import sys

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
