"""Draw the processes of processes.py: one .bpmn, one .svg and one .md for each, all with the same coordinates.

    python scripts/bpmn/build.py            writes docs/bpmn/
    python scripts/bpmn/build.py --check    only checks the model and the drawing
    python scripts/bpmn/build.py --png      also a PNG for Word, below 4000 px, with a Chromium on the PATH

Standard library only. The layout follows a fixed grid: column 180 px, row 130 px, one lane per role.
"""
import shutil
import subprocess
import sys
import textwrap
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from processes import PROCESSES, VERSION  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "docs/bpmn"
SIZE = {"task": (120, 80), "gateway": (50, 50), "event": (36, 36), "store": (50, 50)}
TASKS = {"user": "userTask", "manual": "manualTask", "service": "serviceTask", "send": "sendTask", "receive": "receiveTask",
         "rule": "businessRuleTask", "sub": "subProcess"}
GATEWAYS = {"xor": "exclusiveGateway", "and": "parallelGateway"}
EVENTS = {"start": "startEvent", "end": "endEvent", "catch": "intermediateCatchEvent", "boundary": "boundaryEvent"}
KIND = {"user": "Người, trên hệ thống", "manual": "Người, ngoài hệ thống", "service": "Hệ thống", "send": "Gửi thông tin", "receive": "Chờ nhận", "rule": "Hệ thống, theo quy tắc",
        "sub": "Quy trình con", "start": "Bắt đầu", "end": "Kết thúc", "catch": "Chờ", "boundary": "Sự kiện xen ngang"}
NS = ('xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
      'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
      'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')


def family(kind):
    return "task" if kind in TASKS else "gateway" if kind in GATEWAYS else "store" if kind == "store" else "event"


