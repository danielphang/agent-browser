import json, sys
nodes = json.load(open(sys.argv[1]))
by = {n['nodeId']: n for n in nodes}
def walk(nid, d=0):
    n = by.get(nid)
    if not n: return
    r = n.get('role', {}).get('value'); nm = n.get('name', {}).get('value'); v = n.get('value', {}).get('value')
    props = {p['name']: p['value'].get('value') for p in n.get('properties', [])}
    props = {k: v2 for k, v2 in props.items() if k in ('checked','selected','pressed','expanded','disabled','readonly','focused','placeholder','editable')}
    if r != 'InlineTextBox':
        print('  '*d + f"{r} {nm!r} v={v!r} ign={n.get('ignored')} b={n.get('backendDOMNodeId')} {props or ''}")
    for c in n.get('childIds', []): walk(c, d+1)
walk(nodes[0]['nodeId'])
