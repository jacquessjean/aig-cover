from pprint import pprint

masks = {
    "INV": [[1, 0]], # INV(a)
    "NAND2": [[1, 2, 0, 0]], # INV(AND(a,b))
    "AND": [[2, 0, 0]], # AND(a,b)
    "NOR2": [[2, 1, 0, 1, 0]], # AND(INV(a), INV(b))
    "NAND3": [[1, 2, 2, 0, 0, 0], [1, 2, 0, 2, 0, 0]], # INV(AND(AND(a,b), c)) or INV(AND(c, AND(a,b)))
    "AOI21": [[2, 1, 0, 1, 2, 0, 0], [2, 1, 2, 0, 0, 1, 0]], # AND(INV(a), INV(AND(b,c))) or AND(INV(AND(b,c)), INV(a))
    "OAI21": [[1, 2, 1, 2, 1, 0, 1, 0, 0], [1, 2, 0, 1, 2, 1, 0, 1, 0]], # INV(AND(INV(AND(INV(a), INV(b))), c)) or INV(AND(c, INV(AND(INV(a), INV(b)))))
    "XNOR2": [[2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0]], # AND(INV(AND(a, INV(b))), INV(AND(INV(a), b)))
    "XOR2": [[1, 2, 1, 2, 0, 1, 0, 1, 2, 1, 0, 0]] # INV(AND(INV(AND(a, INV(b))), INV(AND(INV(a), b))))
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
                else:
                    line_elements = line.split()
                    node = line_elements[1]
                    self.nodes.append(node)
                    self.graph[node] = line_elements[3:]


    def match(self, root, mask):
        node_types = {
            0: "PI",
            1: "INV",
            2: "AND2"
        }
        mask_sequences = masks[mask]
        stack = [root]
        out = set()
        """[2, 1, 0, 1, 2, 0, 0]"""
        for sequence in mask_sequences:
            print("OPTION ", sequence)
            for node in sequence:
                if not stack:
                    break
                current = stack.pop()
                children = self.graph[current]
                print(f"{current} {node_types[node]} ({node}) {children}")

                if children and len(children) != node:
                    print(children, node)
                    stack = [root]
                    out = set()
                    print("break", out)
                    break
                if node == 0:
                    out.add(current)
                stack = stack + children if children else stack
            print(out)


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
    # print("AOI21")
    # aig = AIG("aoi21.txt")
    # aig.parse()
    # # aig.print_graph()
    # aig.match(aig.root, "AOI21")

    # print("NAND2")
    # aig = AIG("nand2.txt")
    # aig.parse()
    # aig.print_graph()
    # aig.match(aig.root, "NAND2")

    # print("NOR2")
    # aig = AIG("nor2.txt")
    # aig.parse()
    # # aig.print_graph()
    # aig.match(aig.root, "NOR2")

    # print("XOR2")
    # aig = AIG("xor2.txt")
    # aig.parse()
    # # aig.print_graph()
    # aig.match(aig.root, "XOR2")

    print("XNOR2")
    aig = AIG("notxor.txt")
    aig.parse()
    aig.print_graph()
    aig.match(aig.root, "XNOR2")    
    