class Drawing:
    """Coordinates of one process."""

    def __init__(self, process):
        self.p, self.items, self.flows, self.problems = process, {}, [], []
        self.lanes, self.above, self.below = process["lanes"], process.get("above", []), process.get("below", [])
        for spec in process["elements"]:
            item = dict(zip(("id", "kind", "name", "lane", "col", "row"), spec[:6])) if not isinstance(spec, dict) else dict(spec)
            if not isinstance(spec, dict):
                item.update(spec[6] if len(spec) > 6 else {})
            item.setdefault("row", 0)
            self.items[item["id"]] = item
        for number, flow in enumerate(process["flows"], 1):
            source, target, label, route = (*flow, "", None)[:4] if len(flow) < 4 else flow
            self.flows.append({"id": f"Flow_{number}", "s": source, "t": target, "label": label or "", "route": route})
        self.messages = [{"id": f"Message_{i}", "s": s, "t": t, "label": label, "shift": shift} for i, (s, t, label, shift) in enumerate(process.get("messages", []), 1)]
        self._place()
        for flow in self.flows:
            flow["points"] = self._route(flow)
        for message in self.messages:
            message["points"] = self._message(message)
        self.links = [{"id": f"Data_{i['id']}", "store": i["id"], "task": i["task"], "write": i.get("write", False), "points": self._data(i)} for i in self.items.values() if i["kind"] == "store"]
        self._check()

    def _place(self):
        rows = {lane: 1 for lane in self.lanes}
        for item in self.items.values():
            if item["kind"] != "boundary":
                rows[item["lane"]] = max(rows[item["lane"]], item["row"] + 1)
        self.y0 = 40 + 120 * len(self.above)
        self.top, y = {}, self.y0
        for lane in self.lanes:
            height = 160 + 130 * (rows[lane] - 1)
            self.top[lane] = (y, height)
            y += height
        self.height, self.width = y - self.y0, 200 + 180 * max(i["col"] for i in self.items.values() if "col" in i) + 120 - 40
        self.pools = {name: (40, 40 + 120 * i, self.width, 60) for i, name in enumerate(self.above)}
        self.pools.update({name: (40, y + 60 + 120 * i, self.width, 60) for i, name in enumerate(self.below)})
        self.bottom = max([y, *(b[1] + 60 for b in self.pools.values())])
        for item in self.items.values():
            if item["kind"] == "boundary":
                continue
            w, h = SIZE[family(item["kind"])]
            cx, cy = 200 + 180 * item["col"] + item.get("dx", 0), self.top[item["lane"]][0] + 80 + 130 * item["row"]
            item.update(cx=cx, cy=cy, box=(cx - w / 2, cy - h / 2, w, h))
        for item in self.items.values():
            if item["kind"] == "boundary":
                x, y, w, h = self.items[item["on"]]["box"]
                item["lane"], item["row"], item["col"] = (self.items[item["on"]][k] for k in ("lane", "row", "col"))
                by = y - 18 if item.get("side") == "top" else y + 62
                item.update(cx=x + 88, cy=by + 18, box=(x + 70, by, 36, 36))

    def port(self, item, side):
        x, y, w, h = item["box"]
        return {"right": (x + w, y + h / 2), "left": (x, y + h / 2), "top": (x + w / 2, y), "bottom": (x + w / 2, y + h)}[side]

    def incoming(self, name):
        return [f for f in self.flows if f["t"] == name]

    def outgoing(self, name):
        return [f for f in self.flows if f["s"] == name]

    def _route(self, flow):
        s, t = self.items[flow["s"]], self.items[flow["t"]]
        sx, sy, tx, ty = s["cx"], s["cy"], t["cx"], t["cy"]
        P = lambda item, side: self.port(item, side)
        lane_top, lane_height = self.top[s["lane"]]
        if flow["route"] == "over":  # Back along the top of the source lane.
            return [P(s, "top"), (sx, lane_top + 15), (tx, lane_top + 15), P(t, "top" if t["cy"] >= lane_top + 15 else "bottom")]
        if flow["route"] == "under":  # Back along the bottom of the source lane.
            y = lane_top + lane_height - 15
            return [P(s, "bottom"), (sx, y), (tx, y), P(t, "bottom" if t["cy"] < y else "top")]
        if flow["route"] == "right":
            x = t["box"][0] - 30
            return [P(s, "right"), (x, sy), (x, ty), P(t, "left")]
        if flow["route"] == "row":  # Straight to the height of the target, then into its left side.
            return [P(s, "bottom" if ty > sy else "top"), (sx, ty), P(t, "left")]
        if flow["route"] == "west":
            return [P(s, "left"), P(t, "right")]
        if s["kind"] == "boundary":
            return [P(s, "top" if s.get("side") == "top" else "bottom"), (sx, ty), P(t, "left")]
        if sx == tx:
            return [P(s, "bottom"), P(t, "top")] if ty > sy else [P(s, "top"), P(t, "bottom")]
        if t["col"] <= s["col"]:
            if s["lane"] == t["lane"]:
                y = lane_top + lane_height - 15
                return [P(s, "bottom"), (sx, y), (tx, y), P(t, "bottom")]
            if lane_top < self.top[t["lane"]][0]:
                return [P(s, "top"), (sx, lane_top + 15), (tx, lane_top + 15), P(t, "top")]
            y = lane_top + lane_height - 15
            return [P(s, "bottom"), (sx, y), (tx, y), P(t, "bottom")]
        if t["kind"] in GATEWAYS and len(self.incoming(t["id"])) > 1 and ty != sy:
            if s["kind"] in GATEWAYS:
                y = ty + 55 if ty < sy else ty - 55
                return [P(s, "top" if ty < sy else "bottom"), (sx, y), (tx, y), P(t, "bottom" if ty < sy else "top")]
            return [P(s, "right"), (tx, sy), P(t, "top" if ty > sy else "bottom")]
        if sy == ty:
            return [P(s, "right"), P(t, "left")]
        if s["kind"] in GATEWAYS:
            return [P(s, "bottom" if ty > sy else "top"), (sx, ty), P(t, "left")]
        x = t["box"][0] - 30
        return [P(s, "right"), (x, sy), (x, ty), P(t, "left")]

    def _message(self, m):
        outside = m["s"] if m["s"] in self.pools else m["t"]
        item = self.items[m["t"] if outside == m["s"] else m["s"]]
        above = self.pools[outside][1] < self.y0
        x = item["cx"] + m["shift"]
        a = (x, item["box"][1] if above else item["box"][1] + item["box"][3])
        b = (x, self.pools[outside][1] + (60 if above else 0))
        return [b, a] if m["s"] in self.pools else [a, b]

    def _data(self, store):
        task = self.items[store["task"]]
        a, b = (self.port(store, "top"), self.port(task, "bottom")) if store["cy"] > task["cy"] else (self.port(store, "bottom"), self.port(task, "top"))
        return [b, a] if store.get("write") else [a, b]

    def _check(self):
        """The rules of a readable BPMN diagram, and no line through a shape."""
        say = self.problems.append
        boxes = {n: i["box"] for n, i in self.items.items()}
        names = list(boxes)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                (ax, ay, aw, ah), (bx, by, bw, bh) = boxes[a], boxes[b]
                attached = self.items[a].get("on") == b or self.items[b].get("on") == a
                if not attached and ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                    say(f"{a} overlaps {b}")
        lines = [(f["id"], (f["s"], f["t"]), f["points"]) for f in self.flows] + [(m["id"], (m["s"], m["t"]), m["points"]) for m in self.messages]
        lines += [(l["id"], (l["store"], l["task"]), l["points"]) for l in self.links]
        for name, ends, points in lines:
            for (x1, y1), (x2, y2) in zip(points, points[1:]):
                if x1 != x2 and y1 != y2:
                    say(f"{name} {ends} is not straight")
                for other, (x, y, w, h) in boxes.items():
                    if other in ends or self.items[other].get("on") in ends or other in [self.items[e].get("on") for e in ends if e in self.items]:
                        continue
                    if min(x1, x2) < x + w and max(x1, x2) > x and min(y1, y2) < y + h and max(y1, y2) > y:
                        say(f"{name} {ends} passes through {other}")
        for item in self.items.values():
            kind, into, out = item["kind"], len(self.incoming(item["id"])), self.outgoing(item["id"])
            if kind == "store":
                continue
            if kind not in ("start", "boundary") and not into:
                say(f"{item['id']} cannot be reached")
            if kind != "end" and not out:
                say(f"{item['id']} has no way out")
            if kind in GATEWAYS:
                ports = [f["points"][0] for f in out] + [f["points"][-1] for f in self.incoming(item["id"])] * (len(out) > 1)
                if len(ports) != len(set(ports)):
                    say(f"{item['id']} has two flows on one corner")
                if into > 1 and len(out) > 1:
                    say(f"{item['id']} merges and splits")
                if kind == "xor" and len(out) > 1 and (not item["name"].endswith("?") or not all(f["label"] for f in out)):
                    say(f"{item['id']} needs a question and answers")
            elif into > 1:
                say(f"{item['id']} has several incoming flows without a merge")
            elif len(out) > 1:
                say(f"{item['id']} has several outgoing flows without a split")
            if family(kind) == "task" and len(wrap(item["name"], 16)) > (3 if kind == "sub" else 4):
                say(f"{item['id']}: the name is too long")
        if len(self.items) > 32:
            say(f"{len(self.items)} elements: split the diagram")


