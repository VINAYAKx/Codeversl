use rusqlite::{params_from_iter, types::Value as D, Connection};
use serde_json::{json, Value as V};
use std::{
    io::{self, BufRead, Write},
    sync::mpsc::{self, RecvTimeoutError},
    thread,
    time::{Duration, Instant},
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
fn value(x: &V) -> D {
    match x {
        V::Null => D::Null,
        V::Bool(b) => D::Integer(*b as i64),
        V::String(s) => D::Text(s.clone()),
        V::Number(n) => n
            .as_i64()
            .map(D::Integer)
            .unwrap_or_else(|| D::Real(n.as_f64().unwrap())),
        _ => D::Text(x.to_string()),
    }
}
fn sql(db: &Connection, cmd: &V) -> Result<V> {
    let mut stmt = db.prepare_cached(cmd[0].as_str().ok_or("bad SQL")?)?;
    let args = params_from_iter(cmd[1].as_array().ok_or("bad parameters")?.iter().map(value));
    let n = stmt.column_count();
    if n == 0 {
        return Ok(json!(stmt.execute(args)?));
    }
    let mut result = vec![];
    let mut rows = stmt.query(args)?;
    while let Some(row) = rows.next()? {
        let mut out = vec![];
        for i in 0..n {
            out.push(match row.get::<_, D>(i)? {
                D::Text(s) => json!(s),
                D::Integer(v) => json!(v),
                D::Real(v) => json!(v),
                _ => V::Null,
            })
        }
        result.push(out)
    }
    Ok(json!(result))
}
fn call(db: &mut Connection, q: &V) -> Result<V> {
    let arg = &q["arg"];
    Ok(match q["op"].as_str().unwrap_or_default() {
        "hello" => json!({"engine":"Rust","wal":true,"fts5":true,"v":1}),
        "query" => sql(db, arg)?,
        "batch" => {
            let tx = db.transaction()?;
            let mut n = 0;
            for stmt in arg.as_array().ok_or("invalid batch")? {
                sql(&tx, stmt)?;
                n += 1
            }
            tx.commit()?;
            json!(n)
        }
        "rank" => brain_core::rank(arg),
        "tick" => brain_core::tick(arg),
        _ => return Err("unknown operation".into()),
    })
}
fn main() -> Result<()> {
    let path = std::env::args().nth(1).ok_or("database path required")?;
    let lock = std::fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .write(true)
        .open(format!("{path}.owner"))?;
    lock.try_lock()?;
    let mut db = Connection::open(&path)?;
    db.busy_timeout(Duration::from_secs(5))?;
    db.execute_batch(include_str!("../../schema/init.sql"))?;
    let (tx, rx) = mpsc::sync_channel(16);
    thread::spawn(move || {
        for line in io::stdin().lock().lines().map_while(|r| r.ok()) {
            if tx.send(line).is_err() {
                break;
            }
        }
    });
    let mut interval = Duration::from_secs(60);
    let mut due = Instant::now() + interval;
    let mut paused = true;
    let mut active = false;
    loop {
        match rx.recv_timeout(Duration::from_millis(25)) {
            Ok(line) => {
                let q: V = serde_json::from_str(&line)?;
                let answer = match q["op"].as_str() {
                    Some("stop") => break,
                    Some("clock") => {
                        paused = q["arg"]["paused"].as_bool().unwrap_or(true);
                        active = q["arg"]["active"].as_bool().unwrap_or(false);
                        interval = Duration::from_millis(
                            q["arg"]["ms"]
                                .as_u64()
                                .unwrap_or(60000)
                                .clamp(100, 86400000),
                        );
                        due = Instant::now() + interval;
                        Ok(json!(true))
                    }
                    _ => call(&mut db, &q),
                };
                println!(
                    "{}",
                    match answer {
                        Ok(v) => json!({"id":q["id"],"result":v}),
                        Err(e) => json!({"id":q["id"],"error":e.to_string()}),
                    }
                );
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => break,
        }
        if !paused && !active && Instant::now() >= due {
            println!("{}", json!({"event":"ready"}));
            due = Instant::now() + interval
        }
        io::stdout().flush()?;
    }
    Ok(())
}
#[test]
fn store() -> Result<()> {
    let mut db = Connection::open_in_memory()?;
    db.execute_batch(include_str!("../../schema/init.sql"))?;
    call(
        &mut db,
        &json!({"op":"batch","arg":[["insert into facts(title,summary) values(?,?)",["Light","Photon"]]]}),
    )?;
    assert_eq!(
        sql(
            &db,
            &json!([
                "select title from fact_search where fact_search match ?",
                ["photon"]
            ])
        )?,
        json!([["Light"]])
    );
    Ok(())
}
