from data_dsa import DSA_MODULES
from data_software import OOP_MODULES, POSTGRES_MODULES
from data_backend import FASTAPI_MODULES
from data_systems import LINUX_MODULES, GIT_MODULES, CLOUD_MODULES

TRACKS = [
    {"key":"dsa", "name":"DSA · Python", "group":"Placement core", "icon":"🧠", "goal":"Learn data structures and algorithm patterns deeply enough to solve unfamiliar Easy/Medium problems and explain complexity.", "focus":"Continue arrays + hashing, then two pointers/sliding window, binary search and linked lists. Use the status of every individual problem—not the total count—as evidence.", "modules":DSA_MODULES, "is_dsa":True},
    {"key":"python_oop", "name":"Python · OOP", "group":"Engineering foundations", "icon":"🐍", "goal":"Make Python OOP syntax and object behaviour natural before using it to build backend applications.", "focus":"Rebuild class/object, __init__, self, inheritance, super(), encapsulation, properties and method types using your Vehicle/Person/Dog examples.", "modules":OOP_MODULES},
    {"key":"postgresql", "name":"PostgreSQL · SQL", "group":"Engineering foundations", "icon":"🗄️", "goal":"Move from basic SELECT/FROM/WHERE to confident schema design, SQL querying, transactions and query reasoning.", "focus":"Next: SELECT clause order, WHERE operators, JOINs, GROUP BY, HAVING and subqueries. Practise every keyword against a small schema.", "modules":POSTGRES_MODULES},
    {"key":"fastapi", "name":"FastAPI · Backend", "group":"Backend development", "icon":"⚡", "goal":"Build and explain a complete REST backend with validation, PostgreSQL, authentication, testing and deployment.", "focus":"Start at HTTP and first app. Do not jump to auth or deployment until routes, Pydantic and CRUD are understood.", "modules":FASTAPI_MODULES},
    {"key":"linux", "name":"Linux · Terminal", "group":"Engineering workflow", "icon":"🐧", "goal":"Become comfortable in WSL/Ubuntu: filesystem, commands, permissions, processes, networking and automation.", "focus":"Practise commands directly in your Ubuntu WSL terminal and inspect the output instead of memorising syntax only.", "modules":LINUX_MODULES},
    {"key":"git", "name":"Git · GitHub", "group":"Engineering workflow", "icon":"🌿", "goal":"Move beyond add/commit/push into branching, remotes, merging, conflict resolution and pull-request collaboration.", "focus":"Use a disposable repository to practise branches, fetch vs pull, merge conflicts and undo commands safely.", "modules":GIT_MODULES},
    {"key":"cloud", "name":"Cloud · Docker · AWS · Kubernetes", "group":"Later-stage / optional", "icon":"☁️", "goal":"Deploy and operate your working FastAPI/PostgreSQL project; learn orchestration only after container fundamentals.", "focus":"Order: Docker → Compose → AWS fundamentals → secure deployment → Kubernetes basics. Watch billing before creating cloud resources.", "modules":CLOUD_MODULES},
]
TRACK_BY_KEY = {track["key"]: track for track in TRACKS}

# Broad course placeholders only. Replace with the exact faculty outline / handout.
SEMESTER_TRACKS = {
    "DAA": ["Algorithm analysis and recurrences", "Divide and conquer", "Greedy method", "Dynamic programming", "Graph algorithms", "Faculty problem sets and revision"],
    "DBMS": ["Relational model and relational algebra", "SQL and joins", "Functional dependencies and normalisation", "Transactions and concurrency", "Indexing and query processing", "DBMS lab and exam revision"],
    "OS": ["OS foundations and processes", "Threads and CPU scheduling", "Synchronisation", "Deadlocks", "Memory management and virtual memory", "File systems / I/O / OS lab revision"],
    "Calculus": ["Confirm unit 1 from faculty outline", "Confirm unit 2 from faculty outline", "Confirm unit 3 from faculty outline", "Confirm unit 4 from faculty outline", "Tutorial sheets and worked examples", "Formula recall and exam revision"],
}

LEARNING_STATUSES = ["Not started", "Learning", "Practised with help", "Practised independently", "Needs revision"]
PROBLEM_STATUSES = ["Not attempted", "Solved from scratch", "Solved with AI", "Needs revision"]


def all_topic_count():
    return sum(len(module["topics"]) for track in TRACKS for module in track["modules"])

def all_problem_items():
    problems = {}
    for module in DSA_MODULES:
        for topic in module["topics"]:
            for name, slug in topic.get("problems", []):
                problems[slug] = name
    return problems