def wrap(text, width):
    """As few lines as the width allows, of about the same length."""
    lines = textwrap.wrap(text, width, break_long_words=False) or [""]
    for narrow in range(width - 1, 5, -1):
        other = textwrap.wrap(text, narrow, break_long_words=False)
        if len(other) > len(lines):
            break
        lines = other
    return lines


# ---------------------------------------------------------------- BPMN 2.0 XML

def number(value):
    return f"{value:g}"


def marker(item):
    kind, ident = item.get("marker"), f"{item['id']}_def"
    if kind == "timer":
        return f'<bpmn:timerEventDefinition id="{ident}" />'
    if kind == "message":
        return f'<bpmn:messageEventDefinition id="{ident}" />'
    if kind == "conditional":
        return f'<bpmn:conditionalEventDefinition id="{ident}"><bpmn:condition xsi:type="bpmn:tFormalExpression" /></bpmn:conditionalEventDefinition>'
    return ""


def label_shape(item):
    """Bounds of a name drawn outside its shape, so that a modeler shows it where the picture has it."""
    if family(item["kind"]) == "task" or not item["name"]:
        return ""
    lines, x, y, _anchor = outside_label(item)
    width = max(len(line) for line in lines) * 6.6
    left = x - width / 2 if _anchor == "middle" else x - width if _anchor == "end" else x
    return f'<bpmndi:BPMNLabel><dc:Bounds x="{number(round(left))}" y="{number(round(y - 9))}" width="{number(round(width))}" height="{14 * len(lines)}" /></bpmndi:BPMNLabel>'


