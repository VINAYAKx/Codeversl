use serde_json::{json, Value as V};
use std::collections::{HashMap, HashSet};
fn jac<T: Eq + std::hash::Hash>(a: &HashSet<T>, b: &HashSet<T>) -> f64 {
    let common = a.intersection(b).count();
    common as f64 / (a.len() + b.len() - common).max(1) as f64
}
pub fn similarity(a: &str, b: &str) -> f64 {
    let grams = |s: &str| {
        s.chars()
            .collect::<Vec<_>>()
            .windows(3)
            .map(|g| g.to_vec())
            .collect()
    };
    jac(
        &a.split_whitespace().collect(),
        &b.split_whitespace().collect(),
    )
    .max(jac(&grams(a), &grams(b)))
}
fn noise(title: &str) -> bool {
    let s = format!(" {} ", title);
    title.starts_with("list of ")
        || title.starts_with("lists of ")
        || s.contains("disambiguation")
        || s.contains("discograph")
        || (s.contains(" season ") && s.contains("transaction"))
}
pub fn rank(a: &V) -> V {
    let mut rng = a["seed"].as_u64().unwrap_or(5);
    let hist = a["history"].as_array().unwrap();
    let lock = a["lock"].as_i64().unwrap_or(0);
    let now = a["now"].as_i64().unwrap();
    let mut count = HashMap::new();
    for h in hist {
        *count.entry(h[1].as_i64().unwrap()).or_insert(0) += 1;
    }
    let mut best = V::Null;
    let mut high = f64::NEG_INFINITY;
    for c in a["candidates"].as_array().unwrap() {
        let title = c["norm"].as_str().unwrap();
        let d = c["domain"].as_i64().unwrap();
        if !(1..=12).contains(&d)
            || noise(title)
            || lock > 0 && lock != d
            || a["cooldown"][d.to_string()].as_i64().unwrap_or(0) > now
        {
            continue;
        }
        if hist.iter().take(4).filter(|h| h[1] == d).count() >= 2 {
            continue;
        }
        if lock == 0 {
            let mut domains = HashSet::from([d]);
            if hist
                .iter()
                .filter(|h| h[2] == 1)
                .take(14)
                .enumerate()
                .any(|(i, h)| {
                    domains.insert(h[1].as_i64().unwrap());
                    domains.len() + 13 - i < 6
                })
            {
                continue;
            }
        }
        let sim = hist
            .iter()
            .map(|h| similarity(title, h[0].as_str().unwrap()))
            .fold(0f64, f64::max);
        if sim >= 0.45 {
            continue;
        }
        rng = rng.wrapping_mul(6364136223846793005).wrapping_add(1);
        let jitter = (rng >> 32) as f64 / 4294967296.0 * 0.1 - 0.05;
        let novelty = 1.0 - (sim - 0.18).abs();
        let scarce = 1.0 / (1 + count.get(&d).copied().unwrap_or(0)) as f64;
        let bridge = c["bridge"].as_f64().unwrap_or(0.0);
        let habit = hist
            .iter()
            .take(15)
            .enumerate()
            .filter(|(_, h)| h[1] == d)
            .map(|(i, _)| 0.8f64.powi(i as i32))
            .sum::<f64>();
        let score = novelty + scarce + bridge - habit - sim + jitter;
        if score > high {
            high = score;
            best = c.clone();
            best["score"] = json!(score);
            best["terms"] = json!({"OptimalNovelty":novelty,"DomainScarcity":scarce,"CrossDomainBridge":bridge,"HabituationPenalty":habit,"SemanticRepetitionPenalty":sim,"FreeWillJitter":jitter});
        }
    }
    best
}
pub fn tick(v: &V) -> V {
    let delta = match v["kind"].as_str() {
        Some("chat") => [15, 6, 16, -10, 8],
        Some("reward") => [35, 9, 1, -4, 16],
        Some("sleep") => [-35, 50, 5, -180, -1000],
        _ => [-4, 1, -2, 6, 18],
    };
    let mut out = v["state"].clone();
    for (i, key) in ["dopamine", "serotonin", "oxytocin", "cortisol", "adenosine"]
        .iter()
        .enumerate()
    {
        let n = out[key].as_i64().unwrap_or(500);
        out[key] = json!((n + delta[i]).clamp(if i == 4 { 100 } else { 0 }, 1000));
    }
    out["sleep_due"] = json!(out["adenosine"].as_i64().unwrap() >= 750);
    out
}
#[test]
fn metric() {
    assert!(similarity("brain science", "brain science") >= 0.45);
    assert!(similarity("cloud", "liquid") < 0.45)
}
#[test]
fn clean() {
    assert!(noise("list of artists"));
    assert!(noise("basketball season transactions"));
    assert!(!noise("star formation"))
}
#[test]
fn fatigue() {
    assert_eq!(
        tick(&json!({"state":{"adenosine":742},"kind":"work"}))["sleep_due"],
        true
    );
}
