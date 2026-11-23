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
        area = aig.area
        path = aig.path
        
        print(f"AREA {area}")
        
        for pair in path:
            print(pair[0], pair[1])

    elif command == "delay":
        delay = calculate_delay(input_file)
        area = calculate_area(input_file)
        mappings = calculate_mappings(input_file)

        print(f"DELAY {delay}")
        print(f"AREA {area}")
        for cell_name, root_name in sorted(mappings):
            print(cell_name, root_name)

if __name__ == "__main__":
    main()