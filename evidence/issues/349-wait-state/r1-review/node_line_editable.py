"""R1: the `now:` line of a --ref timeout vs the snapshot line of the same AX node, for a `<p contenteditable>`
(the AX shape Chrome 158 gives, as in abx/tests/test_snapshot.py::test_only_the_editing_host_is_a_textbox, #286)."""
from abx import page

def prop(name, typ, value):
    return {"name": name, "value": {"type": typ, "value": value}}

root = {"nodeId": "1", "backendDOMNodeId": 1, "ignored": False, "role": {"value": "RootWebArea"},
        "name": {"value": "T"}, "childIds": ["4"], "properties": [prop("focusable", "booleanOrUndefined", True)]}
para = {"nodeId": "4", "parentId": "1", "backendDOMNodeId": 4, "ignored": False, "role": {"value": "paragraph"},
        "name": {"value": ""}, "value": {"type": "string", "value": "SFO"}, "childIds": [],
        "properties": [prop("focusable", "booleanOrUndefined", True), prop("editable", "token", "richtext")]}
print("snapshot line :", page.format_snapshot([root, para], "http://x/", "T").splitlines()[-1])
print("timeout now:  :", page.node_line(para))