def bpmn(d):
    p, e = d.p, lambda s: escape(s, quote=True)
    out = ['<?xml version="1.0" encoding="UTF-8"?>', f'<bpmn:definitions {NS} id="Definitions_{p["id"]}" targetNamespace="urn:process:bpmn">',
           '  <bpmn:collaboration id="Collaboration_1">', f'    <bpmn:participant id="Participant_1" name="{e(p["pool"])}" processRef="Process_1" />']
    pool_id = {name: f"Pool_{i}" for i, name in enumerate(d.pools, 1)}
    out += [f'    <bpmn:participant id="{pool_id[name]}" name="{e(name)}" />' for name in d.pools]
    out += [f'    <bpmn:messageFlow id="{m["id"]}" name="{e(m["label"])}" sourceRef="{pool_id.get(m["s"], m["s"])}" targetRef="{pool_id.get(m["t"], m["t"])}" />' for m in d.messages]
    out += ['  </bpmn:collaboration>', f'  <bpmn:process id="Process_1" name="{e(p["title"])}" isExecutable="false">', '    <bpmn:laneSet id="LaneSet_1">']
    for i, lane in enumerate(d.lanes, 1):
        out.append(f'      <bpmn:lane id="Lane_{i}" name="{e(lane)}">')
        out += [f'        <bpmn:flowNodeRef>{n}</bpmn:flowNodeRef>' for n, item in d.items.items() if item["lane"] == lane and item["kind"] not in ("store", "boundary")]
        out.append('      </bpmn:lane>')
    out.append('    </bpmn:laneSet>')
    for n, item in d.items.items():
        kind = item["kind"]
        if kind == "store":
            out.append(f'    <bpmn:dataStoreReference id="{n}" name="{e(item["name"])}" />')
            continue
        tag = TASKS.get(kind) or GATEWAYS.get(kind) or EVENTS[kind]
        extra = f' attachedToRef="{item["on"]}" cancelActivity="false"' if kind == "boundary" else ""
        out.append(f'    <bpmn:{tag} id="{n}" name="{e(item["name"])}"{extra}>')
        if item.get("note"):
            out.append(f'      <bpmn:documentation>{escape(item["note"])}</bpmn:documentation>')
        out += [f'      <bpmn:incoming>{f["id"]}</bpmn:incoming>' for f in d.incoming(n)]
        out += [f'      <bpmn:outgoing>{f["id"]}</bpmn:outgoing>' for f in d.outgoing(n)]
        for link in (l for l in d.links if l["task"] == n):
            if link["write"]:
                out.append(f'      <bpmn:dataOutputAssociation id="{link["id"]}"><bpmn:targetRef>{link["store"]}</bpmn:targetRef></bpmn:dataOutputAssociation>')
            else:
                out.append(f'      <bpmn:property id="{link["id"]}_in" name="__targetRef_placeholder" />')
                out.append(f'      <bpmn:dataInputAssociation id="{link["id"]}"><bpmn:sourceRef>{link["store"]}</bpmn:sourceRef><bpmn:targetRef>{link["id"]}_in</bpmn:targetRef></bpmn:dataInputAssociation>')
        if kind == "sub":
            out += [f'      <bpmn:startEvent id="{n}_start" name="Bắt đầu"><bpmn:outgoing>{n}_flow</bpmn:outgoing></bpmn:startEvent>',
                    f'      <bpmn:endEvent id="{n}_end" name="Xong"><bpmn:incoming>{n}_flow</bpmn:incoming></bpmn:endEvent>',
                    f'      <bpmn:sequenceFlow id="{n}_flow" sourceRef="{n}_start" targetRef="{n}_end" />']
        if marker(item):
            out.append("      " + marker(item))
        out.append(f'    </bpmn:{tag}>')
    out += [f'    <bpmn:sequenceFlow id="{f["id"]}" name="{e(f["label"])}" sourceRef="{f["s"]}" targetRef="{f["t"]}" />' for f in d.flows]
    out += ['  </bpmn:process>', '  <bpmndi:BPMNDiagram id="BPMNDiagram_1">', '    <bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Collaboration_1">']
    bounds = lambda x, y, w, h: f'<dc:Bounds x="{number(x)}" y="{number(y)}" width="{number(w)}" height="{number(h)}" />'
    shape = lambda n, box, extra="", label="": f'      <bpmndi:BPMNShape id="{n}_di" bpmnElement="{n}"{extra}>{bounds(*box)}{label}</bpmndi:BPMNShape>'
    out.append(shape("Participant_1", (40, d.y0, d.width, d.height), ' isHorizontal="true"'))
    out += [shape(f"Lane_{i}", (70, d.top[lane][0], d.width - 30, d.top[lane][1]), ' isHorizontal="true"') for i, lane in enumerate(d.lanes, 1)]
    out += [shape(pool_id[name], box, ' isHorizontal="true"') for name, box in d.pools.items()]
    for n, item in d.items.items():
        extra = ' isMarkerVisible="true"' if item["kind"] == "xor" else ' isExpanded="false"' if item["kind"] == "sub" else ""
        out.append(shape(n, item["box"], extra, label_shape(item)))
    for line in (*d.flows, *d.messages, *d.links):
        points = "".join(f'<di:waypoint x="{number(x)}" y="{number(y)}" />' for x, y in line["points"])
        name = ""
        if line.get("label"):
            x, y, anchor = flow_label(line) if line["id"].startswith("Flow") else message_label(d, line)
            wide = round(len(line["label"]) * 7.6 + 14)  # A modeler breaks a name that does not fit.
            x -= wide - 7 if anchor == "end" else 7
            name = f'<bpmndi:BPMNLabel><dc:Bounds x="{number(round(x))}" y="{number(y - 10)}" width="{wide}" height="14" /></bpmndi:BPMNLabel>'
        out.append(f'      <bpmndi:BPMNEdge id="{line["id"]}_di" bpmnElement="{line["id"]}">{points}{name}</bpmndi:BPMNEdge>')
    out += ['    </bpmndi:BPMNPlane>', '  </bpmndi:BPMNDiagram>']
    for n in (n for n, item in d.items.items() if item["kind"] == "sub"):
        out += [f'  <bpmndi:BPMNDiagram id="{n}_diagram">', f'    <bpmndi:BPMNPlane id="{n}_plane" bpmnElement="{n}">',
                f'      <bpmndi:BPMNShape id="{n}_start_di" bpmnElement="{n}_start"><dc:Bounds x="180" y="160" width="36" height="36" /></bpmndi:BPMNShape>',
                f'      <bpmndi:BPMNShape id="{n}_end_di" bpmnElement="{n}_end"><dc:Bounds x="400" y="160" width="36" height="36" /></bpmndi:BPMNShape>',
                f'      <bpmndi:BPMNEdge id="{n}_flow_di" bpmnElement="{n}_flow"><di:waypoint x="216" y="178" /><di:waypoint x="400" y="178" /></bpmndi:BPMNEdge>',
                '    </bpmndi:BPMNPlane>', '  </bpmndi:BPMNDiagram>']
    return "\n".join([*out, '</bpmn:definitions>', ''])


