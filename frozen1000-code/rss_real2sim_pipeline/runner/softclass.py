"""Classify the old packager's rigid_fallback objects into genuinely deformable vs rigid-in-reality (2026-11-06 fix)."""
import re

# genuinely soft materials (paper, tissue, cloth, film, bags, string, elastic bands, foam pads, silicone sheets/molds)
SOFT = re.compile(
    r"tissue|towel|rag|cloth|glove|sheet|liner|sack|bag|pouch|wrapper|wrap_|_wrap|film|tape|label|"
    r"(^|_)tags?(_|$)|tag_|_tag|string|_str$|strings|rope|cord|cable|wires|ribbon|hose|tube|band|"
    r"paper|newspaper|manual|instruction|card(?!board)|ream|mat(_|$)|mousepad|insole|foam(?!_ball)|sponge|"
    r"strip|silicone|mold|molds|dome|tray_top|tray_bottom|finished_tray_stack|trash_white_waste|surface_sheet|"
    r"sack_surface|tray_liner|bin_1_liner|loose_string_fasteners|strung_hangtags|tag_pile|tag_stack|tag_batch")
# hard things, checked first (overrides SOFT): tools, housings, boxes, bins, containers, metal, machines
RIGID = re.compile(
    r"housing|sprue|pliers|cutter|knife|bin$|bin_\d|parts_bin|_box|box_|^box|cardboard|case|bottle|cup|pitcher|"
    r"metal|gear|shaft|camshaft|bearing|flange|rod_|strainer|pan_|caster|wheel|broom|bristle|printer|press|"
    r"refrigerator|cooler|scanner|jigsaw|tongs|hex_key|caliper|stamp|pcb|module(?!.*wires)|battery|trainer|"
    r"massage|attachment|lid|cap$|cap_|handle|spout|cylinder(?!_assembly_hose)|endpiece|clasp|pin_bundle|pencil|"
    r"sunglasses|ring_\d|rings|clear_box|plastic_part|plastic_tray|blister|organizer|completed_stack|worktable|"
    r"wooden_tray$|basket|bread|pastry|packaged_pile|refill_pack|electronic|roller|watch|disc|lower_left_stack|"
    r"chuck|red_bin|blue_bin|module_tray|display_module")
SOFT_DESC = re.compile(r"\b(sheet|sack|cloth|towel|tissue|paper|bag|film|foam|rag|string|cable)\b", re.I)


def classify(name, desc=""):
    n = name.lower()
    if re.search(r"wires_comp|_str$|string|strings_comp|band_comp|cylinder_assembly_hose|led_module.*wires", n):
        return "soft"
    if re.search(r"(_foam$|_liner$|_newspaper$|_tissue$|^wrapped_)", n) or re.search(r"silicone", desc or "", re.I):
        return "soft"
    if n in ("work_surface",):
        return "soft" if SOFT_DESC.search(desc or "") else "rigid"
    if RIGID.search(n):
        return "rigid"
    if SOFT.search(n):
        return "soft"
    if desc and SOFT_DESC.search(desc) and not re.search(r"\b(plastic housing|metal|box|bin|case)\b", desc, re.I):
        return "soft"
    return "rigid"
