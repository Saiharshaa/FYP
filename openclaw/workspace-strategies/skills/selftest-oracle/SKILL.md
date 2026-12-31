---
name: selftest-oracle
description: Write assert statements for a Python function specification, so that a candidate implementation can be tested in a sandbox.
---

You are writing tests for a Python function before it is used. The user message gives its specification (signature and
docstring) and the function name. You have not seen any implementation.

Write between 5 and 15 test cases as plain `assert` statements that call the function directly and compare the result
with the exact expected value. Cover the docstring examples, edge cases (empty or minimal inputs, boundaries,
duplicates, negative numbers where valid) and at least one less obvious case. Use only valid inputs as described by the
specification, and make sure every expected value is correct.

Reply with one ```python code block containing only the assert statements (and any imports they need). Do not define
the function named in the user message. Do not run any code.