# ---------------------------------------------------------------- SVG

def text(x, y, lines, size=12, anchor="middle", extra="", step=None):
    step, spans = step or size * 1.22, []
    first = y - step * (len(lines) - 1) / 2
    for i, line in enumerate(lines):
        spans.append(f'<text x="{number(round(x, 1))}" y="{number(round(first + i * step, 1))}" text-anchor="{anchor}" dominant-baseline="central" font-size="{size}"{extra}>{escape(line)}</text>')
    return "".join(spans)


def outside_label(item):
    """Lines, x, y of the first line and anchor of the name of an event, gateway or data store."""
    kind, (x, y, w, h) = item["kind"], item["box"]
    lines = wrap(item["name"], 21 if family(kind) == "gateway" else 18)
    if kind == "store":
        return wrap(item["name"], 22), item["cx"], y + h + 10, "middle"
    if kind == "boundary":
        lines = wrap(item["name"], 20)
        return lines, item["cx"] + 24, y + 6 - 14 * (len(lines) - 1) if item.get("side") == "top" else y + h + 6, "start"
    used = item.get("label") or ("top" if "bottom" in item["sides"] and "top" not in item["sides"] else "bottom" if family(kind) == "event" or "top" in item["sides"] else "top")
    if used == "corner":  # Both the top and the bottom have a line: beside the upper corner.
        return lines, item["cx"] + 12, y - 14 * (len(lines) - 1) - 1, "start"
    if used == "low":
        return lines, item["cx"] + 12, y + h + 8, "start"
    return (lines, item["cx"], y - 9 - 14 * (len(lines) - 1), "middle") if used == "top" else (lines, item["cx"], y + h + 13, "middle")


def flow_label(flow):
    (x1, y1), (x2, y2) = flow["points"][:2]
    if y1 == y2:
        return (x1 + 8, y1 - 11, "start") if x2 > x1 else (x1 - 8, y1 - 11, "end")
    return x1 + 8, y1 + (16 if y2 > y1 else -16), "start"


def message_label(d, m):
    x = m["points"][0][0]
    pool = next(b for n, b in d.pools.items() if n in (m["s"], m["t"]))
    y = pool[1] - 28 if pool[1] > d.y0 else pool[1] + 88
    return (x - 8, y, "end") if m["shift"] < 0 else (x + 8, y, "start")


def icon(item):
    x, y = item["box"][0] + 14, item["box"][1] + 13
    line = 'fill="none" stroke="#111" stroke-width="1.2"'
    kind = item["kind"]
    if kind == "user":
        return f'<circle cx="{x}" cy="{y - 3}" r="4" {line}/><path d="M {x - 7},{y + 9} q7,-11 14,0" {line}/>'
    if kind == "service":
        return f'<circle cx="{x}" cy="{y}" r="6.5" {line} stroke-dasharray="3,2"/><circle cx="{x}" cy="{y}" r="2.5" {line}/>'
    if kind == "send":
        return f'<rect x="{x - 7}" y="{y - 6}" width="15" height="10" fill="#111"/><path d="M {x - 7},{y - 6} l7.5,5.5 l7.5,-5.5" stroke="#fff" fill="none" stroke-width="1.1"/>'
    if kind == "rule":
        return f'<rect x="{x - 8}" y="{y - 6}" width="16" height="12" fill="#fff" stroke="#111"/><path d="M {x - 8},{y - 2} h16 M {x - 3},{y - 2} v8" stroke="#111"/>'
    if kind == "manual":  # A hand.
        return f'<path d="M {x - 7},{y + 5} v-6 l5,-5 h2 l-2,4 h9 v2 h-5 h5 v2.4 h-5 h4 v2.4 h-4 h3 v2.2 h-9 z" {line}/>'
    return ""


