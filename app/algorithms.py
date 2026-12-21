"""Small offline lessons. Examples and expected results are fixed independently of execution."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lesson:
    match: str
    explanation: str
    time: str
    space: str
    code: str
    demo: str
    output: str
    tests: tuple[str, ...]
    example: str


LESSONS = {
    "sieve": Lesson(
        r"sieve|eratosthenes|(?:all|list|generate|find|print) (?:the )?primes|primes (?:up|below|under)",
        "Cross out multiples starting at each prime’s square. Smaller multiples already have a smaller prime factor.",
        "n log log n",
        "n",
        """def sieve(n):
    if n < 2:
        return []
    prime = [True] * (n + 1)
    p = 2
    while p * p <= n:
        if prime[p]:
            for multiple in range(p * p, n + 1, p):
                prime[multiple] = False
        p += 1
    return [i for i in range(2, n + 1) if prime[i]]""",
        "sieve(10)",
        "[2, 3, 5, 7]",
        (
            "sieve(0) == []",
            "sieve(2) == [2]",
            "sieve(9) == [2, 3, 5, 7]",
            "len(sieve(100)) == 25",
        ),
        "Up to 10, remove 4, 6, 8 and 10 as multiples of 2. Then remove 9 as a multiple of 3.",
    ),
    "prime": Lesson(
        r"prime|primality|isprime",
        "Check divisors up to the square root. If a number has a pair of factors, at least one is that small.",
        "√n",
        "1",
        """def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True""",
        "is_prime(29)",
        "True",
        (
            "not is_prime(-7)",
            "not is_prime(0)",
            "not is_prime(1)",
            "is_prime(2)",
            "not is_prime(49)",
            "is_prime(97)",
        ),
        "For 29, try 2, 3, 4 and 5. None divides 29 evenly. The next divisor, 6, already has a square greater than 29.",
    ),
    "fibonacci": Lesson(
        r"fib(?:onacci)?",
        "Keep the last two Fibonacci numbers and advance the pair once per step. The sequence starts at index zero.",
        "n",
        "1",
        """def fibonacci(n):
    if n < 0:
        return None
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a""",
        "fibonacci(10)",
        "55",
        (
            "fibonacci(0) == 0",
            "fibonacci(1) == 1",
            "fibonacci(2) == 1",
            "fibonacci(8) == 21",
            "fibonacci(20) == 6765",
        ),
        "Starting at (0, 1), the next pairs are (1, 1), (1, 2) and (2, 3). The first number at step 3 is 2.",
    ),
    "two_sum": Lesson(
        r"(?:two|2) ?sum",
        "Store each number’s index in a hash map. Look for the missing partner before inserting the current number so one index can’t be used twice.",
        "n",
        "n",
        """def two_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        other = target - value
        if other in seen:
            return [seen[other], i]
        seen[value] = i
    return []""",
        "two_sum([2, 7, 11, 15], 9)",
        "[0, 1]",
        (
            "two_sum([], 0) == []",
            "two_sum([3, 3], 6) == [0, 1]",
            "two_sum([4], 8) == []",
            "two_sum([-2, 5, 7], 5) == [0, 2]",
            "two_sum([1, 5, 2], 7) == [1, 2]",
        ),
        "With a target of 9, store 2 at index 0. At index 1 you see 7. Its partner is 9 − 7 = 2, which is already in the map.",
    ),
    "brackets": Lesson(
        r"parentheses|parenthesis|brackets|parens",
        "Push the expected closing bracket onto a stack. Each closing bracket has to match the most recent opening one.",
        "n",
        "n",
        """def valid_parentheses(text):
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack = []
    for char in text:
        if char in pairs:
            stack.append(pairs[char])
        elif not stack or stack.pop() != char:
            return False
    return not stack""",
        'valid_parentheses("([])")',
        "True",
        (
            'valid_parentheses("")',
            'not valid_parentheses("([)]")',
            'not valid_parentheses("(")',
            'not valid_parentheses("]")',
            'valid_parentheses("()[]{}")',
        ),
        "In ([)], the square bracket opened last, so the next closer must be ]. Seeing ) first makes the nesting invalid.",
    ),
    "binary": Lesson(
        r"binary ?search",
        "On an ascending sorted list, compare the middle value to the target and discard half the remaining range.",
        "log n",
        "1",
        """def binary_search(nums, target):
    left, right = 0, len(nums) - 1
    while left <= right:
        mid = (left + right) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1""",
        "binary_search([1, 4, 7, 9], 7)",
        "2",
        (
            "binary_search([], 0) == -1",
            "binary_search([1], 1) == 0",
            "binary_search([1, 3], 2) == -1",
            "binary_search([-1, 0, 5], 5) == 2",
        ),
        "Looking for 7 in [1, 4, 7, 9], the first middle value is 4. Skip it and everything to its left, then check index 2.",
    ),
    "merge": Lesson(
        r"merge ?sort",
        "Split the list in half until each part is sorted. Merge by taking the smaller front item, favoring the left on ties.",
        "n log n",
        "n",
        """def merge_sort(nums):
    if len(nums) < 2:
        return nums[:]
    mid = len(nums) // 2
    left = merge_sort(nums[:mid])
    right = merge_sort(nums[mid:])
    out = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    return out + left[i:] + right[j:]""",
        "merge_sort([3, 1, 2])",
        "[1, 2, 3]",
        (
            "merge_sort([]) == []",
            "merge_sort([1]) == [1]",
            "merge_sort([2, -3, 2, 0]) == [-3, 0, 2, 2]",
            "merge_sort([3, 2, 1]) == [1, 2, 3]",
        ),
        "Merge [1, 4] with [2, 3]. Take 1 first, then 2 and 3. Only 4 remains.",
    ),
    "quick": Lesson(
        r"quick ?sort",
        "Partition around a pivot and process the smaller side recursively. The larger side uses a loop to keep the stack small. Worst-case time is O(n²).",
        "n log n",
        "log n",
        """def quick_sort(nums):
    def sort(lo, hi):
        while lo < hi:
            pivot = nums[hi]
            i = lo
            for j in range(lo, hi):
                if nums[j] <= pivot:
                    nums[i], nums[j] = nums[j], nums[i]
                    i += 1
            nums[i], nums[hi] = nums[hi], nums[i]
            if i - lo < hi - i:
                sort(lo, i - 1)
                lo = i + 1
            else:
                sort(i + 1, hi)
                hi = i - 1
    sort(0, len(nums) - 1)
    return nums""",
        "quick_sort([3, 1, 2])",
        "[1, 2, 3]",
        (
            "quick_sort([]) == []",
            "quick_sort([2, 2]) == [2, 2]",
            "quick_sort([3, 0, -1, 2]) == [-1, 0, 2, 3]",
            "quick_sort(list(range(30))) == list(range(30))",
        ),
        "With [3, 1, 2], choose 2 as the pivot. Move 1 left and 3 right, leaving the pivot at index 1.",
    ),
    "reverse": Lesson(
        r"linked ?list",
        "Represent each node as [value, next] and use None for the end. Save the next node before reversing each link in place.",
        "n",
        "1",
        """def reverse_list(head):
    previous = None
    while head is not None:
        following = head[1]
        head[1] = previous
        previous = head
        head = following
    return previous""",
        "reverse_list([1, [2, [3, None]]])",
        "[3, [2, [1, None]]]",
        (
            "reverse_list(None) is None",
            "reverse_list([1, None]) == [1, None]",
            "reverse_list([1, [2, None]]) == [2, [1, None]]",
            "reverse_list(reverse_list([4, [7, None]])) == [4, [7, None]]",
        ),
        "For 1 → 2 → 3, save 2 before cutting the first link. Point 2 back to 1, then point 3 back to 2. The new head is 3.",
    ),
    "bfs": Lesson(
        r"bfs|breadth first",
        "Visit reachable vertices in queue order from an adjacency list. Mark vertices when adding them to the queue to prevent duplicate visits.",
        "V + E",
        "V",
        """def bfs(graph, start):
    queue = [start]
    seen = {start}
    i = 0
    while i < len(queue):
        node = queue[i]
        i += 1
        for other in graph.get(node, []):
            if other not in seen:
                seen.add(other)
                queue.append(other)
    return queue""",
        "bfs({1: [2, 3], 2: [4]}, 1)",
        "[1, 2, 3, 4]",
        (
            "bfs({}, 0) == [0]",
            "bfs({0: [0]}, 0) == [0]",
            "bfs({1: [2, 3], 2: [1, 4], 3: [4]}, 1) == [1, 2, 3, 4]",
        ),
        "If 1 connects to 2 and 3, and 2 leads to 4, visit both neighbors of 1 before moving on to 4.",
    ),
    "dfs": Lesson(
        r"dfs|depth first",
        "Visit each vertex once, following one branch of an adjacency list as far as possible before backtracking. Very deep graphs may need an explicit stack.",
        "V + E",
        "V",
        """def dfs(graph, start):
    seen = set()
    order = []
    def visit(node):
        if node in seen:
            return
        seen.add(node)
        order.append(node)
        for other in graph.get(node, []):
            visit(other)
    visit(start)
    return order""",
        "dfs({1: [2, 3], 2: [4]}, 1)",
        "[1, 2, 4, 3]",
        (
            "dfs({}, 1) == [1]",
            "dfs({1: [1]}, 1) == [1]",
            "dfs({1: [2, 3], 2: [1, 4], 3: [4]}, 1) == [1, 2, 4, 3]",
        ),
        "If 1 leads to 2 and 3, and 2 leads to 4, visit 1, 2 and 4 before backtracking to reach 3.",
    ),
    "palindrome": Lesson(
        r"palindrom(?:e|ic)",
        "Compare characters from both ends toward the center. This version treats spaces and capitalization literally.",
        "n",
        "1",
        """def is_palindrome(text):
    for i in range(len(text) // 2):
        if text[i] != text[-1 - i]:
            return False
    return True""",
        'is_palindrome("radar")',
        "True",
        (
            'is_palindrome("")',
            'is_palindrome("noon")',
            'not is_palindrome("ab")',
            'is_palindrome("x")',
        ),
        "In radar, the two r’s match, then the two a’s match. The center letter can stand alone.",
    ),
    "anagram": Lesson(
        r"anagrams?",
        "Count each character in the first string, then spend those counts on the second. This comparison is case sensitive. Here k is the number of distinct characters.",
        "n + m",
        "k",
        """def is_anagram(a, b):
    if len(a) != len(b):
        return False
    counts = {}
    for char in a:
        counts[char] = counts.get(char, 0) + 1
    for char in b:
        if not counts.get(char, 0):
            return False
        counts[char] -= 1
    return True""",
        'is_anagram("listen", "silent")',
        "True",
        (
            'is_anagram("", "")',
            'is_anagram("ab", "ba")',
            'not is_anagram("aa", "ab")',
            'not is_anagram("a", "")',
        ),
        "Listen and silent have one each of e, i, l, n, s and t. Their order differs but their counts match.",
    ),
    "window": Lesson(
        r"sliding window|max(?:imum)? (?:subarray |window )?sum of (?:size )?k",
        "For the maximum sum of k consecutive values, slide the window one step by adding the incoming number and subtracting the outgoing one.",
        "n",
        "1",
        """def max_window(nums, k):
    if k <= 0 or k > len(nums):
        return None
    current = sum(nums[i] for i in range(k))
    best = current
    for i in range(k, len(nums)):
        current += nums[i] - nums[i - k]
        best = max(best, current)
    return best""",
        "max_window([2, 5, 1, 9], 2)",
        "10",
        (
            "max_window([], 2) is None",
            "max_window([1], 0) is None",
            "max_window([-4, -2, -1], 2) == -3",
            "max_window([1, 2], 2) == 3",
        ),
        "With width 2, [2, 5] sums to 7. Slide to [5, 1] by subtracting 2 and adding 1, giving 6.",
    ),
    "stairs": Lesson(
        r"climb(?:ing)? (?:the )?(?:stairs|staircase)|staircase",
        "Each way to reach a step ends in a one-step or two-step move. Add the previous two counts and keep only those two values.",
        "n",
        "1",
        """def climb_stairs(n):
    if n < 0:
        return 0
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a""",
        "climb_stairs(5)",
        "8",
        (
            "climb_stairs(0) == 1",
            "climb_stairs(1) == 1",
            "climb_stairs(2) == 2",
            "climb_stairs(4) == 5",
        ),
        "For three stairs there are three paths. Take 1 + 1 + 1, 1 + 2 or 2 + 1.",
    ),
    "coins": Lesson(
        r"coin ?change",
        "Use positive denominations with unlimited copies. For every subtotal, store the fewest coins needed. Return −1 if the amount is unreachable.",
        "amount × coins",
        "amount",
        """def coin_change(coins, amount):
    if amount < 0:
        return -1
    dp = [0] + [amount + 1] * amount
    for total in range(1, amount + 1):
        for coin in coins:
            if 0 < coin <= total:
                dp[total] = min(dp[total], dp[total - coin] + 1)
    return dp[amount] if dp[amount] <= amount else -1""",
        "coin_change([1, 2, 5], 11)",
        "3",
        (
            "coin_change([], 0) == 0",
            "coin_change([2], 3) == -1",
            "coin_change([1, 3, 4], 6) == 2",
            "coin_change([5], 5) == 1",
        ),
        "For amount 6 with coins 1, 3 and 4, taking 4 first needs two extra coins. Two 3s solve it with only two coins.",
    ),
    "knapsack": Lesson(
        r"knapsack",
        "For 0/1 knapsack with nonnegative integer weights, update capacities downward. That prevents an item from being counted twice. W is the capacity.",
        "n × W",
        "W",
        """def knapsack(weights, values, capacity):
    dp = [0] * (capacity + 1)
    for weight, value in zip(weights, values):
        for w in range(capacity, weight - 1, -1):
            dp[w] = max(dp[w], dp[w - weight] + value)
    return dp[capacity]""",
        "knapsack([2, 3, 4], [4, 5, 7], 5)",
        "9",
        (
            "knapsack([], [], 5) == 0",
            "knapsack([2], [3], 4) == 3",
            "knapsack([2], [5], 0) == 0",
            "knapsack([1, 2, 3], [2, 4, 5], 3) == 6",
        ),
        "At capacity 5, items weighing 2 and 3 with values 4 and 5 earn 9 together. The single item weighing 4 earns only 7.",
    ),
}
