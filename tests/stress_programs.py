"""Reviewed executable examples for reproducible toolchain tests. No network or file IO."""

PROGRAMS = {}


def add(lang, title, code, output):
    PROGRAMS[lang, title] = (code.strip(), output)


add(
    "python",
    "recursive factorial",
    """def factorial(n):
    return 1 if n < 2 else n * factorial(n - 1)
print(factorial(6))""",
    "720",
)
add(
    "python",
    "run length encoding",
    """def encode(text):
    out = []
    for c in text:
        if out and out[-1][0] == c:
            out[-1][1] += 1
        else:
            out.append([c, 1])
    return out
print(encode("aaabb"))""",
    "[['a', 3], ['b', 2]]",
)
add(
    "python",
    "matrix trace",
    """def trace(rows):
    return sum(row[i] for i, row in enumerate(rows))
print(trace([[4, 8], [2, 7]]))""",
    "11",
)
add(
    "python",
    "population variance",
    """def variance(a):
    mean = sum(a) / len(a)
    return sum((v - mean) ** 2 for v in a) / len(a)
print(variance([1, 3, 5, 7]))""",
    "5.0",
)
add(
    "javascript",
    "unique words",
    """const unique = text => [...new Set(text.toLowerCase().split(" "))];
console.log(unique("A b a").join(","));""",
    "a,b",
)
add(
    "javascript",
    "group counts",
    """function tally(values) {
  const out = new Map();
  for (const value of values) out.set(value, 1 + (out.get(value) || 0));
  return out;
}
console.log(tally([4,2,4,4]).get(4));""",
    "3",
)
add(
    "javascript",
    "promise batches",
    """async function batches(jobs, size) {
  const out = [];
  for (let i = 0; i < jobs.length; i += size) {
    out.push(...await Promise.all(jobs.slice(i,i+size).map(job => job())));
  }
  return out;
}
batches([1,2,3].map(x => async () => x*x), 2).then(a => console.log(a.join(",")));""",
    "1,4,9",
)
add(
    "javascript",
    "shortest hop count",
    """function distance(edges, start, goal) {
  const q = [start], d = new Map([[start, 0]]);
  for (const u of q) {
    if (u === goal) return d.get(u);
    for (const v of edges[u] || []) if (!d.has(v)) {
      d.set(v, d.get(u) + 1);
      q.push(v);
    }
  }
  return -1;
}
console.log(distance([[1,2],[3],[],[]],0,3));""",
    "2",
)
add(
    "typescript",
    "generic partition",
    """function partition<T>(xs:T[], keep:(v:T)=>boolean):[T[],T[]] {
  return [xs.filter(keep),xs.filter(v=>!keep(v))];
}
console.log(JSON.stringify(partition([1,2,3],v=>v%2===0)));""",
    "[[2],[1,3]]",
)
add(
    "typescript",
    "typed reducer",
    """type Op = { kind: "add" | "subtract"; value:number };
function apply(start:number, ops:Op[]):number {
  return ops.reduce((v,op)=>op.kind==="add"?v+op.value:v-op.value,start);
}
console.log(apply(12,[{kind:"subtract",value:5}]));""",
    "7",
)
add(
    "typescript",
    "async rate limiter",
    """function limit<T>(work:(v:T)=>Promise<void>, ms:number) {
  let tail:Promise<void> = Promise.resolve();
  return (v:T) => {
    const task = tail.then(()=>work(v));
    tail = task.catch(()=>{}).then(()=>new Promise<void>(resolve=>setTimeout(resolve,ms)));
    return task;
  };
}
const seen:number[] = [];
const send = limit<number>(async n=>{ seen.push(n); },10);
Promise.all([send(1),send(2),send(3)]).then(()=>console.log(seen.join(",")));""",
    "1,2,3",
)
add(
    "cpp",
    "prefix sums",
    """#include <iostream>
#include <vector>
int main(){
    std::vector<int> a{3,1,8}, prefix{0};
    for(int v:a) prefix.push_back(prefix.back()+v);
    std::cout << prefix[3]-prefix[1];
}""",
    "9",
)
add(
    "cpp",
    "min heap",
    """#include <queue>
#include <iostream>
int main(){
    std::priority_queue<int,std::vector<int>,std::greater<int>> q;
    for(int x:{7,3,5}) q.push(x);
    q.pop();
    std::cout << q.top();
}""",
    "5",
)
add(
    "cpp",
    "interval merging",
    """#include <algorithm>
#include <vector>
#include <iostream>
int main() {
    using P=std::pair<int,int>;
    std::vector<P> intervals{{6,8},{1,4},{3,5}}, merged;
    std::sort(intervals.begin(),intervals.end());
    for(auto [a,b]:intervals) {
        if(merged.empty() || a>merged.back().second) merged.push_back({a,b});
        else merged.back().second=std::max(merged.back().second,b);
    }
    for(auto [a,b]:merged) std::cout<<a<<"-"<<b<<" ";
}""",
    "1-5 6-8",
)
add(
    "cpp",
    "LRU cache",
    """#include <list>
#include <unordered_map>
#include <iostream>
class Cache {
    using List=std::list<std::pair<int,int>>;
    List items;
    std::unordered_map<int,List::iterator> index;
    std::size_t capacity;
public:
    explicit Cache(std::size_t size):capacity(size){}
    int get(int key){
        if(!index.contains(key)) return -1;
        items.splice(items.begin(),items,index.at(key));
        return items.front().second;
    }
    void put(int k,int v){
        if(index.contains(k)) items.erase(index.at(k));
        items.emplace_front(k,v);
        index[k]=items.begin();
        if(items.size()>capacity){
            index.erase(items.back().first);
            items.pop_back();
        }
    }
};
int main(){
    Cache c(2);
    c.put(1,4); c.put(2,5); c.get(1); c.put(3,9);
    std::cout<<c.get(1)<<" "<<c.get(2)<<" "<<c.get(3);
}""",
    "4 -1 9",
)
add(
    "rust",
    "safe division",
    """fn divide(a:i32,b:i32)->Option<i32>{a.checked_div(b)}
fn main(){println!("{:?}",divide(12,0));}""",
    "None",
)
add(
    "rust",
    "word counts",
    """use std::collections::HashMap;
fn main() {
    let mut counts=HashMap::new();
    for word in "red blue red".split_whitespace() {
        *counts.entry(word).or_insert(0usize)+=1;
    }
    println!("{}", counts["red"]);
}""",
    "2",
)
add(
    "rust",
    "balanced brackets",
    """fn balanced(s:&str)->bool {
    let mut stack=Vec::new();
    for c in s.chars() {
        match c {
            '('=>stack.push(')'), '['=>stack.push(']'),
            _=>if stack.pop()!=Some(c){return false;}
        }
    }
    stack.is_empty()
}
fn main(){println!("{}",balanced("([])"));}""",
    "true",
)
add(
    "rust",
    "concurrent parser",
    """use std::thread;
fn main() {
    let chunks=["3 5","7 skip 9"];
    let handles:Vec<_>=chunks.into_iter().map(|chunk|
        thread::spawn(move || chunk.split_whitespace()
            .filter_map(|s| s.parse::<i32>().ok()).sum::<i32>())
    ).collect();
    let sum:i32=handles.into_iter().map(|h| h.join().unwrap()).sum();
    println!("{sum}");
}""",
    "24",
)
add(
    "sql",
    "grouped totals",
    "WITH t(k,v) AS (VALUES ('a',1),('b',4),('a',7)) SELECT k,sum(v) FROM t GROUP BY k ORDER BY k;",
    "a|8\nb|4",
)
add(
    "sql",
    "window running totals",
    "WITH t(id,v) AS (VALUES(1,4),(2,7),(3,-2)) SELECT sum(v) OVER (ORDER BY id ROWS UNBOUNDED PRECEDING) FROM t ORDER BY id;",
    "4\n11\n9",
)
add(
    "sql",
    "ranked partitions",
    "WITH t(k,n) AS (VALUES('x',2),('y',1),('x',9)) SELECT k,n,rank() OVER (PARTITION BY k ORDER BY n DESC) FROM t ORDER BY k,n;",
    "x|2|2\nx|9|1\ny|1|1",
)
add(
    "sql",
    "recursive sequence",
    "WITH RECURSIVE seq(n) AS (VALUES(1) UNION ALL SELECT n+1 FROM seq WHERE n<10) SELECT sum(n) FROM seq;",
    "55",
)
add(
    "html",
    "responsive cards",
    """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Library</title>
<style>main{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr))}article{background:#eef;padding:1rem}</style></head>
<body><main><article>Read</article><article>Review</article></main></body></html>""",
    "structure",
)
add(
    "html",
    "accessible disclosure",
    """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>FAQ</title>
<style>summary{cursor:pointer;padding:1rem}details[open]{background:#edf8f4}</style></head>
<body><main><details><summary>When?</summary>Today</details></main></body></html>""",
    "structure",
)
