from app.store import Store

if __name__ == "__main__":
    with Store() as s:
        print(s.status)
        for t in ["facts", "episodes", "lexicon", "skills"]:
            print(t, s.query("select count(*) from " + t)[0][0])
        print("integrity", s.query("pragma integrity_check")[0][0])
