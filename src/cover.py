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
        nodes_in_order = []
        # print(self.graph)
        graph_traversal = self.graph.copy()
        stack = [self.root]
        while len(stack) > 0:
            # print(stack)
            temp = stack[-1]
            # print("T", temp)
            # print("CHILDREN", graph_traversal[temp])
            children = graph_traversal[temp]
            if children:
                stack += children
                graph_traversal[temp] = []
            else:
                if temp not in nodes_in_order and temp not in self.inputs:
                    nodes_in_order.append(temp)
                s = stack.pop()
                # print("POP", s)

        # print(nodes_in_order)
        self.nodes = nodes_in_order


    def parse(self):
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
        stack = [root]
        out = []

        threes = []
        fours = []

        for node in mask_sequence:
            if not stack:
                break
            current = stack.pop()
            children = self.graph[current]
            # print(f"{current} {node_types[node]} ({node}) {children}")

            if node == 0:
                out.append(current)
                # print(f"appended {current}")
            
            if node == 3:
                out.append(current)
                threes.append(current)

            if node == 4:
                out.append(current)
                fours.append(current)

            if children and len(children) != node:
                # print("continue")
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
            cost_info[i] = ["", [], 0, ""]

        def _signature(tuple):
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
                # print(cost_info_signature)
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
        # pprint(input_metadata)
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
                #print("i", i)
                temp = (99999999, d, "")
                exists = False
                for option in i:
                    # print("option", option)
                    if option[1] > d:
                        continue
                    if option[0] < temp[0] or (option[0] <= temp[0] and option[2] < temp[2]):
                        temp = option
                        exists = True

                if not exists:
                    break
                if temp[2]:
                    # print("SIGNATURE PART", temp[2])
                    signature_parts.append(temp[2])
                    # print(signature_parts)
                area += temp[0]
            if exists:
                signature_parts.sort()
                inputs_string = ",".join(signature_parts)
                string += inputs_string + ")"
                actual_metadata.append((area, delay, string))   
        return actual_metadata             


        # permutations = list(itertools.product(*input_metadata))
        # actual_metadata = []
        # for p in permutations:
        #     area = 0
        #     delay = 0
        #     signature_parts = []
        #     string = cell_name + "("
        #     for i in p:
        #         # print("i", i)
        #         area += i[0]
        #         delay = max(delay, i[1])
        #         if i[2]:
        #             # print(i[2])
        #             signature_parts.append(i[2])
        #     signature_parts.sort()
        #     # print("SIGNATURE PARTS", signature_parts)
        #     inputs_string = ",".join(signature_parts)
        #     string += inputs_string + ")"
        #     actual_metadata.append((area, delay, string))
        # # print("HELPER FN")
        # # print(input_metadata)
        # # print(actual_metadata)
        # return actual_metadata


    def dp_delay(self):
        cost_info = {}
        for i in self.inputs:
            cost_info[i] = [["", [], 0, self.arrival_times[i], ""]]

        for node in self.nodes:
            # print(f"node: {node}")
            cost_info[node] = []
            # print(self.matches[node])
            for option in self.matches[node]:
                # ('AND2', ['s1', 's2'])
                # pprint(cost_info)
                # print(f"option: {option}")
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
                        temp_metadata.append((i_option[2], i_option[3], i_option[4]))

                    input_metadata.append(temp_metadata)
                
                actual_metadata = self._combine_input_metadata(cell_name, input_metadata)
                # print(actual_metadata)
                # [(area1, delay1), (area2, delay2), ...]
                critical_path = 9999999999
                critical_path_area = 0
                for i in actual_metadata:
                    if i[1] <= critical_path:
                        critical_path_area, critical_path, signature = i

                # print(critical_path)
                input_options = []
                for o in actual_metadata:
                    if o[1] == critical_path and o[0] == critical_path_area and signature < o[2]:
                        input_options.append(o)                    
                    elif o[1] <= critical_path:
                        input_options.append(o)
                    elif o[0] < critical_path_area:
                        input_options.append(o)
                        # print(f"{o} is slower but smaller than {(critical_path_area, critical_path)}")
                    


                # print("COST INFO UPDATE")
                # print(input_options)
                for i in input_options:
                    # print(i)
                    option_delay = cell_delay + i[1]
                    option_area = cell_area + i[0]
                    option_signature = i[2]
                    # print(i)
                    # print(option_signature)
                    # print(f"COST INFO {cost_info[node]}")

                    # if option[1] == temp[1] and option[0] == temp[0] and option[2] < temp[2]:
                    #     temp = option
                    # if option[1] < temp[1] or (option[1] == temp[1] and option[2] < temp[2]):
                    #     temp = option
                    # elif option[0] < temp[0] or (option[0] == temp[0] and option[2] < temp[2]):
                    #     temp = option

                    found = False
                    for cost_info_option in list(cost_info[node]):
                        # print(f"cost_info_option: {cost_info_option} and {[cell_name, cell_inputs, option_area, option_delay, option_signature]}")
                        # print(f"compare {cost_info_option[3]} < {option_delay} and {cost_info_option[2]} >= {option_area}")
                        if cost_info_option[3] == option_delay:
                            if cost_info_option[2] == option_area and cost_info_option[4] > option_signature:
                                cost_info[node].remove(cost_info_option)
                                new_entry = [cell_name, cell_inputs, option_area, option_delay, option_signature]
                                if new_entry not in cost_info[node]:
                                    cost_info[node].append(new_entry)
                                found = True
                            elif cost_info_option[2] > option_area:
                                found = True
                                # print(f"Replacing {cost_info_option} with {[cell_name, cell_inputs, option_area, option_delay, option_signature]}")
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
                        # print(f"Adding {[cell_name, cell_inputs, option_area, option_delay, option_signature]} to {node}")
                        cost_info[node].append([cell_name, cell_inputs, option_area, option_delay, option_signature])

        # print("BACKTRACK")
        # pprint(cost_info)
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
        # print(f"AREA {area}")
        # print(f"DELAY {delay}")
        path = []
        time_budget = delay
        stack = [(self.root, time_budget)]
        while stack:
            current_node_name, time_budget = stack.pop()
            # print("NODE" , current_node_name)
            # print("TIME BUDGET", time_budget)
            current = cost_info[current_node_name]
            temp_option = ["", [], 999999999, 9999999999, ""]
            for i in current:
                # print(i, time_budget, temp_option)
                if i[3] <= time_budget and i[2] < temp_option[2]:
                    # print("temp is now", i)
                    temp_option = i
                elif i[3] <= time_budget and i[2] == temp_option[2] and i[4] < temp_option[4]:
                    temp_option = i
            # print("OPTION", temp_option)
            current_formatted = [temp_option[0], current_node_name]
            time_budget -= masks[temp_option[0]]["delay"]
            for i in temp_option[1]:
                if cost_info[i][0][0]:
                    stack.append((i, time_budget))
                    # print("Added to stack", i, time_budget)
            path.append(current_formatted)
        path.sort()
        return area, path, delay

    
    def write_output(self, area_mode=True):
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
