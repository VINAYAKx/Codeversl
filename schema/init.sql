PRAGMA journal_mode=WAL;
PRAGMA synchronous=FULL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imports(section TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY,title TEXT,summary TEXT,domain INTEGER,source TEXT,concepts TEXT,quarantine TEXT,pinned INTEGER DEFAULT 0,deleted INTEGER DEFAULT 0,revision INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS fact_title ON facts(title);
CREATE VIRTUAL TABLE IF NOT EXISTS fact_search USING fts5(title,summary,content='facts',content_rowid='id');
CREATE TRIGGER IF NOT EXISTS fact_new AFTER INSERT ON facts BEGIN
INSERT INTO fact_search(rowid,title,summary) VALUES(new.id,new.title,new.summary);
END;
CREATE TABLE IF NOT EXISTS episodes(id INTEGER PRIMARY KEY,speaker TEXT,body TEXT,detail TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS episode_search USING fts5(body,content='episodes',content_rowid='id');
CREATE TRIGGER IF NOT EXISTS episode_new AFTER INSERT ON episodes BEGIN
INSERT INTO episode_search(rowid,body) VALUES(new.id,new.body);
END;
CREATE TABLE IF NOT EXISTS lexicon(word TEXT PRIMARY KEY,entry TEXT);
CREATE TABLE IF NOT EXISTS skills(name TEXT PRIMARY KEY,code TEXT,status TEXT,detail TEXT);
CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY,title TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,cid TEXT REFERENCES conversations(id),turn TEXT,role TEXT,body TEXT,UNIQUE(cid,turn,role));
CREATE TABLE IF NOT EXISTS learning_events(id INTEGER PRIMARY KEY,kind TEXT,payload TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS self_thoughts(a INTEGER,b INTEGER,hypothesis TEXT,UNIQUE(a,b));
CREATE TABLE IF NOT EXISTS domain_stats(domain INTEGER PRIMARY KEY,picks INTEGER DEFAULT 0,cooldown INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,norm TEXT UNIQUE,domain INTEGER,free INTEGER,terms TEXT);
CREATE TABLE IF NOT EXISTS lessons(term TEXT PRIMARY KEY,definition TEXT);
PRAGMA user_version=1;
