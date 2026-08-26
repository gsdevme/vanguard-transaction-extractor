"""Pure parsers: captured JSON (or DOM) -> typed domain records.

Parsers never touch the network; they read already-captured data, so they are
fully unit-testable against small fixtures.
"""
