import sys
from pathlib import Path
from src.cover import AIG

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: run.py <map|delay|draw> <input-file> [map|delay|mapping-file]")

    command = sys.argv[1]

    if command == "draw":
        if len(sys.argv) != 4:
            raise SystemExit("usage: run.py draw <input-file> <map|delay|mapping-file>")
        from src.draw import draw
        inp, arg = sys.argv[2], sys.argv[3]
        if arg in ("map", "area", "delay"):
            # Solve and draw in one step; save to figures/<design>_<mode>.svg.
            mode = "delay" if arg == "delay" else "map"
            out = Path("figures") / f"{Path(inp).stem}_{'delay' if mode == 'delay' else 'area'}.svg"
            out.parent.mkdir(exist_ok=True)
            out.write_text(draw(inp, mode=mode), encoding="utf-8")
            print(f"wrote {out}")
        else:
            # Grader form: draw the given mapping file, SVG on stdout.
            sys.stdout.write(draw(inp, arg))
        return

    input_file = sys.argv[2]

    aig = AIG(input_file)

    if command == "map":
        area, path = aig.area_mode
        
        print(f"AREA {area}")
        
        for pair in path:
            print(pair[0], pair[1])

    elif command == "delay":
        area, path, delay = aig.delay_mode

        print(f"DELAY {delay}")
        print(f"AREA {area}")
        for pair in path:
            print(pair[0], pair[1])

if __name__ == "__main__":
    main()