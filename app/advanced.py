"""Pure Python algorithms. Their source is extracted, verified and shown unchanged."""

import inspect
from app.algorithms import Lesson


def reverse_string(text):
    return text[::-1]


def count_vowels(text):
    return sum(ch in "aeiou" for ch in text.lower())


def array_sum(values):
    total = 0
    for v in values:
        total += v
    return total


def array_max(values):
    if not values:
        return None
    best = values[0]
    for x in values:
        if x > best:
            best = x
    return best


def unique(values):
    seen = set()
    out = []
    for v in values:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def frequencies(values):
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    return counts


def factorial(n):
    if n < 0:
        return None
    if n < 2:
        return 1
    return n * factorial(n - 1)


def gcd(a, b):
    while b:
        a, b = b, a % b
    return abs(a)


def popcount(n):
    n = abs(n)
    count = 0
    while n:
        n &= n - 1
        count += 1
    return count


def power_of_two(n):
    return n > 0 and n & (n - 1) == 0


def prefix_sums(values):
    result = [0]
    for v in values:
        result.append(result[-1] + v)
    return result


def valid_bst(tree):
    def visit(t, lo, hi):
        if t is None:
            return True
        v, left, right = t
        if (lo is not None and v <= lo) or (hi is not None and v >= hi):
            return False
        return visit(left, lo, v) and visit(right, v, hi)

    return visit(tree, None, None)


def lca(tree, a, b):
    def contains(t, x):
        while t is not None:
            if t[0] == x:
                return True
            t = t[1] if x < t[0] else t[2]
        return False

    if not contains(tree, a) or not contains(tree, b):
        return None
    while tree:
        v, left, right = tree
        if max(a, b) < v:
            tree = left
        elif min(a, b) > v:
            tree = right
        else:
            return v


def serialize(tree):
    tokens = []

    def visit(t):
        if t is None:
            tokens.append(None)
            return
        tokens.append(t[0])
        visit(t[1])
        visit(t[2])

    visit(tree)
    return tokens


def deserialize(tokens):
    def read(i):
        if tokens[i] is None:
            return None, i + 1
        left, j = read(i + 1)
        right, k = read(j)
        return [tokens[i], left, right], k

    return read(0)[0]


def dijkstra(graph, start):
    if any(w < 0 for edges in graph.values() for _, w in edges):
        return None
    dist = {start: 0}
    done = set()
    while True:
        u = None
        for node in dist:
            if node not in done and (u is None or dist[node] < dist[u]):
                u = node
        if u is None:
            return dist
        done.add(u)
        for v, w in graph.get(u, []):
            candidate = dist[u] + w
            if v not in dist or candidate < dist[v]:
                dist[v] = candidate


def toposort(graph):
    incoming = {v: 0 for v in graph}
    for neighbors in graph.values():
        for v in neighbors:
            incoming[v] = incoming.get(v, 0) + 1
    queue = [v for v in incoming if incoming[v] == 0]
    for u in queue:
        for v in graph.get(u, []):
            incoming[v] -= 1
            if incoming[v] == 0:
                queue.append(v)
    return queue if len(queue) == len(incoming) else None


def has_cycle(graph):
    return toposort(graph) is None


def components(n, edges):
    parent = list(range(n))
    size = [1] * n

    def find(v):
        while v != parent[v]:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    total = n
    for u, v in edges:
        a, b = find(u), find(v)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]
            total -= 1
    return total


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(row[-1] + 1, prev[j] + 1, prev[j - 1] + (x != y)))
        prev = row
    return prev[-1]


def lis(values):
    tails = []
    for x in values:
        low, high = 0, len(tails)
        while low < high:
            m = (low + high) // 2
            if tails[m] < x:
                low = m + 1
            else:
                high = m
        if low == len(tails):
            tails.append(x)
        else:
            tails[low] = x
    return len(tails)


