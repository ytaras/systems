
# Systems

`systems` is a set of tools for describing, running and visualizing
[systems diagrams](https://lethain.com/systems-thinking/).


Installation directions are below, and then get started by [working through the tutorial](./docs/tutorial.md)
or reading through the [Jupyter notebook example](./notebooks/hiring.ipynb) example.

For a more in-depth look at the system syntax, please read [the syntax specification](./docs/spec.md).

## Quickest start

Follow the installation instructions below, then write a system definition
such as:

    Start(10)
    Start  > Middle @ Rate(2)
    Middle > End

You can then evaluate your system (use `--csv` for an importable format):

    uv run systems-run -r 3 < tmp.txt

            Start   Middle  End
    0       10      0       0
    1       8       2       0
    2       6       3       1
    3       4       4       2

See [the tutorial](./docs/tutorial.md) for more detailed starting information.

## Running in code

It's also possible to write code to run your model, rather than rely on the command line tool.
For example:

    from systems.parse import parse

    def results_for_spec(spec, rounds):
        model = parse(spec)
        results = model.run(rounds=rounds)
        return model, results

    spec = """Start(10)
    Start  > Middle @ Rate(2)
    Middle > End"""
    
    model, results = results_for_spec(spec, 10)
    print(results)
    # outputs: [{'Start': 10, 'Middle': 0, 'End': 0}, {'Start': 8, 'Middle': 2, 'End': 0}, ...]

This pattern is particularly useful when running from inside of a Jupyter Notebook,
such as the examples in [`lethain/eng-strategy-models`](https://github.com/lethain/eng-strategy-models).


## Installation

Requires Python 3.15 or newer. Local development uses Python 3.15.2,
the newest stable version currently available through Devbox's uv.

For a complete local environment, install
[Devbox](https://www.jetify.com/docs/devbox/installing_devbox/) and run:

    devbox shell
    uv sync --locked

Devbox provides `uv` and Graphviz (`dot`), with package versions locked in
`devbox.lock`. Alternatively, install
[uv](https://docs.astral.sh/uv/getting-started/installation/) directly; generating
DOT text does not require the system Graphviz executable.

To install the command-line tools from this fork:

    uv tool install git+https://github.com/ytaras/systems.git

To install for local development:

    gh repo clone ytaras/systems
    cd systems
    uv sync --locked

`uv sync` installs the project in editable mode into `.venv` and uses `uv.lock`
for reproducible dependencies. No environment activation is needed; prefix
commands with `uv run` (for example, `uv run systems-run -r 3 < examples/hiring.txt`).

Run tests via:

    devbox run test

This runs unit tests, all five valid example models (simulation, HTML and
Graphviz SVG rendering), and every notebook cell in fresh Python kernels.
Notebook execution and Mermaid/Bokeh diagram outputs are verified in memory without
rewriting the saved notebooks.
The notebook dependency group is installed automatically; Devbox provides `dot`.
Intentionally invalid example fixtures are not part of the valid-model smoke tests.
Inside a Devbox shell, run `make test` or:

    uv run --locked --group notebooks python -m unittest discover -s tests -v

Ruff handles linting, import sorting and formatting, including the notebooks:

    devbox run lint
    devbox run format
    devbox run check

`check` runs lint, checks formatting without modifying files, and runs the full
test suite, including examples and notebooks.
Inside a Devbox shell, the equivalent Make targets are `make lint`,
`make format` and `make check`.

Enable the repository's Ruff pre-commit hook once per clone:

    git config --local core.hooksPath .githooks

The hook runs lint and formatting checks against the working tree, including
notebooks, without modifying files. Devbox must be available on your `PATH`.
Run it manually with `devbox run pre-commit`; run `devbox run format` to fix
formatting before committing.

Or run a single test via:

    uv run --locked --group notebooks python -m unittest discover -s tests -k test_parse_complex_formula -v

Please open an Github issue if you run into any problems!

## Jupyter notebooks

Likely the easiest way to iterate on a model is within a Jupyter notebook.
See an [example notebook here](./notebooks/hiring.ipynb).
Follow the local development steps above, then run:

    # enter the environment with uv and Graphviz
    devbox shell

    # install the optional notebook environment
    uv sync --locked --group notebooks
    uv run --locked --group notebooks jupyter lab

Or run `devbox run notebooks` without entering a shell.

The notebook group includes JupyterLab, pandas, matplotlib, Bokeh and its
JupyterLab extension. Notebooks display flow diagrams with JupyterLab's built-in
Mermaid renderer, without requiring `dot`:

```python
from IPython.display import display
from systems.viz import as_mermaid

display({"text/vnd.mermaid": as_mermaid(model)}, raw=True)
```

`as_mermaid(model)` returns a left-to-right flowchart with stock names, start/max
formulas and directed flows labeled with their kind and rate formula. Add an
optional display-only flow label in the DSL:

    Prospect > Screen @ Conversion(0.5) : "Screening"

When a flow formula references stocks, Mermaid adds a small junction on its
transfer path. Dashed arrows from the referenced stocks point to that junction,
showing influence without implying stock transfer. Nested references are included;
constant flows remain direct arrows.

Both Mermaid and `as_dot(model)` show these labels alongside the rate definition,
without evaluating formulas or changing simulation behavior. Labels are non-empty,
double-quoted JSON strings; existing unlabeled flows work unchanged.
Graphviz remains available
for `systems-viz` and SVG rendering in the example tests.

For an interactive version with the same labels, values and influence junctions:

```python
from bokeh.plotting import output_notebook, show
from systems.viz import as_bokeh

output_notebook()
show(as_bokeh(model))
```

`as_bokeh(model)` returns a Bokeh figure with stock cards, curved blue transfers,
dashed amber influences, hover details, zoom and pan. It uses the existing notebook
dependency group and Graphviz's `dot` executable (provided by Devbox) to calculate
stock and junction positions, label spacing and curved edge routes. Its
left-to-right layout follows transfers; influence arrows do not constrain ranks.
Loops and parallel flows are routed by Graphviz. Dense graphs may still have crossings.
Stock cards have padded labels; long flow definitions wrap without changing their
hover text. The initial view preserves Graphviz's proportions and scales label
fonts to fit the diagram, rather than stretching cards to fill the canvas.
It can also be saved as standalone HTML with Bokeh's `file_html` or `save`
functions; viewing that HTML does not require Graphviz.



## Using the command line tools

There are four command line tools that you'll use when creating and debugging
systems/

`systems-run` is used to run models:

    $ uv run systems-run -r 3 < examples/hiring.txt
    PhoneScreens    Onsites Offers  Hires   Employees       Departures
    0       0               0       0       0       5               0
    1       25              0       0       0       5               0
    2       25              12      0       0       5               0
    3       25              12      6       0       5               0

`systems-viz` is used to visualize models into [Graphviz](https://www.graphviz.org/):

    $ uv run systems-viz < examples/hiring.txt
    // Parsed
    digraph {
      rankdir=LR
      0 [label=Candidates]
      1 [label=PhoneScreens]
      // etc, etc, some other stuff
    }

Typically you'll pipe the output of `systems-viz` into `dot`, for example

    $ uv run systems-viz < examples/hiring.txt | dot -Tpng -o tmp.png

`systems-fmt` reads in a model, tokenizes it and formats the tokens
into properly formatted results. This is similar to `gofmt`, and could
be used for ensuring a consistent house formatting style for your diagrams.
(It was primarily implemented to support generating human readable error
messages instead of surfacing the tokens to humans when errors arise.)

    $ uv run systems-fmt < examples/hiring.txt
    [Candidates] > PhoneScreens @ Rate(25)
    PhoneScreens > Onsites @ Conversion(0.5)
    # etc etc

`systems-lex` generates the tokens for a given system file.
This is typically most useful when you're extending the lexer
to support new types of functionality, but can also be useful
for other kinds of debugging:

    $ uv run systems-lex < examples/hiring.txt
    ('lines',
       [('line',
         1,
         [('comment', '# wrap with [] to indicate an infinite stock that')]),
        ('line', 2, [('comment', "# isn't included in each table")]),
	('line', 3, [('comment', '# Rate transfers a fixed quantity per round')]),
	('line',
	 4,
         [('infinite_stock', 'Candidates', ('params', [])),
	  ('flow_direction', '>'),
          ('stock', 'PhoneScreens', ('params', ())),
          ('flow_delimiter', '@'),
          ('flow', 'Rate', ('params', (('formula', [('whole', '25')]),)))]),
	...
      ]
    )


## Error messages

The parser will do its best to give you a useful error message.
For example, if you're missing delimiters:

    uv run systems-run < examples/no_delim.txt
    line 1 is missing delimiter '>': "[a] < b @ Rate(25)"

At worst, it will give you the line number and line that is
creating an issue:

    uv run systems-run < examples/invalid_flow.txt
    line 1 could not be parsed: "a > b @ Rate(0..2)"

Bare flow values are rejected with a migration hint:

    flow '5' must use Rate(...), Conversion(...), or Leak(...)

## Uploading distribution

Build a source distribution and wheel locally:

    uv build

Publishing is a separate, authenticated action. Do not publish this fork under
the upstream PyPI package name without the package owner's authorization.



## Syntax Specification

The full the syntax specification is available in [./docs/spec.md](./docs/spec.md),
and is replicated here to make this library easier to drive with an LLM.

---

This file specifies the language used for describing systems in `systems`.
There are three primary kinds of objects to specify:

* `stocks` hold values, and
* `flows` transition values from one stock to another.
* finally, `formula` are used to describe initial and maximum values for stocks,
    and the magnitude of flows.


## Specifying stocks

Stocks are specified on their own line, or implicitly in flow declarations:

    MyStock

This would create a stock named `MyStock` with an initial value of zero and
a maximum value of infinity:

    OtherStock(10)

You can also specify maximum values:

    ThirdStock(0, 10)

This would create `ThirdStock` with an initial value of zero, and a maximum value of ten.

Going back to `OtherStock` for a moment, you can also use the special literal `inf`
to explicitly specify its maximum value:

    OtherStock(10, inf)

This is a more explicit way to specify a stock with an infinite maximum.
Generally it's a strange indicator if you're using the `inf` literal directly,
and instead you'd use the special syntax for infinite flows:

    [InfiniteFlow]

This `InfiniteFlow` would have initial and maximum values of infinity.

Without going too far into the details, initial and maximums can be specified using any
legal formula, more on formulas below:

    Managers(2)
    Engineers(Managers * 4, Managers * 8)

In many cases, though, you'll end up specifying your stocks inline in your
flows, as opposed to doing them on their own lines, but the syntax
is the same.

## Flows

For example, this would have both `a` and `b` would initialize at zero,
and both would have infinite maximum values, in addition there would be
a flow of one unit per round from `a` to `b` (assuming that `a` is above zero):

    a > b @ Rate(1)

In the above example, `a` has an initial value of zero, so it would never
do anything. Most working systems address that problem by starting with
an infinite stock:

    [a] >  b  @ Rate(5)
     b  > [c] @ Rate(3)

In the above, `a` and `c` would be infinite, and `b` would start
with a value of zero. You can also solve the empty start problem
by specifying non-zero initial values for your stocks:

    a(10) > b(3)  @ Rate(5)
    b     > c(12) @ Rate(1)
    c     > a

In this example, `a` is initialized at 10, `b` at 3, and `c` at 12.
Note that you don't have to set the value at first reference. It is legal
to initialize a value at a later definition of a stock, e.g. this is fine:

    a(1) > b @ Rate(5)
    b(2) > c @ Rate(3)
    c(3) > a @ Rate(1)

However, it *is* illegal to initialize the same stock multiple times.

    a(1) > b(2) @ Rate(1)
    b(3) > a    @ Rate(1)

This will throw an error, because you can't initialize `b` twice with different values!

## Rates, Conversions and Leaks

Each line specifies two nodes and the link between them. Links are described
following the `@` character. The most common type of flow is a `rate`, which
is a fixed transfer of values in one stock to another.

After `@`, a flow must explicitly use `Rate(formula)`, `Conversion(formula)`,
or `Leak(formula)`. Names are case-insensitive. Bare numbers and expressions
such as `@ 5`, `@ 0.5`, and `@ Recruiters * 3` are rejected; the numeric
spelling never selects the flow kind. Ordinary numbers in stock parameters
and formulas remain valid, including `Rate(0.5)` and `Conversion(1)`.

To migrate older models, wrap integer literals and expressions in `Rate(...)`,
and single decimal literals in `Conversion(...)` to preserve their previous
behavior. Parenthesized decimals previously selected Rate, so migrate
`@ (0.5)` to `@ Rate((0.5))`. This change does not alter statements without `@`.
See [ADR-0001](docs/adr/0001-explicit-flow-kinds.md) for the decision.

For example, moving two units per round between `a` and `b`:

    a > b @ Rate(2)

Up to two units will be transfered from `a` to `b` each round.

Another common kind of flow is the `conversion` flow, which takes
the entire contents of the source stock and multiplies that value
against the conversion rate, adding the result to the next flow.

    a(10) > b @ Conversion(0.5)

The above would multiple `0.5` against `10` and move `5` units to `b`,
with the other `5` units being lost to the conversion rate (e.g. disappearing).
A common example of a conversion rate would be the offer acceptance rate
in a [hiring funnel](https://lethain.com/hiring-funnel/).

The third kind of flow is the `leak`, which combines properties of the
`rate` and `conversion` flows. It moves a fixed percentage of the source
flow into the destination flow, while leaving the remainder intact.

    a(10) > b @ Leak(0.2)

Considering the difference between the `conversion` and `leak`, if the above
were a `conversion`, then the value of `a` after one round would  be `0`, but if it's
a `leak`, then the value would be `8`.

## Formulas

Any flow value, initial value and maximum value can be a formula:

    Recruiters(3)
    Engineers(Managers * 4, Managers * 8)
    [Candidates] > Engineers @ Rate(Recruiters * 6)
    [Candidates] > Managers  @ Rate(Recruiters * 3)

The above system shows that `Engineers` has an initial value of `Managers * 4`,
a maximum value of `Managers * 8` and then shows that both `Engineers` and `Managers`
grow at multiples of the value of the `Recruiters` stock.

This is also a good example of using the `Recruiters` stock as
a variable, as it doesn't' actually change over time.
