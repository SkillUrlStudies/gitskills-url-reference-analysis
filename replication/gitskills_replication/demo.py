"""Generate tiny local Parquet tables from the readable synthetic fixture."""
from .common import ROOT, read, connect
from tempfile import TemporaryDirectory

SCHEMAS = {
    "artifacts":"repo_full_name VARCHAR,path VARCHAR,file_sha VARCHAR,dedup_primary INTEGER,content_fetched INTEGER,content_sha_ok INTEGER,content VARCHAR",
    "artifact_siblings":"repo_full_name VARCHAR,artifact_path VARCHAR,entry_name VARCHAR,entry_type VARCHAR,entry_size INTEGER,content_fetched INTEGER,content VARCHAR",
    "labels":"repo VARCHAR,url VARCHAR,level INTEGER",
}


def fixture(cfg,out):
    inputs = out/"fixture"
    data = read(ROOT/"tests/fixtures/demo.json")
    with TemporaryDirectory(dir=out) as tmp,connect(cfg,tmp) as db:
        for table,schema in SCHEMAS.items():
            path = inputs/("data/"+table+"/part.parquet" if table!="labels" else "labels.parquet")
            path.parent.mkdir(parents=True,exist_ok=True)
            rows = data["siblings" if table=="artifact_siblings" else table]
            db.execute(f"CREATE TABLE {table} ({schema})")
            db.executemany(f"INSERT INTO {table} VALUES ("+",".join("?" for _ in rows[0])+")",rows)
            db.execute(f"COPY {table} TO ? (FORMAT PARQUET)",[str(path)])
    cfg.update(dataset=inputs,labels=inputs/"labels.parquet",workers=min(cfg["workers"],2))
