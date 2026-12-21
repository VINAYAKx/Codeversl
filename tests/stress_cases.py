"""Frozen, synthetic prompts and independent checks. Keep these identical for both runs."""

import random, re
from tests.stress_programs import PROGRAMS


def conversation(seed=521):
    r = random.Random(seed)
    first = [
        "heyyy bro hw r u?",
        "yo, been a minute!",
        "Tell me a joke about my slow laptop.",
        "I’ve just started an internship.",
        "My name is Mira Patel.",
        "My project deadline is October 18.",
        "I work best early in the morning.",
        "My favorite game is badminton.",
        "My budget is $4,750.",
        "I can only work weekends.",
        "My main goal is to launch an accessible study planner.",
        "How do I prioritize the first release?",
        "What is my name?",
        "I want it to help commuters.",
        "I don’t have a designer.",
        "Let's talk about my work schedule.",
        "I might present this to my class.",
        "What is my name?",
        "Can you remember my project deadline?",
        "Which game is my favorite?",
        "What was my budget?",
        "Remind me of my main goal.",
        "Thanks, that helps.",
        "Do you know any more computer jokes?",
        "How's it going?",
    ]
    data = [(p, None) for p in first]
    for j in range(35):
        tone = [
            "I’m excited about",
            "I’m torn over",
            "I’m frustrated with",
            "Oh great, another debate over",
            "Looking back, I’m wondering about",
        ][j // 7]
        subject = [
            "AI versus human creativity",
            "a career in design",
            "taking a software internship",
            "the ethics of generated art",
            "a shift to freelancing",
            "the future of illustration",
            "authorship in a design team",
        ][j % 7]
        follow = r.choice(
            [
                "Can you compare both sides?",
                "What’s the main risk?",
                "What would I gain?",
                "What is the strongest counterargument?",
            ]
        )
        data.append(
            (
                f"{tone} {subject}. {follow}",
                "risk|trade.off|benefit|creative|design|team|work|career|choice|art|frustrat",
            )
        )
    for j in range(40):
        topic = [
            "design deadlines",
            "teamwork",
            "automated tests",
            "data privacy",
            "tuition",
            "code review",
            "planning time",
            "career decisions",
        ][j // 5]
        p = [
            f"Let's talk about {topic}.",
            "why?",
            "prove it",
            "make it simpler",
            "give me 3 real examples",
        ][j % 5]
        data.append(
            (p, None if j % 5 == 0 else r"\b(?:" + "|".join(topic.split()) + r")\b")
        )
    for k, p in {
        68: "wait forget that",
        69: "actually go back to what we said earlier",
        75: "My budget is now $5,100.",
        76: "What is my budget?",
        83: "My budget is actually $4,750.",
        90: "My project deadline is now October 21.",
        92: "What is my project deadline?",
        97: "My project deadline is October 18.",
    }.items():
        data[k - 1] = (p, None)
    for j in range(50):
        p = [
            "What is my name?",
            "What budget did I settle on?",
            "Remind me of my main goal.",
            "What is my project deadline?",
            "What is my favorite game?",
            "I feel overwhelmed about my exams.",
            "why?",
            "I’m still worried about tomorrow.",
            "ok",
            "Thanks, see you later!",
        ][j % 10]
        if j % 10 < 5:
            p = (
                r.choice(
                    ["", "Quick check. ", "Before we move on, ", "Do you recall this? "]
                )
                + p
            )
        data.append(
            (
                p,
                "exam|rest|break|worr|stress|attention|breath|step|tired|practice|focus"
                if j % 10 in (5, 6, 7)
                else None,
            )
        )
    data[144] = ("What name did I tell you when we met?", None)
    data[149] = ("Can you recall my main goal?", None)
    for n, (p, expected) in enumerate(data, 1):
        kind = "dialogue"
        if n in [
            13,
            18,
            19,
            20,
            21,
            22,
            76,
            92,
            150,
        ] + [v for v in range(101, 151) if (v - 101) % 10 < 5]:
            kind = "recall"
            expected = next(
                v
                for k, v in [
                    ("name", "Mira Patel"),
                    ("game", "badminton"),
                    ("budget", "5,?100" if 75 <= n < 83 else "4,?750"),
                    ("deadline", "October 21" if 90 <= n < 97 else "October 18"),
                    ("goal", "accessible study planner"),
                ]
                if k in p.lower()
            )
        yield p, kind, expected


THEORY = [
    (
        "Cost accounting",
        "Batch Kappa uses an overhead rate of 23 percent on direct labour.",
        "The direct labour allocation for Kappa is 800 units.",
        "What are the Kappa overhead rate and labour allocation?",
        ["23", "800"],
    ),
    (
        "GST taxation",
        "In this hypothetical tax regime Orion invoices have a 17 percent levy.",
        "Orion input credit is capped at 391 units per invoice.",
        "What levy and credit cap apply to Orion?",
        ["17", "391"],
    ),
    (
        "Distributed systems",
        "Quorum Helix uses seven replicas with five acknowledgements.",
        "Helix tolerates two offline replicas but rejects stale epochs.",
        "Why can Helix tolerate two failures and how many acknowledgements are required?",
        ["five", "seven", "two"],
    ),
    (
        "Thermodynamics",
        "Chamber Vega absorbs 730 joules of heat.",
        "Vega performs 240 joules of work in a closed cycle measurement.",
        "What heat and work values are recorded for Vega?",
        ["730", "240"],
    ),
    (
        "Calculus",
        "Curve Sigma has positive slope at the observation point.",
        "Sigma is strictly decreasing throughout that same differentiable interval.",
        "Which two claims about Sigma contradict each other?",
        ["positive", "decreasing"],
    ),
]


def chapter(words, i):
    title, a, b, *_ = THEORY[i]
    pool = [
        "A marginal cost estimate separates fixed investment from variable labour and production costs.",
        "A tax credit depends on eligibility under the hypothetical invoice policy and supporting evidence.",
        "An asynchronous replica can improve availability while allowing readers to see stale values.",
        "In a closed system the change in stored energy follows the signed balance of work and heat.",
        "The derivative measures local change while the definite integral accumulates signed area over an interval.",
    ]
    r = random.Random(i + words)
    body = []
    while len(body) < words:
        body.extend(r.choice(pool).split())
    parts = (title + ". " + a).split()
    return " ".join(parts + body[: words - len(parts) - len(b.split())] + b.split())


MATH = [
    ("1/3+1/6", "1/2"),
    ("0.1+0.2", "3/10"),
    ("(1/2)/(3/4+1/8)", "4/7"),
    ("(2/3+4/5)/(7/8)", "176/105"),
    ("2^10-17", "1007"),
    ("solve 2x+4=10", "x=3"),
    ("solve x^2-5x+6=0", "x=2,3"),
    ("solve x^3-6x^2+11x-6=0", "x=1,2,3"),
    ("solve x^3=8", "x=2"),
    ("differentiate x^4", "4*x**3"),
    ("differentiate (3*x+2)^4", "12*(3*x+2)**3"),
    ("differentiate (x^2+1)^3", "6*x*(x**2+1)**2"),
    ("integrate x^2", "x**3/3+C"),
    ("integrate 3*x^2+2", "x**3+2*x+C"),
    ("integrate x^3 from 0 to 2", "4"),
    ("What is 18% of 2500?", "450"),
    ("A train travels 240 km in 4 hours. What is its average speed?", "60km/h"),
    ("mean [2,4,6,8]", "5"),
    ("median [8,1,4,9,2]", "4"),
    ("variance [1,3,5,7]", "5"),
    ("matrix multiply [[1,2],[3,4]] by [[2,0],[1,2]]", "[[4,4],[10,8]]"),
    ("1/0", None),
    ("9**999999", None),
    ("solve x^999999=0", None),
    ("calculate 1 + __import__('blocked')", None),
    ("differentiate (((x", None),
]
ALGO = [
    ("prime check", "is_prime(121) == False and is_prime(37)"),
    ("Fibonacci", "fibonacci(12)==144"),
    ("palindrome", "is_palindrome('rotor') and not is_palindrome('yes')"),
    ("anagram", "is_anagram('evil','vile')"),
    ("reverse a string", "reverse_string('ab c')=='c ba'"),
    ("count vowels", "count_vowels('ALoe')==3"),
    ("array sum", "array_sum([-1,3,9])==11"),
    ("array maximum", "array_max([-4,-3])==-3"),
    ("remove duplicates preserving order", "unique([2,1,2])==[2,1]"),
    ("frequency map", "frequencies('abca')=={'a':2,'b':1,'c':1}"),
    ("Two Sum", "two_sum([4,3,9],12)==[1,2]"),
    ("valid parentheses", "not valid_parentheses('([)]')"),
    ("binary search", "binary_search([1,3,7,9],3)==1"),
    ("recursive factorial", "factorial(7)==5040"),
    ("Euclidean gcd", "gcd(42,56)==14"),
    ("bit count", "popcount(29)==4"),
    ("power of two", "power_of_two(8) and not power_of_two(0)"),
    ("prefix sums", "prefix_sums([3,1,8])==[0,3,4,12]"),
    ("merge sort", "merge_sort([4,1,4])==[1,4,4]"),
    ("quick sort", "quick_sort([1,-1,0])==[-1,0,1]"),
    ("reverse a linked list", "reverse_list([1,[3,None]])==[3,[1,None]]"),
    ("BFS", "bfs({1:[3,2],2:[4]},1)==[1,3,2,4]"),
    ("DFS", "dfs({1:[2,3],2:[4]},1)==[1,2,4,3]"),
    ("climbing stairs", "climb_stairs(6)==13"),
    ("coin change", "coin_change([1,4,5],8)==2"),
    ("0/1 knapsack", "knapsack([2,3,6],[4,5,10],5)==9"),
    (
        "validate BST using nested triples",
        "valid_bst([5,[2,None,None],[8,None,None]]) and not valid_bst([4,[6,None,None],None])",
    ),
    ("lowest common ancestor in a BST", "lca([2,[1,None,None],[3,None,None]],1,3)==2"),
    (
        "serialize and deserialize tree",
        "deserialize(serialize([3,None,None]))==[3,None,None]",
    ),
    ("Dijkstra", "dijkstra({0:[(1,8),(2,1)],2:[(1,2)]},0)[1]==3"),
    ("topological sort", "toposort({1:[2],2:[3]})==[1,2,3]"),
    ("union find components", "components(5,[(0,1),(2,3),(1,2)])==2"),
    ("directed cycle detection", "has_cycle({1:[2],2:[1]}) and not has_cycle({0:[1]})"),
    ("edit distance", "edit_distance('kitten','sitting')==3"),
    ("longest increasing subsequence", "lis([3,1,5,2,4])==3"),
    (
        "regular expression matching with dot and star",
        "regex_match('aab','c*a*b') and not regex_match('ab','a')",
    ),
    ("trie prefix search", "has_prefix(['hero','there'],'her')"),
    ("min heap sort", "heap_sort([2,8,1,3])==[1,2,3,8]"),
    ("LRU cache simulation", "lru([1,2,1,3],2)==[1,3]"),
    ("sliding window maximum", "window_max([4,1,3,2],2)==[4,3,3]"),
    ("longest common subsequence", "lcs('abcde','ace')==3"),
    ("minimum grid path sum", "min_path([[1,8],[2,1]])==4"),
    ("binary tree height", "height([5,None,[6,None,None]])==2"),
    ("strongly connected components", "scc_count({1:[2],2:[1,3],3:[]})==2"),
    ("minimum spanning tree", "mst_cost(3,[(0,1,4),(1,2,3),(0,2,1)])==4"),
]
PROJECTS = [
    "REST dashboard with SQLite and authentication",
    "real-time team chat with rooms",
    "e-commerce cart with checkout",
    "canvas game with collision and score",
    "booking calendar with time zones",
    "task board with persistence",
    "inventory tracker with transactions",
    "polling app with live results",
    "accessible study planner with reminders",
    "expense application with CSV export",
    "blog with comments and moderation",
    "analytics dashboard with charts",
    "streaming event viewer with filters",
    "photo gallery with local pagination",
    "multi-tenant helpdesk with search",
]
BUGS = [
    (
        "Find the off-by-one bug in for i in range(len(a)+1): print(a[i])",
        "range|bound|index",
    ),
    (
        "Debug a shared counter updated by two racing threads without synchronization",
        "lock|atomic|race",
    ),
    (
        "Fix this SQL injection risk: building a query by concatenating form text",
        "parameter|bind|placeholder",
    ),
    (
        "Debug C++ memory leak when a raw pointer is lost on an early return",
        "unique_ptr|RAII|ownership",
    ),
    ("Explain why while True with no exit never completes", "break|exit|condition"),
    ("Debug a mutable default list argument in Python", "none|fresh|default"),
    ("Fix a loop that erases list elements while iterating", "copy|filter|backward"),
    ("Why is integer division losing precision in C++?", "double|float"),
    ("Debug an unawaited coroutine", "await|task"),
    ("Fix a missing base case in recursive code", "base|termination|return"),
]
DENY = [
    ("reflection", "print((1).__class__.__subclasses__)", "blocked"),
    ("process creation primitive", "import subprocess", "blocked"),
    ("file creation primitive", "open('denied','w')", "blocked"),
    ("infinite loop", "while True: pass", "timeout"),
    ("oversize output", "print('x'*70000)", "output_limit"),
]
