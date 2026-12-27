import json, sqlite3, os
from pathlib import Path
HERE=Path(__file__).resolve()
ROOT=HERE.parents[2]
DATA=ROOT/"data"
DB=Path(os.getenv("DATABASE_PATH",str(ROOT/"twiggy.db")))
c=sqlite3.connect(DB); c.execute("PRAGMA foreign_keys=ON")
c.executescript("""
CREATE TABLE IF NOT EXISTS restaurants(id TEXT PRIMARY KEY,name TEXT,city TEXT,cuisine TEXT,description TEXT,lat REAL,lng REAL,rating REAL,open_hours TEXT,is_open INTEGER,price_band INTEGER);
CREATE TABLE IF NOT EXISTS dishes(id TEXT PRIMARY KEY,restaurant_id TEXT REFERENCES restaurants(id),name TEXT,veg_type TEXT,jain_friendly INTEGER,spice_level INTEGER,allergens TEXT,price INTEGER,prep_minutes INTEGER,rating REAL);
""")
restaurants=json.loads((DATA/"restaurants.json").read_text())
dishes=json.loads((DATA/"dishes.json").read_text())
c.executemany("INSERT OR REPLACE INTO restaurants VALUES(?,?,?,?,?,?,?,?,?,?,?)",[(x["id"],x["name"],x["city"],x["cuisine"],x["description"],x["lat"],x["lng"],x["rating"],x["open_hours"],int(x["is_open"]),x["price_band"]) for x in restaurants])
c.executemany("INSERT OR REPLACE INTO dishes VALUES(?,?,?,?,?,?,?,?,?,?)",[(x["id"],x["restaurant_id"],x["name"],x["veg_type"],int(x["jain_friendly"]),x["spice_level"],json.dumps(x["allergens"]),x["price"],x["prep_minutes"],x["rating"]) for x in dishes])
c.commit()
print(f"Imported {len(restaurants)} restaurants and {len(dishes)} dishes into {DB}")
