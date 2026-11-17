"""Read-only BOM snapshot adapter. Not an API; callers must enforce access controls."""
import frappe

from led_planning.engine.explosion import PlanningError


def snapshot_boms(root_items, bom_overrides=None, company=None):
    """Snapshot explicit BOM links, resolving root defaults and leaf items.

    Fail closed for unsupported loss, suppressed explosion, non-stock output UOM,
    or different BOM choices for the same item. No stock is read or mutated.
    """
    result = {}
    selected = {}
    visiting = set()

    def visit(item, bom_name=None):
        if item in visiting:
            raise PlanningError(f"BOM cycle involving {item}")
        if item in selected:
            if selected[item] != bom_name:
                raise PlanningError(f"Conflicting BOM selections for {item}")
            return
        selected[item] = bom_name
        if not bom_name:
            result[item] = None
            return
        visiting.add(item)
        bom = frappe.get_doc("BOM", bom_name)
        if bom.item != item or bom.docstatus != 1 or not bom.is_active:
            raise PlanningError(f"BOM {bom_name} is not active, submitted, and for {item}")
        if company and bom.company != company:
            raise PlanningError(f"BOM {bom_name} belongs to a different company")
        stock_uom = frappe.db.get_value("Item", item, "stock_uom")
        if bom.uom != stock_uom:
            raise PlanningError(f"BOM {bom_name} output UOM differs from stock UOM")
        if bom.process_loss_percentage:
            raise PlanningError(f"BOM {bom_name} has unsupported process loss")
        components = []
        for line in bom.items:
            if line.do_not_explode:
                raise PlanningError(f"BOM {bom_name} has unsupported do-not-explode component")
            if line.get("process_loss_per"):
                raise PlanningError(f"BOM {bom_name} has unsupported component process loss")
            components.append({"item": line.item_code, "stock_qty": str(line.stock_qty)})
            visit(line.item_code, line.bom_no or None)
        result[item] = {"name": bom.name, "output_qty": str(bom.quantity), "components": components}
        visiting.remove(item)

    bom_overrides = bom_overrides or {}
    if not isinstance(bom_overrides, dict) or any(item not in root_items or not isinstance(name, str) or not name for item, name in bom_overrides.items()):
        raise PlanningError("BOM overrides must map demand items to BOM names")
    for item in root_items:
        default = bom_overrides.get(item) or frappe.db.get_value("Item", item, "default_bom")
        if not default:
            raise PlanningError(f"No default BOM for demand item {item}")
        visit(item, default)
    return result


def demo_snapshot():
    """Read-only LED fixture demonstration, using hypothetical available stock."""
    from led_planning.engine.explosion import run

    demands = [{"id": "9W", "item": "LED-DOWNLIGHT-9W", "qty": 10, "date": "2026-11-10", "priority": 1},
               {"id": "12W", "item": "LED-DOWNLIGHT-12W", "qty": 5, "date": "2026-11-10", "priority": 2}]
    snapshot = {"demands": demands, "available_stock": {"DRIVER-ASSEMBLY-STANDARD": 6, "LED-MODULE-STANDARD": 4},
                "boms": snapshot_boms([d["item"] for d in demands])}
    return {"snapshot": snapshot, "result": run(snapshot)}