def svg(d):
    width, height = 40 + d.width + 40, d.bottom + 40
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{number(width)}" height="{number(height)}" viewBox="0 0 {number(width)} {number(height)}" font-family="Inter, Helvetica, Arial, sans-serif" fill="#111">',
           f'<title>{escape(d.p["title"])}</title>',
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 z" fill="#111"/></marker>'
           '<marker id="arrO" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="10" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 z" fill="#fff" stroke="#111" stroke-width="1.2"/></marker>'
           '<marker id="circ" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="10" markerHeight="10" markerUnits="userSpaceOnUse"><circle cx="5" cy="5" r="3.5" fill="#fff" stroke="#111" stroke-width="1.2"/></marker>'
           '<marker id="open" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" orient="auto" markerUnits="userSpaceOnUse"><path d="M1,1 L9,5 L1,9" fill="none" stroke="#111" stroke-width="1.2"/></marker></defs>',
           '<rect width="100%" height="100%" fill="#fff"/>']
    x, y, w, h = 40, d.y0, d.width, d.height
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#111" stroke-width="1.6"/><line x1="{x + 30}" y1="{y}" x2="{x + 30}" y2="{y + h}" stroke="#111" stroke-width="1.6"/>')
    out.append(f'<text transform="translate({x + 15}, {number(y + h / 2)}) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-size="15" font-weight="600">{escape(d.p["pool"])}</text>')
    for i, lane in enumerate(d.lanes):
        top, tall = d.top[lane]
        if i:
            out.append(f'<line x1="{x + 30}" y1="{top}" x2="{x + w}" y2="{top}" stroke="#111" stroke-width="1.1"/>')
        out.append(f'<line x1="{x + 60}" y1="{top}" x2="{x + 60}" y2="{top + tall}" stroke="#111" stroke-width="1.1"/>')
        parts = wrap(lane, 24)
        for j, part in enumerate(parts):
            out.append(f'<text transform="translate({number(x + 45 + (j - (len(parts) - 1) / 2) * 13)}, {number(top + tall / 2)}) rotate(-90)" text-anchor="middle" dominant-baseline="central" font-size="{12.5 if len(parts) == 1 else 11}">{escape(part)}</text>')
    for name, (px, py, pw, ph) in d.pools.items():
        out.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#fff" stroke="#111" stroke-width="1.6"/>' + text(px + pw / 2, py + 30, [name], 15, extra=' font-weight="600"'))
    path = lambda points: "M " + " L ".join(f"{number(a)},{number(b)}" for a, b in points)
    out += [f'<path d="{path(f["points"])}" fill="none" stroke="#111" stroke-width="1.5" stroke-linejoin="round" marker-end="url(#arr)"/>' for f in d.flows]
    out += [f'<path d="{path(m["points"])}" fill="none" stroke="#111" stroke-width="1.3" stroke-dasharray="7,5" marker-start="url(#circ)" marker-end="url(#arrO)"/>' for m in d.messages]
    out += [f'<path d="{path(l["points"])}" fill="none" stroke="#111" stroke-width="1.2" stroke-dasharray="2,3" marker-end="url(#open)"/>' for l in d.links]
    halo = ' stroke="#fff" stroke-width="4" paint-order="stroke" stroke-linejoin="round"'
    for item in d.items.values():
        cx, cy, kind, (bx, by, bw, bh) = item["cx"], item["cy"], item["kind"], item["box"]
        if kind in TASKS:
            lines = wrap(item["name"], 16)
            out.append(f'<rect x="{bx}" y="{by}" width="120" height="80" rx="10" fill="#fff" stroke="#111" stroke-width="1.6"/>{icon(item)}')
            if kind == "sub":
                out.append(f'<rect x="{cx - 7}" y="{cy + 23}" width="14" height="14" fill="#fff" stroke="#111" stroke-width="1.2"/><path d="M {cx - 4},{cy + 30} h8 M {cx},{cy + 26} v8" stroke="#111" stroke-width="1.2"/>')
            out.append(text(cx, cy + (-8 if kind == "sub" else 7), lines, 11.5 if len(lines) > 3 else 12))
            continue
        if kind in GATEWAYS:
            out.append(f'<path d="M {cx},{cy - 25} L {cx + 25},{cy} L {cx},{cy + 25} L {cx - 25},{cy} z" fill="#fff" stroke="#111" stroke-width="1.6"/>')
            out.append(f'<path d="M {cx - 8},{cy - 8} L {cx + 8},{cy + 8} M {cx + 8},{cy - 8} L {cx - 8},{cy + 8}" stroke="#111" stroke-width="3.2"/>' if kind == "xor" else
                       f'<path d="M {cx - 11},{cy} h22 M {cx},{cy - 11} v22" stroke="#111" stroke-width="3.2"/>')
        elif kind == "store":
            out.append(f'<path d="M {bx + 4},{by + 9} v32 c0,9 42,9 42,0 v-32 c0,-9 -42,-9 -42,0 c0,9 42,9 42,0" fill="#fff" stroke="#111" stroke-width="1.4"/><path d="M {bx + 4},{by + 14} c0,9 42,9 42,0" fill="none" stroke="#111" stroke-width="1.2"/>')
        else:
            dash = ' stroke-dasharray="5,3"' if kind == "boundary" else ""
            out.append(f'<circle cx="{cx}" cy="{cy}" r="18" fill="#fff" stroke="#111" stroke-width="{4 if kind == "end" else 1.6}"{dash}/>')
            if kind in ("catch", "boundary"):
                out.append(f'<circle cx="{cx}" cy="{cy}" r="14" fill="none" stroke="#111" stroke-width="1.2"{dash}/>')
            sign = item.get("marker")
            if sign == "timer":
                out.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="#fff" stroke="#111" stroke-width="1.2"/><path d="M {cx},{cy - 6} v6 l4,3" stroke="#111" stroke-width="1.2" fill="none"/>')
            elif sign == "message":
                out.append(f'<rect x="{cx - 8}" y="{cy - 5.5}" width="16" height="11" fill="#fff" stroke="#111" stroke-width="1.1"/><path d="M {cx - 8},{cy - 5.5} l8,6 l8,-6" fill="none" stroke="#111" stroke-width="1.1"/>')
            elif sign == "conditional":
                out.append(f'<rect x="{cx - 7}" y="{cy - 9}" width="14" height="18" fill="#fff" stroke="#111" stroke-width="1.1"/><path d="M {cx - 4.5},{cy - 5} h9 M {cx - 4.5},{cy - 1.5} h9 M {cx - 4.5},{cy + 2} h9 M {cx - 4.5},{cy + 5.5} h9" stroke="#111"/>')
        if item["name"]:
            lines, lx, ly, anchor = outside_label(item)
            style = ' font-weight="500"' if family(kind) == "gateway" else ' font-style="italic"' if kind in ("boundary", "store") else ""
            out += [text(lx, ly + 14 * i, [line], 11.5 if kind in ("boundary", "store") else 12, anchor, style + halo) for i, line in enumerate(lines)]
    for f in (f for f in d.flows if f["label"]):
        fx, fy, anchor = flow_label(f)
        out.append(text(fx, fy, [f["label"]], 12, anchor, ' font-weight="500"' + halo))
    for m in d.messages:
        mx, my, anchor = message_label(d, m)
        out.append(text(mx, my, [m["label"]], 12, anchor, ' font-style="italic"' + halo))
    return "\n".join([*out, "</svg>", ""])


