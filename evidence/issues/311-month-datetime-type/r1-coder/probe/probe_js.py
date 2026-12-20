"""#311 r1 coder: what Chrome's date/time parts report from the abx world. usage (ABX_* env as probe.py sets it):
probe_js.py <field ref> <text>  -- clicks the field's first part as `type` does, then sends `text` one key at a time
(a token in [] is a named key, e.g. [ArrowRight]) and after each key prints, from JS run on the first part: the index
of root.activeElement among the parts, the index of the part matching :focus, and each part's aria-label,
aria-valuenow, aria-valuetext."""
import asyncio, json, re, sys

from abx import cli, human
from abx.page import _parts

JS = """function () {
  const root = this.getRootNode(), parts = [...root.querySelectorAll('[role=spinbutton]')];
  return [parts.indexOf(root.activeElement), parts.findIndex(p => p.matches(':focus')),
          parts.map(p => [p.getAttribute('aria-label'), p.getAttribute('aria-valuenow'), p.getAttribute('aria-valuetext')])];
}"""


async def probe(self):
    await self.check_ref()
    ref = self.args.ref
    el = await self.ref_tab(ref)
    node = (await el.send("DOM.describeNode", {"backendNodeId": ref.node, "depth": -1, "pierce": True}))["node"]
    parts = list(_parts(node, "role", "spinbutton"))
    print("parts", parts)
    first = await el.first_part(ref.node)
    await el.click_node(first, text=False)
    print("after click", json.dumps(await el.call(parts[0], JS)))
    for tok in re.findall(r"\[\w+\]|.", self.args.text, re.S):
        if tok.startswith("["):
            await self.tab.keys(human.press_key_events(tok[1:-1]))
        else:
            await self.tab.type_text(tok)
        print(repr(tok), json.dumps(await el.call(parts[0], JS)))


async def main():
    args = cli.parser().parse_args(["type", sys.argv[1], sys.argv[2]])
    import os
    run = cli.Run(args, os.environ)
    cli.Run.cmd_type = probe
    try:
        out = await run.main()
        print(out)
    finally:
        await run.close()

asyncio.run(main())
