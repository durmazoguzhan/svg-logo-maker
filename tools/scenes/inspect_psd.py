#!/usr/bin/env python3
"""Maintainer tool: print a mockup PSD's layer tree with what mockup.py needs to place a design.

For every smart object it prints the transform box (the four corners of the placed design on the canvas), the
smart object's own canvas size, its blend mode and whether it has a mask; it also marks the layers mockup.py would
pick as design surfaces and the layers it hides ("Delete this layer" and similar). Use it when adding a
mockups-design.com item to assets/scenes/psd-items.json and the default choice is wrong.

It does not render (that takes 10-20 s a file; mockup.py --psd does it) and never writes the PSD.
Needs psd-tools.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "svg-logo-maker" / "scripts"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("psd")
    a = ap.parse_args()
    from psd_tools import PSDImage
    import mockup
    psd = PSDImage.open(a.psd)
    print("canvas", psd.size)
    picked = {id(l) for l in mockup.find_design_layers(psd)}

    def walk(layer, depth=0):
        extra = ""
        if layer.kind == "smartobject":
            so = layer.smart_object
            try:
                tb = [round(v, 1) for v in so.transform_box]
                b = so.warp.get(b"bounds", {}) if so.warp else {}
                extra = (f" tbox={tb} canvas={int(b.get(b'Rght', 0))}x{int(b.get(b'Btom', 0))}"
                         f" blend={layer.blend_mode.name} mask={layer.has_mask()}")
            except Exception as e:  # odd smart objects should not stop the listing
                extra = f" ERR {e!r}"
        mark = " <== design" if id(layer) in picked else (" (hidden by mockup.py)"
                                                         if mockup.HIDE_NAMES.search(layer.name) else "")
        print("  " * depth + f"{layer.kind:12} {layer.name!r} vis={layer.visible} bbox={layer.bbox}{extra}{mark}")
        if layer.is_group():
            for c in layer:
                walk(c, depth + 1)

    for layer in psd:
        walk(layer)


if __name__ == "__main__":
    main()
