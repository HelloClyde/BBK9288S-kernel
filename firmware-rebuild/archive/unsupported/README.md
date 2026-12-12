# Unsupported legacy harnesses

These three historical original-firmware analysis/UI harnesses imported the
alpha SD builder or its combined Debug/desktop/theme/settings boot runner.
Their exact C1526 source is retained as inactive`.py.txt` for provenance and
static observer tests. The old tools entry points now fail explicitly with
this explanation. No alpha builder, adapted firmware or captured model code
is included. These historical gates are not claimed runnable in this branch.

Use`tools/build_system_c.py`,`tools/test_system_c.py` runtime families and the
typed/stack/metadata/ROS tools for the supported reconstruction workflow.
The archived raw NAND UI paths need a separate neutral runner before reuse;
their old assertions were not removed or called passing.

The oldstage2/3/4 package coordinators also relied on external alpha28
immutability hashes and local acceptance directories. Their CLI bodies are
archived as inactive text. Generic package promotion/output-capture helpers
remain importable for the existing negative/rollback tests; no historical
package acceptance or alpha immutability check is claimed in this branch.
