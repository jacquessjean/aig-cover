from pprint import pprint
import itertools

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
        self.arrival_times = {}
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
                    self.arrival_times = dict.fromkeys(self.inputs, 0)
                    for i in self.inputs:
                        self.graph[i] = None
                elif line.startswith('.root'):
                    self.root = line.split()[1]
                elif line.startswith('.node'):
                    line_elements = line.split()
                    node = line_elements[1]
                    self.nodes.append(node)
                    self.graph[node] = line_elements[3:]
                elif line.startswith('.arrival'):
                    line_elements = line.split()
                    node = line_elements[1]
                    delay = line_elements[2]
                    self.arrival_times[node] = int(delay)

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
        matches_dict = {key: [] for key in self.inputs + self.nodes}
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
        matches_dict = {k: matches_dict[k] for k in (self.nodes + self.inputs) if k in matches_dict}
        return matches_dict

    def dp_area(self):
        cost = {}
        cost_info = {}
        for i in self.inputs:
            cost[i] = 0
            cost_info[i] = ["", [], 0]
    
        for node in self.nodes: # Iterate over all nodes
            cost_info[node] = ["CELL", [], 9999999]
            for option in self.matches[node]: # Check every match that has this node as its root
                cell_name = option[0]
                cell_inputs = option[1]
                cell_area = masks[cell_name]["area"]
                inputs_cost = 0
                for i in cell_inputs: # Accumulate the inputs cost
                    inputs_cost += cost_info[i][2]
                cell_cost = cell_area + inputs_cost
                if cost_info[node][2] > cell_cost: # If this cell has a smaller area than the stored option, keep this option
                    cost_info[node] = [cell_name, cell_inputs, cell_cost]
        area = cost_info[self.root][2]
        path = []
        stack = [self.root]
        while stack: # Backtrack to get the full path
            current_node = stack.pop()
            current = cost_info[current_node]
            for i in current[1]:
                if cost_info[i][0]:
                    stack.append(i) 
            current_formatted = [current[0], current_node]
            path.append(current_formatted)
        path.sort()
        return area, path

    # def dp_delay(self):
    #     # pprint(self.matches)
    #     cost_info = {}
    #     for i in self.inputs:
    #         cost_info[i] = [["", [], 0, self.arrival_times[i]]]

    #     for node in self.nodes:
    #         for option in self.matches[node]:
    #             print(f"option: {option}")
    
    #     for node in self.nodes:
    #         print(f"node: {node}")
    #         cost_info[node] = []
    #         # print(self.matches[node])
    #         pprint(cost_info)
    #         for option in self.matches[node]:
    #             print(f"option: {option}")
    #             cell_name = option[0]
    #             cell_inputs = option[1]
    #             cell_area = masks[cell_name]["area"]
    #             cell_delay = masks[cell_name]["delay"]
    #             # print(f"Cell area: {cell_area}")
    #             inputs_area_cost = 0
    #             input_delay_costs = []
    #             print("CELL INPUTS", cell_inputs)

    #             # For each input, get all options and find the one with the lowest delay, then get the maximum of them which is the critical path
    #             for _input in cell_inputs: 
    #                 temp_delay = 9999999
    #                 print("COST INFO IN ", cost_info[_input])
    #                 for cell_input_option in cost_info[_input]:
    #                     # print("CELL IN OPTION ", cell_input_option)
    #                     temp_delay = (min(temp_delay, cell_input_option[3]))
    #                 input_delay_costs.append(temp_delay)

    #             print("INPUT COSTS", input_delay_costs)
    #             critical_path = max(input_delay_costs)
    #             print("CRIT PATH", critical_path)

    #             # For each input, find the option with the smallest area while having an arrival time less than or equal to the critical path
    #             input_cost_infos = []
    #             # print(f"CELL INPUTS: {cell_inputs}")
    #             for _input in cell_inputs:
    #                 print(f"INPUT: {_input}")
    #                 temp_cost_info = cost_info[_input][0]
    #                 for cell_input_option in cost_info[_input]:
    #                     # print(f"CELL INPUT OPTION: {cell_input_option}")
    #                     if cell_input_option[3] <= critical_path and cell_input_option[2] <= temp_cost_info[2]:
    #                         print(f"Choosing {cell_input_option}")
    #                         temp_cost_info = cell_input_option
    #                 input_cost_infos.append(temp_cost_info)

    #             print("INPUT COST INFOS")
    #             pprint(input_cost_infos)
    #             for i in input_cost_infos:
    #                 inputs_area_cost += i[2]
                    
    #             cell_area_cost = cell_area + inputs_area_cost
    #             cell_delay_cost = cell_delay + critical_path
    #             # print(f"Choosing between {cost_info[node][3]} () and {cell_delay_cost} for node {node}")
                

    #             for entry in cost_info[node]:
    #                 print("AAAAA", entry)
    #                 found = False
    #                 if entry[3] == cell_delay_cost:
    #                     found = True
    #                     if entry[2] > cell_area_cost:
    #                         cost_info[node].remove(entry)
    #                         cost_info[node].append([cell_name, cell_inputs, int(cell_area_cost), int(cell_delay_cost)])
    #                         print(f"{cell_name} with area {cell_area_cost} and delay {cell_delay_cost} for node {node}")
    #                         print(f"Replaced {entry[0]} with {cell_name} for node {node} due to lower area cost ({cell_area_cost} < {entry[2]})")
    #                     else:
    #                         print(f"Kept {entry[0]} for node {node} due to lower area cost ({entry[2]} < {cell_area_cost})")
    #                 if not found:
    #                     cost_info[node].append([cell_name, cell_inputs, int(cell_area_cost), int(cell_delay_cost)])
    #                     print(f"Added {cell_name} with area {cell_area_cost} and delay {cell_delay_cost} for node {node}")
    #             # cost_info[node].append([cell_name, cell_inputs, int(cell_area_cost), int(cell_delay_cost)])
    #             # print(f"Added {cell_name} with area {cell_area_cost} and delay {cell_delay_cost} for node {node}")
                

    #         # print(f"Node cost is {cost[node]}")
    #     pprint(cost_info)
    #     area = cost_info[self.root][2]
    #     delay = cost_info[self.root][3]
    #     # print(f"AREA {area}")
    #     path = []
    #     stack = [self.root]
    #     while stack:
    #         current_node = stack.pop()
    #         current = cost_info[current_node]
    #         # print(current)
    #         for i in current[1]:
    #             # print(i)
    #             if cost_info[i][0]:
    #                 stack.append(i) 
    #         current_formatted = [current[0], current_node]
    #         path.append(current_formatted)
    #     path.sort()
    #     return delay, area, path

    def _combine_input_metadata(self, input_metadata):
        permutations = list(itertools.product(*input_metadata))
        actual_metadata = []
        for p in permutations:
            area = 0
            delay = 0
            for i in p:
                area += i[0]
                delay = max(delay, i[1])
            actual_metadata.append((area, delay))
        # print("HELPER FN")
        # print(input_metadata)
        # print(actual_metadata)
        return actual_metadata


    def dp_delay(self):
        print("MATCHES")
        pprint(self.matches)
        cost_info = {}
        for i in self.inputs:
            cost_info[i] = [["", [], 0, self.arrival_times[i]]]

        # for node in self.nodes:
        #     for option in self.matches[node]:
        #         print(f"option: {option}")
    
        for node in self.nodes:
            print(f"node: {node}")
            cost_info[node] = []
            # print(self.matches[node])
            for option in self.matches[node]:
                # ('AND2', ['s1', 's2'])
                pprint(cost_info)
                print(f"option: {option}")
                cell_name = option[0]
                cell_inputs = option[1]
                cell_area = masks[cell_name]["area"]
                cell_delay = masks[cell_name]["delay"]

                input_metadata = []
                for i in option[1]:
                    # print("i", i)
                    temp_metadata = []
                    for i_option in cost_info[i]:
                        # print(i_option)
                        temp_metadata.append((i_option[2], i_option[3]))

                    input_metadata.append(temp_metadata)

                actual_metadata = self._combine_input_metadata(input_metadata)
                # [(area1, delay1), (area2, delay2), ...]
                critical_path = 9999999999
                critical_path_area = 0
                for i in actual_metadata:
                    if i[1] <= critical_path:
                        critical_path_area, critical_path = i

                # print(critical_path)
                input_options = []
                for o in actual_metadata:
                    if o[1] <= critical_path:
                        input_options.append(o)
                    elif o[0] < critical_path_area:
                        input_options.append(o)
                        # print(f"{o} is slower but smaller than {(critical_path_area, critical_path)}")

                # print("COST INFO UPDATE")
                # print(input_options)
                for i in input_options:
                    print(i)
                    cost_info[node].append([cell_name, cell_inputs, cell_area + i[0], cell_delay + i[1]])
                    print(f"Added permutation {[cell_name, cell_inputs, cell_area + i[0], cell_delay + i[1]]}")


        #         # Clean cost_info 
                

        # print("BACKTRACK")
        # pprint(cost_info)
        # root = cost_info[self.root][0]
        # for opt in cost_info[self.root]:
        #     if opt[3] < root[3]:
        #         root = opt

        # area = root[2]
        # delay = root[3]
        # print(f"AREA {area}")
        # print(f"DELAY {delay}")
        # # path = []
        # # stack = [root]
        # # while stack:
        # #     current_node = stack.pop()
        # #     print(current_node)
        # #     current = cost_info[current_node]
        # #     print(current)
        # #     for i in current[1]:
        # #         print(i)
        # #         if cost_info[i][0]:
        # #             stack.append(i) 
        # #     current_formatted = [current[0], current_node]
        # #     path.append(current_formatted)
        # # path.sort()
        # # return delay, area, path

    
    def write_area(self):
        output_file = self.fileName.split('/')[-1].split('.')[0] + "_area.out"
        output_file = "tests/my_tests/out/" + output_file
        with open(output_file, 'w') as file:
            file.write(f"AREA {self.area}\n")
            for line in self.path:
                file.write(f"{line[0]} {line[1]}\n")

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
    aig = AIG("tests/my_tests/test_delay_2.txt")
    aig.dp_delay()
