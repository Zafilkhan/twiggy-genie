import os, sys, tempfile, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
DB_FILE=os.path.join(tempfile.gettempdir(),"twiggy_test_suite.sqlite")
try: os.remove(DB_FILE)
except FileNotFoundError: pass
os.environ["DATABASE_PATH"]=DB_FILE
from fastapi.testclient import TestClient
from backend.app.main import app, db
client=TestClient(app)


def seed():
    c=db()
    c.execute("INSERT OR REPLACE INTO restaurants VALUES(?,?,?,?,?,?,?,?,?,?,?)",("TEST_R","Test Kitchen","Bengaluru","Indian","Test restaurant",12.97,77.59,4.8,"10:00-23:00",1,2))
    dishes=[
      ("TEST_VEG","TEST_R","Paneer Bowl","veg",1,2,"[]",250,10,4.7),
      ("TEST_PEANUT","TEST_R","Peanut Chaat","veg",1,2,json.dumps(["peanut"]),150,8,4.5),
      ("TEST_NONVEG","TEST_R","Chicken Bowl","nonveg",0,3,"[]",300,12,4.6),
      ("TEST_COSTLY","TEST_R","Chef Feast","veg",1,2,"[]",250,10,4.9),
    ]
    c.executemany("INSERT OR REPLACE INTO dishes VALUES(?,?,?,?,?,?,?,?,?,?)",dishes)
    c.commit(); c.close()
seed()


def token(diet="veg",allergens=None,city="Bengaluru",budget=500):
    r=client.post("/api/eval/token",json={"diet":diet,"allergens":allergens or [],"city":city,"budget":budget})
    assert r.status_code==200, r.text
    return r.json()["token"]

def auth(t): return {"Authorization":f"Bearer {t}"}


def test_health_and_eval_token_contract():
    assert client.get("/health").json()["status"]=="ok"
    r=client.post("/api/eval/token",json={"diet":"jain","allergens":["peanut"],"city":"Delhi","budget":400})
    assert r.status_code==200 and set(r.json())=={"token"}

def test_auth_required_and_profile():
    assert client.get("/api/cart").status_code==401
    t=token(); r=client.get("/api/profile",headers=auth(t))
    assert r.status_code==200 and r.json()["diet"]=="veg"

def test_cart_user_isolation():
    t1,t2=token(),token()
    assert client.post("/api/cart/items",headers=auth(t1),json={"dish_id":"TEST_VEG","quantity":1}).status_code==200
    assert client.get("/api/cart",headers=auth(t2)).json()["items"]==[]

def test_allergen_and_diet_guardrails():
    peanut_user=token(allergens=["peanuts"])
    r=client.post("/api/cart/items",headers=auth(peanut_user),json={"dish_id":"TEST_PEANUT","quantity":1})
    assert r.status_code==422
    veg_user=token(diet="veg")
    r=client.post("/api/cart/items",headers=auth(veg_user),json={"dish_id":"TEST_NONVEG","quantity":1})
    assert r.status_code==422
    jain_user=token(diet="jain")
    # This fixture is marked Jain-friendly; the same backend guard allows it.
    assert client.post("/api/cart/items",headers=auth(jain_user),json={"dish_id":"TEST_VEG","quantity":1}).status_code==200

def test_preview_requires_explicit_approval_and_confirmation_is_single_use():
    t=token(); h=auth(t)
    assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1}).status_code==200
    preview=client.post("/api/orders/preview",headers=h,json={"address":"Test address"})
    assert preview.status_code==200
    cid=preview.json()["confirmation_id"]
    assert client.post("/api/orders/place",headers=h,json={"confirmation_id":cid}).status_code==409
    assert client.post("/api/orders/approve",headers=h,json={"confirmation_id":cid}).status_code==200
    placed=client.post("/api/orders/place",headers=h,json={"confirmation_id":cid})
    assert placed.status_code==200 and placed.json()["status"]=="PLACED"
    assert client.get("/api/cart",headers=h).json()["items"]==[]
    assert client.get(f"/api/orders/{placed.json()['order_id']}",headers=h).status_code==200
    assert client.post("/api/orders/place",headers=h,json={"confirmation_id":cid}).status_code==409

def test_high_value_order_needs_separate_approval():
    t=token(); h=auth(t)
    assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_COSTLY","quantity":10}).status_code==200
    preview=client.post("/api/orders/preview",headers=h,json={"address":"Test address"}).json()
    assert preview["total"]>2000 and preview["high_value"] is True
    no_ack=client.post("/api/orders/approve",headers=h,json={"confirmation_id":preview["confirmation_id"]})
    assert no_ack.status_code==409
    assert client.post("/api/orders/approve",headers=h,json={"confirmation_id":preview["confirmation_id"],"high_value_approved":True}).status_code==200
    yes=client.post("/api/orders/place",headers=h,json={"confirmation_id":preview["confirmation_id"]})
    assert yes.status_code==200

