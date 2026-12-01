# Business-rule declarations, examples and approvals

An application can attach several rules to one table. Its framework exports the bound
declarations for inspection. A workbench can show the owner what a rule reads, what it
decides, which examples have been confirmed and who approved the current revision.

| Application file | Schema | Contents |
| --- | --- | --- |
| `rules-surface.json` | `rules-declaration.schema.json` | The rules that the application composed |
| `rules-examples.json` | `rules-examples.schema.json` | Independent inputs and expected outcomes |
| `rules-approvals.json` | `rules-approvals.schema.json` | Decisions about specific rule and example revisions |

All three files carry integer `schemaVersion` 1. Each schema has a companion
`*.fixtures.json` with valid documents and invalid documents naming the expected
field. The quote data and reviewer identities in those fixtures are synthetic.

## What the owner sees

| Prior discount | Requested change | Expected outcome |
| --- | --- | --- |
| New quote | Set discount to 25.00% | Accept |
| New quote | Set discount to 25.01% | Refuse |
| 30.00% | Change the description | Accept |
| 30.00% | Set discount to 25.00% | Accept |
| 30.00% | Set discount to 29.00% | Refuse |

The invariant reads `discount_pct` and says “A discount above 25% is refused.”
A create checks it. An update checks it when that input changes. Thus a historical
quote retains its 30% discount on an unrelated edit. A refused operation preserves
the complete stored row. The same fixtures describe a derived margin and an order
transition requiring a named permission.

## Reading a declaration

Rule IDs are stable and unique within the application. Write the surface in ascending
rule ID order when pinning it. Each rule names its table,
owner sentence, optional source and evaluator semantics version. Its `columns`
map describes exactly the columns it reads or writes, including their nullability
and personal-data classification. Decimal precision is at most 15 significant
digits and scale must fit precision. A custom Python helper exports the same
bound expression as writing it directly on the model.

- An `invariant` has a boolean `condition`. Its `reads` are the referenced columns and its `writes` are empty.
- A `derived` rule has a `formula` and writes its single `target`. Its `reads` are the formula's inputs. A directly referenced derived input also identifies its rule and revision in `dependencies`. Each dependency hash in turn covers its own dependencies.
- A `transitions` rule reads its state column. Its body names the initial state and each allowed pair of states. A move can name a required permission. Creation checks the initial state. An unchanged state permits an unrelated edit. An undeclared move yields a conflict, and a declared move without its required grant yields permission denial.

The expression grammar uses tagged nodes. A column node names its bound column.
Arithmetic, comparison, boolean conjunction/disjunction and binary `min`/`max`
have left and right operands. The null test and boolean negation take one argument.
Rounding names its argument, number of places and decimal rounding mode. Literals
carry their type in the operator. Decimal literals are plain base-ten strings with
no redundant leading or fractional trailing zeros. Zero is `"0"`. Dates use
calendar dates and datetimes use UTC instants.

A schema validator checks the document structure. The composing framework checks
the actual model and grants, operand and result types, dependency hashes and
cycles, decimal bounds, and agreement between the expression, bindings and column
metadata. It rejects duplicate IDs, competing derived writers and duplicate
transition pairs. A read-only inspector can identify an unsupported rule by ID and
continue with other rules. Runtime enforcement requires a supported kind and
semantics version for every active rule.

## Reading an example or approval

An example identifies its rule and operation. `before` supplies relevant prior
column values for updates and archives. `changes` supplies the input patch,
preserving the distinction between an omitted field and an explicit null.
Decimal inputs and expected decimal outputs use strings and can retain column
scale. Grants name the permissions available for the operation. Accepted examples
may name expected output values. A refusal names its category.

A new example is proposed. A matching example approval with outcome `confirmed`
establishes its confirmed status. A rule approval records `accepted` for the
current revision or `retired` for the last active revision of a removed rule.
Each decision names its approver and a UTC instant. Approval history persists
after a rule is removed. Consumers match subject, ID, outcome and digest. The
application's review process establishes who may approve the file.

## Reproducing a revision

1. Build the bound rule or example record. Omit optional fields that are absent.
   Sort and deduplicate `reads`, `writes` and example `grants`. Sort moves by
   `from` then `to`. String ordering uses Unicode scalar values. Keep expression
   operands in their declared order. Keep bound rule dependencies by ID.
2. Remove only the record's own `contentHash`. Wrap the resulting record in an
   object with `schemaVersion` equal to 1, `subject` equal to `rule` or `example`,
   and `record` equal to that record.
3. Encode compact UTF-8 JSON with object keys sorted recursively by Unicode scalar
   value. Preserve Unicode without normalization. Escape quotes, backslashes and
   control characters, using the JSON short escapes where available and lowercase
   four-digit Unicode escapes for the remaining controls. Emit other Unicode
   scalar values directly. Encode each mathematical integer in base ten without a fraction, exponent or
   negative zero. Use decimal strings for quantities outside the interoperable
   integer range.
4. Prefix the lowercase SHA-256 hex digest of those bytes with `sha256:`.
   Duplicate object keys and lone surrogate code points have no canonical encoding
   in this contract. Readers verify computed hashes before consulting approvals.

Changing an owner's sentence, decimal scale, permission or bound dependency changes
the rule revision. Changing an example changes its own revision. The valid quote
fixtures include complete documents and reproducible digests for both subjects.