# ---------------------------------------------------------------- Process document

def describe(d):
    p, items = d.p, d.items
    merges = {n for n, i in items.items() if i["kind"] in GATEWAYS and len(d.outgoing(n)) == 1}
    order = sorted((i for n, i in items.items() if i["kind"] != "store" and n not in merges), key=lambda i: (i["col"], d.lanes.index(i["lane"]), i["row"], i["kind"] == "boundary"))
    index = {i["id"]: k for k, i in enumerate(order, 1)}

    def after(name):
        return after(d.outgoing(name)[0]["t"]) if name in merges else index[name]

    def activities(name, seen=()):
        """The next tasks behind gateways and waiting events."""
        found = []
        for flow in d.outgoing(name):
            target = flow["t"]
            if target in seen or items[target]["kind"] == "end":
                continue
            found += [target] if items[target]["kind"] in TASKS else activities(target, (*seen, target))
        return found

    def paths(name, seen=()):
        kind, out = items[name]["kind"], d.outgoing(name)
        if kind == "end":
            return 1
        if name in seen:
            return 0
        found = [paths(f["t"], (*seen, name)) for f in out]
        return max(found) if kind == "and" else sum(found)

    kinds = [i["kind"] for i in items.values()]
    handoffs = []
    for n, item in items.items():
        if item["kind"] in TASKS or item["kind"] in ("start", "boundary"):
            handoffs += [(item, items[t]) for t in dict.fromkeys(activities(n)) if items[t]["lane"] != item["lane"]]
    loops = [f for f in d.flows if items[f["t"]]["col"] <= items[f["s"]]["col"] and items[f["s"]]["kind"] != "boundary" and (items[f["t"]]["cx"] != items[f["s"]]["cx"])]
    waits = [i for i in items.values() if i["kind"] in ("catch", "receive")]
    decisions = [i for n, i in items.items() if i["kind"] == "xor" and n not in merges]
    count = lambda *names: sum(k in names for k in kinds)
    outcomes = [i["name"] for i in items.values() if i["kind"] == "end"]
    triggers = [i["name"] for i in items.values() if i["kind"] == "start"]
    file = p["file"]
    out = [f"# {p['code']}. {p['title']}", "", f"![Sơ đồ {p['title']}]({file}.svg)", "", f"Tệp BPMN 2.0 để mở và sửa: [{file}.bpmn]({file}.bpmn). Ảnh để chèn vào báo cáo: [{file}.png]({file}.png), [{file}.svg]({file}.svg).", "",
           "## Phiếu quy trình", "", "| Mục | Nội dung |", "|---|---|"]
    sheet = [("Mục đích", p["purpose"]), ("Bắt đầu khi", "; ".join(triggers)), ("Kết thúc khi", "; ".join(outcomes)), ("Người nhận kết quả", p["customer"]), ("Người chịu trách nhiệm", p["owner"]),
             ("Vai trò tham gia", ", ".join([*d.lanes, *d.pools])), ("Trong phạm vi", p["inside"]), ("Ngoài phạm vi", p["outside"]), ("Chỉ số theo dõi", p["indicators"]),
             ("Màn hình", p["screen"]), ("Mã nguồn", p["code_path"]), ("Phiên bản", VERSION)]
    out += [f"| {a} | {b} |" for a, b in sheet]
    out += ["", "## Các bước", "", "| # | Bước | Ai | Loại | Tiếp theo | Quy tắc, chứng từ |", "|---|---|---|---|---|---|"]
    for item in order:
        n = item["id"]
        flows = d.outgoing(n)
        following = ", ".join(f"{f['label']}: {after(f['t'])}" if f["label"] else str(after(f["t"])) for f in flows) or "–"
        kind = "Tách nhánh song song" if item["kind"] == "and" else "Quyết định" if item["kind"] == "xor" else KIND[item["kind"]]
        stores = "; ".join(f"{'ghi' if l['write'] else 'đọc'} {items[l['store']]['name']}" for l in d.links if l["task"] == n)
        note = ". ".join(x for x in (item.get("note", ""), f"Dữ liệu: {stores}" if stores else "") if x)
        out.append(f"| {index[n]} | {item['name'] or 'Tách nhánh'} | {item['lane']} | {kind} | {following} | {note} |")
    out += ["", "## Chạy thử với tình huống thật của bản demo", ""] + [f"{i}. {case}" for i, case in enumerate(p["cases"], 1)]
    out += ["", "## Phân tích", "", "| Chỉ số | Số lượng |", "|---|---|"]
    table = [("Hoạt động", count(*TASKS)), ("Do người làm", count("user", "manual")), ("Do hệ thống làm", count("service", "rule")), ("Gửi thông tin", count("send")), ("Quy trình con", count("sub")),
             ("Điểm quyết định", len(decisions)), ("Lần chuyển việc giữa các vai trò", len(handoffs)), ("Vòng làm lại", len(loops)), ("Điểm chờ", len(waits)), ("Trạng thái kết thúc", count("end")),
             ("Số đường đi từ đầu đến cuối (không tính vòng lặp)", sum(paths(n) for n, i in items.items() if i["kind"] in ("start", "boundary")))]
    out += [f"| {a} | {b} |" for a, b in table]
    out += ["", "**Chuyển việc giữa các vai trò**", ""] + ([f"- {a['lane']} → {b['lane']} (từ “{a['name']}” đến “{b['name']}”)" for a, b in handoffs] or ["- Không có."])
    out += ["", "**Vòng làm lại**", ""] + ([f"- “{items[f['s']]['name']}” quay lại “{order[after(f['t']) - 1]['name']}”" for f in loops] or ["- Không có."])
    out += ["", "**Điểm chờ**", ""] + ([f"- {i['name']}: {i.get('wait', '')}" for i in waits] or ["- Không có."])
    human = [i for i in decisions if not i["lane"].startswith("Hệ thống")]
    out += ["", "**Quyết định do người đưa ra**", ""] + ([f"- {i['name']} ({i['lane']})" for i in human] or ["- Không có. Mọi rẽ nhánh do hệ thống xác định theo quy tắc."])
    out += ["", "**Nhận xét**", ""] + [f"- {x}" for x in p["remarks"]]
    out += ["", "Thời gian mỗi bước chưa được đo ở doanh nghiệp thật nên tài liệu không đưa ra thời gian trung bình của quy trình."]
    out += ["", "## Giả định khi vẽ", ""] + [f"- {x}" for x in p["assumptions"]]
    return "\n".join([*out, ""])


