import sys
from pathlib import Path
from src.cover import AIG

def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: run.py <map|delay|draw> <input-file>")

    command = sys.argv[1]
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