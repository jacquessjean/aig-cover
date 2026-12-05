from pprint import pprint
import itertools
import os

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
        "patterns": [[2, 1, 2, 3, 1, 4, 1, 2, 1, 3, 4], [2, 1, 2, 1, 3, 4, 1, 2, 1, 4, 3], [2, 1, 2, 3, 1, 4, 1, 2, 4, 1, 3], [2, 1, 2, 1, 3, 4, 1, 2, 3, 1, 4]],
        "input_size": 4,
        "area": 8,
        "delay": 3
    },
    "XOR2": {
        "patterns": [[1, 2, 1, 2, 3, 1, 4, 1, 2, 1, 3, 4], [1, 2, 1, 2, 1, 3, 4, 1, 2, 1, 4, 3], [1, 2, 1, 2, 3, 1, 4, 1, 2, 4, 1, 3], [1, 2, 1, 2, 1, 3, 4, 1, 2, 3, 1, 4]],
        "input_size": 4,
        "area": 8,
        "delay": 3
    }
}

class AIG:
    def __init__(self, fileName):
        """
        Builds the subject tree from a file and runs the whole flow: parse, match,
        area-mode DP and timing-mode Pareto DP.
        Inputs:
           - fileName: path of the input tree file (.inputs, .arrival, .node, .root lines)
        Outputs:
           - none returned; fills self.root, self.inputs, self.nodes, self.graph,
             self.arrival_times, self.matches, self.area_mode (area, path) and
             self.delay_mode (area, path, delay)
        """
        self.fileName = fileName
        self.root = None
        self.nodes = []
        self.inputs = []
        self.graph = {}
        self.arrival_times = {}
        self.parse()
        self.matches = self.match_graph()
        self.area_mode = self.dp_area()
        self.delay_mode = self.dp_delay()

    def _dfs(self):
        """
        Orders the internal nodes in post-order (every node after all of its children),
        so the DPs can visit a node only once its inputs are computed.
        Inputs:
           - self.graph: node -> list of children (None for a primary input)
           - self.root: the root node
        Outputs:
           - self.nodes: list of internal (AND2/INV) nodes in post-order, primary inputs excluded
        """
        nodes_in_order = []
        graph_traversal = self.graph.copy()
        stack = [self.root]
        while len(stack) > 0:
            temp = stack[-1]
            children = graph_traversal[temp]
            if children:
                stack += children
                graph_traversal[temp] = []
            else:
                if temp not in nodes_in_order and temp not in self.inputs:
                    nodes_in_order.append(temp)
                s = stack.pop()

        self.nodes = nodes_in_order


    def parse(self):
        """
        Reads the input file line by line (ignoring # comments) and builds the tree,
        then computes the post-order of the nodes.
        Inputs:
           - self.fileName: the file to read
        Outputs:
           - self.inputs: primary input names
           - self.arrival_times: input -> arrival time (0 unless given by .arrival)
           - self.graph: node -> list of children; primary inputs map to None
           - self.root: the root node
           - self.nodes: post-order of the internal nodes (from _dfs)
        """
        with open(self.fileName, 'r') as file:
            data = file.read()
            for line in data.splitlines():
                line = line.strip()
                if line.startswith('#'):
                    continue
                line = line.split('#')[0]
                if line.startswith('.inputs'):
                    self.inputs += line.split()[1:]
                    self.arrival_times = dict.fromkeys(self.inputs, 0)
                    for i in self.inputs:
                        self.graph[i] = None
                elif line.startswith('.root'):
                    self.root = line.split()[1]
                elif line.startswith('.node'):
                    line_elements = line.split()
                    node = line_elements[1]
                    self.graph[node] = line_elements[3:]
                elif line.startswith('.arrival'):
                    line_elements = line.split()
                    node = line_elements[1]
                    delay = line_elements[2]
                    self.arrival_times[node] = int(delay)
        self._dfs()

    def match(self, root, mask, mask_sequence):
        """
        Tries to place one pattern of a cell with its top at a given node. The pattern is
        walked in pre-order together with the tree, using a stack (so each AND2's last
        child is visited first): 2 = AND2 node, 1 = INV node, 0 = a cell input pin,
        3 and 4 = XOR2/XNOR2 pins that appear twice and must be the same signal.
        Inputs:
           - root: the subject node where the pattern's top is placed
           - mask: the cell name (key of masks)
           - mask_sequence: one pattern of that cell, as a list of child counts
        Outputs:
           - the list of subject nodes connected to the cell's input pins, if the pattern
             matches with the right number of pins (for XOR2/XNOR2: both copies of pin 3
             are one node, both copies of pin 4 are one node, at most 2 distinct inputs)
           - None if the pattern does not match
        """
        stack = [root]
        out = []

        threes = []
        fours = []

        for node in mask_sequence:
            if not stack:
                break
            current = stack.pop()
            children = self.graph[current]

            if node == 0:
                out.append(current)
            
            if node == 3:
                out.append(current)
                threes.append(current)

            if node == 4:
                out.append(current)
                fours.append(current)

            if children and len(children) != node:
                continue
            stack = stack + children if children else stack

        if masks[mask]["input_size"] == 4:
            if len(out) != 4:
                return None
            if len(set(threes)) > 1 or len(set(fours)) > 1:
                return None
            out = list(set(out))
            if len(out) > 2:
                return None
            return out[::-1]
        return out[::-1] if len(out) == masks[mask]["input_size"] else None

    def match_graph(self):
        """
        Finds every cell that can be placed at every node, trying all pattern variants of
        all cells (so both input orders are covered).
        Inputs:
           - self.graph, self.nodes, self.inputs
           - masks: the cell library (patterns, input count, area, delay)
        Outputs:
           - dict node -> list of (cell name, list of input nodes), one entry per matching
             pattern; primary inputs map to an empty list
        """
        matches_dict = {key: [] for key in self.inputs + self.nodes}
        for name, children in self.graph.items():
            if children:    
                for mask, mask_info in masks.items():
                    for variant in mask_info["patterns"]:
                        match = self.match(name, mask, variant)
                        if match:
                            entry = (name, mask, match)
                            if entry not in matches_dict[name]:
                                matches_dict[name].append((mask, match))
        matches_dict = {k: matches_dict[k] for k in (self.nodes + self.inputs) if k in matches_dict}
        return matches_dict

    def dp_area(self):
        """
        Area mode: dynamic programming over the nodes in post-order. Each node keeps one
        best option: the match with the smallest cell area plus the best areas of its
        inputs, ties broken by the smaller signature. Then backtracks from the root to
        list the chosen cells.
        Inputs:
           - self.nodes (post-order), self.matches, self.inputs, self.root
        Outputs:
           - area: total area of the minimum-area cover
           - path: sorted list of [cell name, node] pairs, one per cell in the cover
        """
        cost = {}
        cost_info = {}
        for i in self.inputs:
            cost[i] = 0
            cost_info[i] = ["", [], 0, ""]

        def _signature(tuple):
            """
            Builds the signature used to break area ties: the cell name followed by the
            sorted signatures of the cells feeding it, e.g. NAND2(INV(),NOR2()).
            Inputs:
               - tuple: an option [cell name, input nodes, area, signature]
            Outputs:
               - the signature string; inputs that are primary inputs add nothing
            """
            string = tuple[0] + "("
            inputs_strings = []
            for i in tuple[1]:
                if cost_info[i][0]:
                    inputs_strings.append(cost_info[i][3])
            inputs_strings.sort()
            inputs_strings = ",".join(inputs_strings)
            string += inputs_strings + ")"
            return string
    
        for node in self.nodes: # Iterate over all nodes
            cost_info[node] = ["CELL", [], 9999999, ""]
            for option in self.matches[node]: # Check every match that has this node as its root
                cell_name = option[0]
                cell_inputs = option[1]
                cell_area = masks[cell_name]["area"]
                inputs_cost = 0
                for i in cell_inputs: # Accumulate the inputs cost
                    inputs_cost += cost_info[i][2]
                cell_cost = cell_area + inputs_cost
                candidate = [cell_name, cell_inputs, cell_cost, ""]
                cost_info_signature = _signature(cost_info[node])
                cell_signature = _signature(candidate)
                if cost_info[node][2] == cell_cost and cost_info_signature > cell_signature:
                    cost_info[node] = [cell_name, cell_inputs, cell_cost, cell_signature]  
                elif cost_info[node][2] > cell_cost: # If this cell has a smaller area than the stored option, keep this option
                    cost_info[node] = [cell_name, cell_inputs, cell_cost, cell_signature]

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

    def _combine_input_metadata(self, cell_name, input_metadata):
        """
        Combines the options of a cell's inputs without trying every combination. Every
        arrival time d found among the inputs' options is used as a time budget: each input
        takes its smallest-area option that arrives by d (ties: smaller signature). A budget
        is skipped if some input has no option that early.
        Inputs:
           - cell_name: the cell placed at the node (used in the signature)
           - input_metadata: one list per cell input, of that input's options as
             (area, arrival, signature)
        Outputs:
           - list of (area, arrival, signature), one per usable budget d: the summed area of
             the chosen input options, d (the latest input arrival, before the cell's own
             delay), and the signature cell_name(sorted input signatures)
        """
        ds = []
        for i in input_metadata:
            for option in i:
                ds.append(option[1])

        actual_metadata = []
        for d in sorted(set(ds)):
            area = 0
            delay = d
            signature_parts = []
            string = cell_name + "("
            for i in input_metadata:
                temp = (99999999, d, "")
                exists = False
                for option in i:
                    if option[1] > d:
                        continue
                    if option[0] < temp[0] or (option[0] <= temp[0] and option[2] < temp[2]):
                        temp = option
                        exists = True

                if not exists:
                    break
                if temp[2]:
                    signature_parts.append(temp[2])
                area += temp[0]
            if exists:
                signature_parts.sort()
                inputs_string = ",".join(signature_parts)
                string += inputs_string + ")"
                actual_metadata.append((area, delay, string))   
        return actual_metadata             


    def dp_delay(self):
        """
        Timing mode: Pareto DP over the nodes in post-order. Each node keeps every
        (area, arrival) option that no other option beats on both, built from its matches
        with _combine_input_metadata. The root option with the earliest arrival is chosen
        (then smallest area, then smallest signature), and the backtrack gives each node
        the time left (budget minus the cell's delay) so it takes its smallest option that
        still arrives in time.
        Inputs:
           - self.nodes (post-order), self.matches, self.inputs, self.arrival_times, self.root
        Outputs:
           - area: total area of the chosen cover
           - path: sorted list of [cell name, node] pairs, one per cell in the cover
           - delay: the root's arrival time (the minimum possible)
        """
        cost_info = {}
        for i in self.inputs:
            cost_info[i] = [["", [], 0, self.arrival_times[i], ""]]

        for node in self.nodes:
            cost_info[node] = []
            for option in self.matches[node]:
                cell_name = option[0]
                cell_inputs = option[1]
                cell_area = masks[cell_name]["area"]
                cell_delay = masks[cell_name]["delay"]

                input_metadata = []
                for i in option[1]:
                    temp_metadata = []
                    for i_option in cost_info[i]:
                        temp_metadata.append((i_option[2], i_option[3], i_option[4]))

                    input_metadata.append(temp_metadata)
                
                actual_metadata = self._combine_input_metadata(cell_name, input_metadata)
                critical_path = 9999999999
                critical_path_area = 0
                for i in actual_metadata:
                    if i[1] <= critical_path:
                        critical_path_area, critical_path, signature = i

                input_options = []
                for o in actual_metadata:
                    if o[1] == critical_path and o[0] == critical_path_area and signature < o[2]:
                        input_options.append(o)                    
                    elif o[1] <= critical_path:
                        input_options.append(o)
                    elif o[0] < critical_path_area:
                        input_options.append(o)
                    


                for i in input_options:
                    option_delay = cell_delay + i[1]
                    option_area = cell_area + i[0]
                    option_signature = i[2]

                    found = False
                    for cost_info_option in list(cost_info[node]):
                        if cost_info_option[3] == option_delay:
                            if cost_info_option[2] == option_area and cost_info_option[4] > option_signature:
                                cost_info[node].remove(cost_info_option)
                                new_entry = [cell_name, cell_inputs, option_area, option_delay, option_signature]
                                if new_entry not in cost_info[node]:
                                    cost_info[node].append(new_entry)
                                found = True
                            elif cost_info_option[2] > option_area:
                                found = True
                                cost_info[node].remove(cost_info_option)
                                new_entry = [cell_name, cell_inputs, option_area, option_delay, option_signature]
                                if new_entry not in cost_info[node]:
                                    cost_info[node].append(new_entry)
                            else:
                                found = True
                        elif (cost_info_option[3] >= option_delay and cost_info_option[2] > option_area) or (cost_info_option[3] > option_delay and cost_info_option[2] >= option_area):
                            cost_info[node].remove(cost_info_option)
                            new_entry = [cell_name, cell_inputs, option_area, option_delay, option_signature]
                            if new_entry not in cost_info[node]:
                                cost_info[node].append(new_entry)
                            found = True
                        elif cost_info_option[3] < option_delay and cost_info_option[2] <= option_area:
                            found = True                 
                    if not found:
                        cost_info[node].append([cell_name, cell_inputs, option_area, option_delay, option_signature])

        root = cost_info[self.root][0]
        for opt in cost_info[self.root]:
            if opt[2] == root[2] and opt[3] == root[3] and opt[4] < root[4]:
                root = opt
            elif opt[3] == root[3] and opt[2] < root[2]:
                            root = opt
            elif opt[3] < root[3]:
                root = opt
            
        area = root[2]
        delay = root[3]
        path = []
        time_budget = delay
        stack = [(self.root, time_budget)]
        while stack:
            current_node_name, time_budget = stack.pop()
            current = cost_info[current_node_name]
            temp_option = ["", [], 999999999, 9999999999, ""]
            for i in current:
                if i[3] <= time_budget and i[2] < temp_option[2]:
                    temp_option = i
                elif i[3] <= time_budget and i[2] == temp_option[2] and i[4] < temp_option[4]:
                    temp_option = i
            current_formatted = [temp_option[0], current_node_name]
            time_budget -= masks[temp_option[0]]["delay"]
            for i in temp_option[1]:
                if cost_info[i][0][0]:
                    stack.append((i, time_budget))
            path.append(current_formatted)
        path.sort()
        return area, path, delay

    def write_output(self, area_mode=True):
        """
        Writes a cover in the output format to tests/my_tests/out/<name>_area.out or
        <name>_delay.out.
        Inputs:
           - area_mode: True writes the area-mode cover, False the timing-mode cover
        Outputs:
           - none returned; the file holds DELAY (timing mode only), AREA, then one
             "CELL node" line per cell
        """
        os.makedirs("tests/my_tests/out", exist_ok=True)
        output_file_prefix = "_area.out" if area_mode else "_delay.out"
        output_file = self.fileName.split('/')[-1].split('.')[0] + output_file_prefix
        output_file = "tests/my_tests/out/" + output_file
        content = self.area_mode if area_mode else self.delay_mode
        with open(output_file, 'w') as file:
            if not area_mode:
                file.write(f"DELAY {content[2]}\n")
            file.write(f"AREA {content[0]}\n")
            for line in content[1]:
                file.write(f"{line[0]} {line[1]}\n")

    def print_graph(self):
        """
        Prints the tree from the root down, for debugging.
        Inputs:
           - self.graph, self.root
        Outputs:
           - none returned; prints "node AND2 child child" or "node INV child" per internal
             node, and the name of each primary input
        """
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
    aig = AIG("tests/my_tests/test_delay_3.txt")
    # print(aig.area_mode)
    # print(aig.delay_mode)