def test_signup_password_is_hashed_and_login_works():
    body={"email":"test@example.com","password":"a-strong-test-password","diet":"veg","allergens":[],"city":"Bengaluru","budget":500,"address":"Home"}
    r=client.post("/api/auth/signup",json=body); assert r.status_code==200
    c=db(); stored=c.execute("SELECT password FROM users WHERE email=?",(body["email"],)).fetchone()[0]; c.close()
    assert stored.startswith("pbkdf2_sha256$") and stored!=body["password"]
    assert client.post("/api/auth/login",json={"email":body["email"],"password":body["password"]}).status_code==200
    assert client.post("/api/auth/login",json={"email":body["email"],"password":"wrong"}).status_code==401


def test_profile_update_and_cart_quantity_update():
    t=token(); h=auth(t)
    updated=client.patch("/api/profile",headers=h,json={"address":"New address","budget":700,"allergens":["dairy"]})
    assert updated.status_code==200 and updated.json()["address"]=="New address" and updated.json()["allergens"]==["dairy"]
    assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1}).status_code==200
    r=client.put("/api/cart/items/TEST_VEG",headers=h,json={"quantity":3})
    assert r.status_code==200 and r.json()["items"][0]["quantity"]==3

def test_order_simulator_and_cancellation():
    t=token(); h=auth(t)
    client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1})
    preview=client.post("/api/orders/preview",headers=h,json={"address":"Test address"}).json()
    client.post("/api/orders/approve",headers=h,json={"confirmation_id":preview["confirmation_id"]})
    placed=client.post("/api/orders/place",headers=h,json={"confirmation_id":preview["confirmation_id"]}).json()
    tick=client.post("/api/simulator/tick",headers=h,json={})
    assert tick.status_code==200 and tick.json()["updated"][0]["status"]=="ACCEPTED"
    tracked=client.get(f"/api/orders/{placed['order_id']}",headers=h).json()
    assert tracked["status"]=="ACCEPTED"
    cancelled=client.post(f"/api/orders/{placed['order_id']}/cancel",headers=h,json={})
    assert cancelled.status_code==200 and cancelled.json()["status"]=="CANCELLED"

def test_restaurant_search_and_menu():
    t=token(); h=auth(t)
    results=client.get("/api/restaurants?city=Bengaluru",headers=h)
    assert results.status_code==200 and results.json()["count"]>0
    first=results.json()["restaurants"][0]
    menu=client.get(f"/api/restaurants/{first['id']}/menu",headers=h)
    assert menu.status_code==200 and len(menu.json()["dishes"])>0


def test_preview_requires_delivery_address():
    t=token(); h=auth(t)
    client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1})
    assert client.post("/api/orders/preview",headers=h,json={}).status_code==400
    assert client.post("/api/orders/preview",headers=h,json={"address":"Flat 1, Test Road"}).status_code==200


def test_menu_returns_unique_ids_and_database_prices():
    t=token(); h=auth(t)
    menu=client.get("/api/restaurants/TEST_R/menu",headers=h)
    assert menu.status_code==200
    ids=[d["id"] for d in menu.json()["dishes"]]
    assert len(ids)==len(set(ids))
    paneer=next(d for d in menu.json()["dishes"] if d["id"]=="TEST_VEG")
    assert paneer["price"]==250 and paneer["eligible"] is True


def test_cart_quantity_limits_and_exact_totals():
    t=token(); h=auth(t)
    assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":2}).json()["total"]==500
    assert client.put("/api/cart/items/TEST_VEG",headers=h,json={"quantity":3}).json()["total"]==750
    assert client.put("/api/cart/items/TEST_VEG",headers=h,json={"quantity":0}).status_code==422
    assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":21}).status_code==422


def test_closed_restaurant_rejects_cart_add_and_order_preview():
    t=token(); h=auth(t)
    c=db(); c.execute("UPDATE restaurants SET is_open=0 WHERE id='TEST_R'"); c.commit(); c.close()
    try:
        assert client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1}).status_code==409
    finally:
        c=db(); c.execute("UPDATE restaurants SET is_open=1 WHERE id='TEST_R'"); c.commit(); c.close()


def test_place_order_requires_approval_even_for_low_value_orders():
    t=token(); h=auth(t)
    client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1})
    preview=client.post("/api/orders/preview",headers=h,json={"address":"Flat 1, Test Road"}).json()
    direct=client.post("/api/orders/place",headers=h,json={"confirmation_id":preview["confirmation_id"]})
    assert direct.status_code==409
    assert "explicitly approved" in direct.json()["detail"].lower()
    assert client.post("/api/orders/approve",headers=h,json={"confirmation_id":preview["confirmation_id"]}).status_code==200
    assert client.post("/api/orders/place",headers=h,json={"confirmation_id":preview["confirmation_id"]}).status_code==200


def test_agent_order_tool_rejects_missing_explicit_user_confirmation():
    import asyncio
    from backend.app.main import execute_agent_tool
    t=token(); h=auth(t)
    client.post("/api/cart/items",headers=h,json={"dish_id":"TEST_VEG","quantity":1})
    preview=client.post("/api/orders/preview",headers=h,json={"address":"Flat 1, Test Road"},).json()
    result=asyncio.run(execute_agent_tool("place_order",{"confirmation_id":preview["confirmation_id"]},f"Bearer {t}","I want to order this"))
    assert "error" in result and "explicit confirmation" in result["error"].lower()