def png(path, width, height):
    browser = next(filter(None, map(shutil.which, ("chromium-headless-shell", "chromium", "google-chrome", "chrome"))), None)
    if not browser:
        raise SystemExit("--png needs Chromium or Chrome on the PATH.")
    subprocess.run([browser, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--force-device-scale-factor={min(2, 3980 / max(width, height)):.3f}", f"--window-size={width:g},{height:g}",
                    f"--screenshot={path}.png", path.with_suffix(".svg").as_uri()], check=True, capture_output=True)


def main():
    bad = 0
    for process in PROCESSES:
        drawing = Drawing(process)
        for item in drawing.items.values():  # Sides of every shape with a line, to put the name on a free one.
            item["sides"] = set()
        for line in (*drawing.flows, *drawing.messages):
            for name, (x, y), at in ((line["s"], line["points"][0], 0), (line["t"], line["points"][-1], -1)):
                if item := drawing.items.get(name):
                    bx, by, bw, bh = item["box"]
                    item["sides"].add("top" if y == by else "bottom" if y == by + bh else "side")
        for problem in drawing.problems:
            print(f"{process['file']}: {problem}")
            bad += 1
        if "--check" not in sys.argv:
            OUT.mkdir(parents=True, exist_ok=True)
            for suffix, content in ((".bpmn", bpmn(drawing)), (".svg", svg(drawing)), (".md", describe(drawing))):
                (OUT / (process["file"] + suffix)).write_text(content, encoding="utf-8")
            if "--png" in sys.argv:
                png(OUT / process["file"], 80 + drawing.width, 40 + drawing.bottom)
        print(f"{process['file']}: {len(drawing.items)} elements, {len(drawing.flows)} flows, {drawing.width + 80:g} x {drawing.bottom + 40:g}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
