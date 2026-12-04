import sys
from pathlib import Path
from src.cover import AIG

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: run.py <map|delay|draw> <input-file> [mapping-file]")

    command = sys.argv[1]

    if command == "draw":
        if len(sys.argv) != 4:
            raise SystemExit("usage: run.py draw <input-file> <mapping-file>")
        from src.draw import draw
        sys.stdout.write(draw(sys.argv[2], sys.argv[3]))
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