# A LeetCode practice link is attached to every DSA learning unit. Some foundational
# units use a representative exercise that demonstrates the concept rather than
# testing only that one concept in isolation.
DSA_EXTRA_PROBLEMS = {
'dsa_big_o': [('Binary Search','binary-search')],
'dsa_time_space': [('Contains Duplicate','contains-duplicate')],
'dsa_amortized': [('Implement Queue using Stacks','implement-queue-using-stacks')],
'dsa_recursion_complexity': [('Pow(x, n)','powx-n')],
'dsa_python_ops': [('Two Sum','two-sum')],
'dsa_array_basics': [('Concatenation of Array','concatenation-of-array')],
'dsa_array_traversal': [('Running Sum of 1d Array','running-sum-of-1d-array')],
'dsa_array_inplace': [('Reverse String','reverse-string')],
'dsa_array_insert_delete': [('Remove Element','remove-element')],
'dsa_array_prefix': [('Range Sum Query - Immutable','range-sum-query-immutable')],
'dsa_diff_array': [('Corporate Flight Bookings','corporate-flight-bookings')],
'dsa_array_subarrays': [('Maximum Average Subarray I','maximum-average-subarray-i')],
'dsa_array_matrix': [('Spiral Matrix','spiral-matrix')],
'dsa_array_kadane': [('Maximum Subarray','maximum-subarray')],
'dsa_array_sort_builtin': [('Sort an Array','sort-an-array')],
'dsa_string_immutability': [('Reverse String','reverse-string')],
'dsa_hash_table': [('Design HashMap','design-hashmap')],
'dsa_dict_ops': [('Two Sum','two-sum')],
'dsa_set_ops': [('Intersection of Two Arrays','intersection-of-two-arrays')],
'dsa_linear_search': [('Find Target Indices After Sorting Array','find-target-indices-after-sorting-array')],
'dsa_bubble_selection_insertion': [('Sort an Array','sort-an-array')],
'dsa_merge_sort': [('Sort an Array','sort-an-array')],
'dsa_quick_sort': [('Sort an Array','sort-an-array')],
'dsa_counting_sort': [('Sort an Array','sort-an-array')],
'dsa_ll_node': [('Design Linked List','design-linked-list')],
'dsa_ll_traversal': [('Linked List Cycle','linked-list-cycle')],
'dsa_ll_insert_delete': [('Remove Linked List Elements','remove-linked-list-elements')],
'dsa_ll_doubly': [('Design Linked List','design-linked-list')],
'dsa_recursion_basics': [('Fibonacci Number','fibonacci-number')],
'dsa_call_stack': [('Reverse Linked List','reverse-linked-list')],
'dsa_tree_terms': [('Maximum Depth of Binary Tree','maximum-depth-of-binary-tree')],
'dsa_tree_binary': [('Invert Binary Tree','invert-binary-tree')],
'dsa_tree_dfs_bfs': [('Binary Tree Level Order Traversal','binary-tree-level-order-traversal')],
'dsa_bst_delete': [('Delete Node in a BST','delete-node-in-a-bst')],
'dsa_avl': [('Balance a Binary Search Tree','balance-a-binary-search-tree')],
'dsa_heap_property': [('Kth Largest Element in an Array','kth-largest-element-in-an-array')],
'dsa_heap_insert': [('Kth Largest Element in a Stream','kth-largest-element-in-a-stream')],
'dsa_heap_pop': [('Kth Largest Element in an Array','kth-largest-element-in-an-array')],
'dsa_heapify': [('Last Stone Weight','last-stone-weight')],
'dsa_python_heapq': [('Last Stone Weight','last-stone-weight')],
'dsa_graph_terms': [('Find if Path Exists in Graph','find-if-path-exists-in-graph')],
'dsa_graph_adj_list': [('Find if Path Exists in Graph','find-if-path-exists-in-graph')],
'dsa_graph_adj_matrix': [('Find the Town Judge','find-the-town-judge')],
'dsa_graph_cycle_undirected': [('Graph Valid Tree','graph-valid-tree')],
'dsa_graph_cycle_directed': [('Course Schedule','course-schedule')],
'dsa_bellman_ford': [('Cheapest Flights Within K Stops','cheapest-flights-within-k-stops')],
'dsa_floyd_warshall': [('Find the City With the Smallest Number of Neighbors at a Threshold Distance','find-the-city-with-the-smallest-number-of-neighbors-at-a-threshold-distance')],
'dsa_dsu': [('Number of Provinces','number-of-provinces')],
'dsa_mst_prim': [('Min Cost to Connect All Points','min-cost-to-connect-all-points')],
'dsa_greedy_strategy': [('Gas Station','gas-station')],
'dsa_job_scheduling': [('Maximum Profit in Job Scheduling','maximum-profit-in-job-scheduling')],
'dsa_min_platforms': [('Meeting Rooms II','meeting-rooms-ii')],
'dsa_dp_intro': [('Climbing Stairs','climbing-stairs')],
'dsa_dp_tab': [('Min Cost Climbing Stairs','min-cost-climbing-stairs')],
'dsa_dp_space': [('Fibonacci Number','fibonacci-number')],
'dsa_dp_state_transition': [('House Robber','house-robber')],
'dsa_bits_binary': [('Number of 1 Bits','number-of-1-bits')],
'dsa_bits_masks': [('Counting Bits','counting-bits')],
'dsa_dsu_rank_size': [('Accounts Merge','accounts-merge')],
'dsa_scc': [('Critical Connections in a Network','critical-connections-in-a-network')],
'dsa_kmp': [('Find the Index of the First Occurrence in a String','find-the-index-of-the-first-occurrence-in-a-string')],
'dsa_rabin_karp': [('Repeated DNA Sequences','repeated-dna-sequences')],
'dsa_segment_tree': [('Range Sum Query - Mutable','range-sum-query-mutable')],
'dsa_fenwick': [('Range Sum Query - Mutable','range-sum-query-mutable')],
'dsa_sparse_table': [('Range Minimum Query (concept practice)','range-sum-query-immutable')],
}

for _module in DSA_MODULES:
    for _topic in _module['topics']:
        if not _topic.get('problems'):
            _topic['problems'] = DSA_EXTRA_PROBLEMS.get(_topic['id'], [])


if __name__ == "__main__":
    print("Tracks:", len(TRACKS))
    for track in TRACKS:
        topic_count = sum(len(m["topics"]) for m in track["modules"])
        problem_count = sum(len(t.get("problems", [])) for m in track["modules"] for t in m["topics"])
        print(track["name"], "modules=", len(track["modules"]), "topics=", topic_count, "problems=", problem_count)
    print("Unique LeetCode problems:", len(all_problem_items()))

