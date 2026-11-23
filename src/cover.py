from pprint import pprint

masks = {
    "INV": {
        "patterns": [[1, 0]],
        "input_size": 1,
        "area": 2,
        "delay": 1
    },
    "NAND2": {
        "patterns": [[1, 2, 0, 0]],
        "input_size": 2,
        "area": 3,
        "delay": 1
    },
    "AND2": {
        "patterns": [[2, 0, 0]],
        "input_size": 2,
        "area": 4,
        "delay": 2
    },
    "NOR2": {
        "patterns": [[2, 1, 0, 1, 0]],
        "input_size": 2,
        "area": 3,
        "delay": 2
    },
    "NAND3": {
        "patterns": [[1, 2, 2, 0, 0, 0], [1, 2, 0, 2, 0, 0]],
        "input_size": 3,
        "area": 4,
        "delay": 2
    },
    "AOI21": {
        "patterns": [[2, 1, 0, 1, 2, 0, 0], [2, 1, 2, 0, 0, 1, 0]],
        "input_size": 3,
        "area": 4,
        "delay": 2
    },
    "OAI21": {
        "patterns": [[1, 2, 1, 2, 1, 0, 1, 0, 0], [1, 2, 0, 1, 2, 1, 0, 1, 0]],
        "input_size": 3,
        "area": 4,
        "delay": 2
    },
    "XNOR2": {
        "patterns": [[2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0], [2, 1, 2, 1, 0, 0, 1, 2, 1, 0, 0], [2, 1, 2, 0, 1, 0, 1, 2, 0, 1, 0], [2, 1, 2, 1, 0, 0, 1, 2, 0, 1, 0]],
        "input_size": 4,
        "area": 8,
        "delay": 3
    },
    "XOR2": {
        "patterns": [[1, 2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0]],
        "input_size": 4,
        "area": 8,
        "delay": 3
    }
}

class AIG:
    def __init__(self, fileName):
        self.fileName = fileName
        self.root = None
        self.nodes = []
        self.inputs = []
        self.graph = {}
        self.parse()
        self.matches = self.match_graph()
        self.area, self.path = self.dp_area()
        self.write_area()
        

    def parse(self):
        with open(self.fileName, 'r') as file:
            data = file.read()
            for line in data.splitlines():
                if line.startswith('#'):
                    continue
                elif line.startswith('.inputs'):
                    self.inputs += line.split()[1:]
                    for i in self.inputs:
                        self.graph[i] = None
                elif line.startswith('.root'):
                    self.root = line.split()[1]
                elif line.startswith('.node'):
                    line_elements = line.split()
                    node = line_elements[1]
                    self.nodes.append(node)
                    self.graph[node] = line_elements[3:]


    def match(self, root, mask, mask_sequence):
        stack = [root]
        out = []

        for node in mask_sequence:
            if not stack:
                break
            current = stack.pop()
            children = self.graph[current]
            # print(f"{current} {node_types[node]} ({node}) {children}")

            if node == 0:
                out.append(current)
                # print(f"appended {current}")

            if children and len(children) != node:
                # print("continue")
                continue
            stack = stack + children if children else stack

        if masks[mask]["input_size"] == 4:
            if len(out) != 4:
                return None
            out = list(set(out))
            if len(out) != 2:
                return None
            return out[::-1]
        # print(out) if len(out) == masks[mask]["input_size"] else None
        return out[::-1] if len(out) == masks[mask]["input_size"] else None

    def match_graph(self):
        matches_dict = {key: [] for key in self.nodes}
        # print(self.graph)
        for name, children in self.graph.items():
            if children:    
                for mask, mask_info in masks.items():
                    for variant in mask_info["patterns"]:
                        # print(name, mask, variant)
                        match = self.match(name, mask, variant)
                        if match:
                            entry = (name, mask, match)
                            if entry not in matches_dict[name]:
                                matches_dict[name].append((mask, match))
        matches_dict = {k: matches_dict[k] for k in self.nodes if k in matches_dict}
        return matches_dict

    def dp_area(self):
        # pprint(self.matches)
        cost = {}
        cost_info = {}
        for i in self.inputs:
            cost[i] = 0
            cost_info[i] = ["", "", [], 0]
    
        for node in self.nodes:
            # print(f"node: {node}")
            cost_info[node] = ["NODE", "CELL", [], 9999999]
            for option in self.matches[node]:
                # print(f"option: {option}")
                cell_name = option[0]
                cell_inputs = option[1]
                # print(f"node {node}")
                # print(f"Cell name: {cell_name} - Cell inputs: {cell_inputs}")
                cell_area = masks[cell_name]["area"]
                # print(f"Cell area: {cell_area}")
                inputs_cost = 0
                for i in cell_inputs:
                    # print(f"{i}: {cost[i]}")
                    inputs_cost += cost_info[i][3]
                cell_cost = cell_area + inputs_cost
                if cost_info[node][3] > cell_cost:
                    cost_info[node] = [node, cell_name, cell_inputs, cell_cost]
            # print(f"Node cost is {cost[node]}")
        area = cost_info[self.root][3]
        # print(f"AREA {area}")
        path = []
        stack = [cost_info[self.root]]
        while stack:
            current = stack.pop()
            # print(current)
            for i in current[2]:
                # print(i)
                if cost_info[i][1]:
                    stack.append(cost_info[i]) 
            # current_formatted = f"{current[0]}: {current[1]}({", ".join(current[2])})"
            current_formatted = f"{current[1]} {current[0]}"
            path.append(current_formatted)
        path.sort()
        return area, path

    
    def write_area(self):
        output_file = self.fileName.split('/')[-1].split('.')[0] + "_area.out"
        output_file = "tests/my_tests/out/" + output_file
        with open(output_file, 'w') as file:
            file.write(f"AREA {self.area}\n")
            for line in self.path:
                file.write(f"{line}\n")

    


    def print_graph(self):
        stack = [self.root]
        while stack:
            current = stack.pop()
            children = self.graph[current]
            if children:
                if len(children) == 2:
                    print(f"{current} AND2 {children[0]} {children[1]}")
                    stack += children
                elif len(children) == 1:
                    print(f"{current} INV {children[0]}")
                    stack += children
            else:
                print(current)



if __name__ == "__main__":
    aig = AIG("tests/my_tests/test_area_2.txt")
    aig = AIG("tests/my_tests/test_area_2.txt")