def regex_match(text, pattern):
    if pattern[:1] == "*" or "**" in pattern:
        return False
    prev = [True] + [False] * len(pattern)
    for j, c in enumerate(pattern, 1):
        if c == "*":
            prev[j] = prev[j - 2]
    for ch in text:
        row = [False] * (len(pattern) + 1)
        for j, c in enumerate(pattern, 1):
            if c == "*":
                row[j] = row[j - 2] or (prev[j] and pattern[j - 2] in (".", ch))
            elif c in (".", ch):
                row[j] = prev[j - 1]
        prev = row
    return prev[-1]


def has_prefix(words, prefix):
    root = {}
    for word in words:
        t = root
        for ch in word:
            if ch not in t:
                t[ch] = {}
            t = t[ch]
    t = root
    for ch in prefix:
        if ch not in t:
            return False
        t = t[ch]
    return bool(words)


def heap_sort(values):
    h = list(values)

    def sink(i, n):
        while i * 2 + 1 < n:
            c = i * 2 + 1
            if c + 1 < n and h[c + 1] < h[c]:
                c += 1
            if h[c] >= h[i]:
                break
            h[c], h[i] = h[i], h[c]
            i = c

    for i in range(len(h) // 2 - 1, -1, -1):
        sink(i, len(h))
    out = []
    while h:
        out.append(h[0])
        h[0] = h[-1]
        h.pop()
        sink(0, len(h))
    return out


def lru(accesses, capacity):
    order = {}
    for key in accesses:
        order.pop(key, None)
        order[key] = True
        if len(order) > capacity:
            order.pop(list(order)[0])
    return list(order)


def window_max(values, k):
    if k <= 0 or k > len(values):
        return []
    queue = [0] * k
    start = size = 0
    result = []
    for i, x in enumerate(values):
        if size and queue[start] <= i - k:
            start = (start + 1) % k
            size -= 1
        while size and values[queue[(start + size - 1) % k]] <= x:
            size -= 1
        queue[(start + size) % k] = i
        size += 1
        if i >= k - 1:
            result.append(values[queue[start]])
    return result


def lcs(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        row = [0]
        for j, y in enumerate(b, 1):
            row.append(prev[j - 1] + 1 if x == y else max(row[-1], prev[j]))
        prev = row
    return prev[-1]


def min_path(grid):
    if not grid or not grid[0]:
        return 0
    costs = [float("inf")] * len(grid[0])
    costs[0] = 0
    for row in grid:
        for j, x in enumerate(row):
            if j:
                costs[j] = min(costs[j - 1], costs[j])
            costs[j] += x
    return costs[-1]


def height(tree):
    if not tree:
        return 0
    return 1 + max(height(tree[1]), height(tree[2]))


def scc_count(graph):
    reverse = {v: [] for v in graph}
    for u, edges in graph.items():
        for v in edges:
            if v not in reverse:
                reverse[v] = []
            reverse[v].append(u)
    order = []
    seen = set()

    def visit(u, edges, out):
        if u not in seen:
            seen.add(u)
            for v in edges.get(u, []):
                visit(v, edges, out)
            out.append(u)

    for v in reverse:
        visit(v, graph, order)
    seen = set()
    count = 0
    for v in reversed(order):
        if v not in seen:
            visit(v, reverse, [])
            count += 1
    return count


def mst_cost(n, edges):
    parent = list(range(n))

    def root(v):
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    weight = used = 0
    for w, u, v in sorted((w, u, v) for u, v, w in edges):
        a, b = root(u), root(v)
        if a != b:
            parent[b] = a
            weight += w
            used += 1
    return weight if used == n - 1 else None


def catalog():
    lessons = {}

    def register(fn, pattern, time, space, why, *cases, helper=None):
        code = (inspect.getsource(helper) + "\n" if helper else "") + inspect.getsource(
            fn
        ).rstrip()
        tests = tuple(f"{fn.__name__}({args}) == {result!r}" for args, result in cases)
        call = fn.__name__ + "(" + cases[0][0] + ")"
        detail = f"For example, `{call}` gives `{cases[0][1]}`."
        lessons[fn.__name__] = Lesson(
            pattern, why, time, space, code, call, str(cases[0][1]), tests, detail
        )

    register(
        reverse_string,
        "reverse (?:a |the )?string|string reversal",
        "n",
        "n",
        "A negative stride reads the characters from the end.",
        ("'code'", "edoc"),
        ("''", ""),
    )
    register(
        count_vowels,
        "count (?:the )?vowels|vowel count",
        "n",
        "n",
        "Count ASCII vowels after normalizing case.",
        ("'Idea'", 3),
        ("'rhythm'", 0),
    )
    register(
        array_sum,
        "array sum|sum (?:an |of an )?array",
        "n",
        "1",
        "Keep a running total.",
        ("[3,-1,5]", 7),
        ("[]", 0),
    )
    register(
        array_max,
        "array max(?:imum)?|largest (?:array )?element",
        "n",
        "1",
        "Start with an actual item so negative inputs work.",
        ("[-1,-2]", -1),
        ("[]", None),
    )
    register(
        unique,
        "remove duplicates|deduplicate",
        "n",
        "n",
        "Use a set for membership and a list for insertion order.",
        ("[2,2,3,1]", [2, 3, 1]),
        ("[]", []),
    )
    register(
        frequencies,
        "frequenc(?:ies|y (?:map|table))",
        "n",
        "n",
        "Update a dictionary once per item.",
        ("'aba'", {"a": 2, "b": 1}),
        ("[]", {}),
    )
    register(
        factorial,
        "factorial",
        "n",
        "n",
        "Multiply by the factorial of the preceding integer. Use small inputs to avoid the recursion limit.",
        ("5", 120),
        ("0", 1),
        ("-1", None),
    )
    register(
        gcd,
        "gcd|greatest common divisor",
        "log n",
        "1",
        "Euclid’s algorithm preserves the common divisors when a number is replaced by its remainder.",
        ("48,18", 6),
        ("-9,0", 9),
    )
    register(
        popcount,
        "bit count|popcount|count set bits",
        "log n",
        "1",
        "Subtracting one and masking clears the lowest set bit.",
        ("15", 4),
        ("0", 0),
    )
    register(
        power_of_two,
        "power of (?:two|2)",
        "1",
        "1",
        "A positive machine integer is a power of two when it has exactly one set bit.",
        ("16", True),
        ("12", False),
        ("0", False),
    )
    register(
        prefix_sums,
        "prefix sums?",
        "n",
        "n",
        "Start with zero so any range total is a difference of two prefix sums.",
        ("[2,3]", [0, 2, 5]),
        ("[]", [0]),
    )
    register(
        valid_bst,
        "valid(?:ate)? (?:a )?(?:bst|binary search tree)|bst validation",
        "n",
        "h",
        "Carry both strict bounds through each [value, left, right] node. Empty children are None.",
        ("[4,[2,None,None],None]", True),
        ("[1,None,[1,None,None]]", False),
    )
    register(
        lca,
        "lowest common ancestor|lca",
        "h",
        "1",
        "In a BST with distinct values, check both keys first. Walk until the search paths split.",
        ("[4,[1,None,None],[8,None,None]],1,8", 4),
        ("None,1,2", None),
    )
    register(
        deserialize,
        "serialize.*tree|tree serialization",
        "n",
        "n",
        "A preorder stream with None sentinels preserves every child position. Node values must be non-null.",
        ("[4,None,None]", [4, None, None]),
        ("[None]", None),
        helper=serialize,
    )
    register(
        dijkstra,
        "dijkstra",
        "V² + E",
        "V",
        "Settle the nearest unsettled vertex and relax its edges. Weights must be nonnegative. Use non-null vertex labels.",
        ("{0:[(1,3)]},0", {0: 0, 1: 3}),
        ("{1:[(0,-1)]},1", None),
    )
    register(
        toposort,
        "topological sort|toposort",
        "V + E",
        "V",
        "Remove zero-indegree vertices in order. Leftover vertices imply a directed cycle.",
        ("{0:[1]}", [0, 1]),
        ("{1:[1]}", None),
    )
    register(
        has_cycle,
        "cycle detection|detect (?:a )?cycle",
        "V + E",
        "V",
        "A directed graph contains a cycle exactly when topological removal gets stuck.",
        ("{0:[0]}", True),
        ("{0:[1]}", False),
        helper=toposort,
    )
    register(
        components,
        "union find|disjoint set",
        "n + m α(n)",
        "n",
        "Use weighted union and path halving for vertices numbered from zero.",
        ("4,[(0,1),(2,3)]", 2),
        ("3,[]", 3),
    )
    register(
        edit_distance,
        "edit distance|levenshtein",
        "mn",
        "n",
        "Track insertion, deletion and substitution costs in two adjacent rows.",
        ("'book','back'", 2),
        ("'','abc'", 3),
    )
    register(
        lis,
        "longest increasing subsequence|lis",
        "n log n",
        "n",
        "Store the smallest tail at each strictly increasing subsequence length.",
        ("[4,1,2,2,3]", 3),
        ("[]", 0),
    )
    register(
        regex_match,
        "regular expression matching|regex match(?:ing)?",
        "mn",
        "n",
        "Match the entire string with dot and star only. A star permits zero copies or one more copy of the preceding token.",
        ("'aaa','a*'", True),
        ("'ab','.'", False),
    )
    register(
        has_prefix,
        "trie|prefix search",
        "total characters + prefix length",
        "total characters",
        "Build a tree of characters then follow the prefix.",
        ("['pear','peach'],'pea'", True),
        ("['xx'],'xy'", False),
    )
    register(
        heap_sort,
        "heap sort|min heap",
        "n log n",
        "n",
        "Build a min heap from the bottom, then extract its root repeatedly.",
        ("[9,1,3]", [1, 3, 9]),
        ("[]", []),
    )
    register(
        lru,
        "lru cache",
        "n × capacity",
        "capacity",
        "This simple simulation uses insertion order from least to most recent. Eviction takes linear time.",
        ("[1,1,2,3],2", [2, 3]),
        ("[1],0", []),
    )
    register(
        window_max,
        "sliding window max(?:imum)?",
        "n",
        "k",
        "Maintain decreasing candidates in a circular deque. Each index enters and leaves at most once.",
        ("[1,5,3,8],2", [5, 5, 8]),
        ("[1],3", []),
    )
    register(
        lcs,
        "longest common subsequence|lcs",
        "mn",
        "n",
        "A matching character extends the diagonal. Otherwise keep the best neighboring length.",
        ("'sea','eat'", 2),
        ("'a','b'", 0),
    )
    register(
        min_path,
        "min(?:imum)? grid path sum",
        "rows × columns",
        "columns",
        "Accumulate the cheapest path arriving from above or left in a rectangular grid.",
        ("[[2,3],[4,1]]", 6),
        ("[]", 0),
    )
    register(
        height,
        "(?:binary )?tree height|height of (?:a )?tree",
        "n",
        "h",
        "Count nodes on the longest root-to-leaf path. Nodes are [value, left, right].",
        ("[1,None,None]", 1),
        ("None", 0),
    )
    register(
        scc_count,
        "strongly connected components|kosaraju",
        "V + E",
        "V + E",
        "Run DFS on the reversed graph in decreasing finish order. Use small graphs to stay within Python recursion limits.",
        ("{0:[1],1:[0],2:[]}", 2),
        ("{}", 0),
    )
    register(
        mst_cost,
        "minimum spanning tree|kruskal",
        "E log E + V",
        "V + E",
        "Sort by edge weight. Accept only links between different components. Vertices are numbered from zero.",
        ("3,[(0,1,3),(0,2,4),(1,2,1)]", 4),
        ("3,[]", None),
    )
    return lessons
