from pprint import pprint

masks = {
    "INV": [[1, 0]], # INV(a)
    "NAND2": [[1, 2, 0, 0]], # INV(AND(a,b))
    "AND2": [[2, 0, 0]], # AND(a,b)
    "NOR2": [[2, 1, 0, 1, 0]], # AND(INV(a), INV(b))
    "NAND3": [[1, 2, 2, 0, 0, 0], [1, 2, 0, 2, 0, 0]], # INV(AND(AND(a,b), c)) or INV(AND(c, AND(a,b)))
    "AOI21": [[2, 1, 0, 1, 2, 0, 0], [2, 1, 2, 0, 0, 1, 0]], # AND(INV(a), INV(AND(b,c))) or AND(INV(AND(b,c)), INV(a))
    "OAI21": [[1, 2, 1, 2, 1, 0, 1, 0, 0], [1, 2, 0, 1, 2, 1, 0, 1, 0]], # INV(AND(INV(AND(INV(a), INV(b))), c)) or INV(AND(c, INV(AND(INV(a), INV(b)))))
    "XNOR2": [[2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0], [2, 1, 2, 1, 0, 0, 1, 2, 1, 0, 0], [2, 1, 2, 0, 1, 0, 1, 2, 0, 1, 0], [2, 1, 2, 1, 0, 0, 1, 2, 0, 1, 0]], # AND(INV(AND(a, INV(b))), INV(AND(INV(a), b)))
    "XOR2": [[1, 2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0]] # INV(AND(INV(AND(a, INV(b))), INV(AND(INV(a), b))))
}

input_sizes = {
    "INV": 1,
    "NAND2": 2,
    "AND2": 2,
    "NOR2": 2,
    "NAND3": 3,
    "AOI21": 3,
    "OAI21": 3,
    "XNOR2": 4,
    "XOR2": 4
}

class AIG:
    def __init__(self, fileName):
        self.fileName = fileName
        self.root = None
        self.nodes = []
        self.inputs = []
        self.graph = {}
        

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
        node_types = {
            0: "PI",
            1: "INV",
            2: "AND2"
        }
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

        if input_sizes[mask] == 4:
            if len(out) != 4:
                return None
            out = list(set(out))
            if len(out) != 2:
                return None
            return out[::-1]
        # print(out) if len(out) == input_sizes[mask] else None
        return out[::-1] if len(out) == input_sizes[mask] else None

    def match_graph(self):
        matches = []
        # print(self.graph)
        for name, children in self.graph.items():
            if children:    
                for mask, sequences in masks.items():
                    for variant in sequences:
                        # print(name, mask, variant)
                        match = self.match(name, mask, variant)
                        if match:
                            entry = (name, mask, match)
                            if entry not in matches:
                                matches.append((name, mask, match))
        return matches

    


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
    aig = AIG("tests/cover/visible/test_match_2.txt")
    aig.parse()
    #aig.print_graph()
    matches = aig.match_graph()
    pprint(matches)
    