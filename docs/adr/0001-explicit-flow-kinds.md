# Require explicit flow kinds after `@`

Previously, a bare decimal after `@` selected Conversion, while integers,
expressions and parenthesized decimals selected Rate; spelling could change
transfer behavior without changing a numeric value. We require explicit,
case-insensitive `Rate(formula)`, `Conversion(formula)` or `Leak(formula)`
after `@`, trading shorthand for predictable domain meaning and deleting
numeric-token-based flow inference rather than retaining a compatibility mode.

This intentionally breaks shorthand model files. Migrate integer literals
and expressions to `Rate(...)` and single decimal literals to `Conversion(...)`
to preserve previous behavior; a parenthesized decimal needs `Rate((...))`.
Ordinary numeric literals, stock parameters, formula evaluation, `[Stock]`,
and statements without `@` remain unchanged. Numeric type constructors,
omitted-flow semantics, formula deepening and transfer-accounting fixes are
outside this decision.
