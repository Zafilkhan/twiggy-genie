import os
from contextvars import ContextVar
import httpx
from starlette.types import ASGIApp, Scope, Receive, Send
from mcp.server.fastmcp import FastMCP

API=os.getenv("COMMERCE_API_URL","http://127.0.0.1:8000")
MCP_PORT=int(os.getenv("MCP_PORT","8001"))
_current_bearer: ContextVar[str] = ContextVar("twiggy_bearer",default="")

class BearerMiddleware:
    """Capture bearer token from each HTTP request in an async-context-local variable."""
    def __init__(self,app:ASGIApp): self.app=app
    async def __call__(self,scope:Scope,receive:Receive,send:Send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        headers={k.decode().lower():v.decode() for k,v in scope.get("headers",[])}
        auth=headers.get("authorization","")
        if not auth.startswith("Bearer "):
            body=b'{"error":"Bearer token required"}'
            await send({"type":"http.response.start","status":401,"headers":[(b"content-type",b"application/json"),(b"content-length",str(len(body)).encode())]})
            await send({"type":"http.response.body","body":body})
            return
        marker=_current_bearer.set(auth)
        try: await self.app(scope,receive,send)
        finally: _current_bearer.reset(marker)

def headers():
    token=_current_bearer.get()
    if not token: raise ValueError("Bearer token required")
    return {"Authorization":token}
async def call(method,path,body=None,params=None):
    async with httpx.AsyncClient(timeout=20) as client:
        r=await client.request(method,API+path,headers=headers(),json=body,params=params)
        if r.is_error: raise ValueError(f"Commerce API {r.status_code}: {r.text}")
        return r.json()

mcp=FastMCP("Twiggy Genie",stateless_http=True,json_response=True,host="0.0.0.0",port=MCP_PORT,streamable_http_path="/mcp")
@mcp.tool()
async def search_restaurants(city:str="",cuisine:str="",min_rating:float=0,query:str="",veg:bool=False,max_price:int=0,max_eta:int=0)->dict:
    """Search restaurants; results are scoped to the authenticated user's city by default."""
    return await call("GET","/api/restaurants",params={k:v for k,v in {"city":city or None,"cuisine":cuisine or None,"min_rating":min_rating or None,"query":query or None,"veg":veg if veg else None,"max_price":max_price or None,"max_eta":max_eta or None}.items() if v is not None})
@mcp.tool()
async def get_menu(restaurant_id:str)->dict:
    """Get a restaurant menu using its stable ID, for example R001."""
    return await call("GET",f"/api/restaurants/{restaurant_id}/menu")
@mcp.tool()
async def add_to_cart(dish_id:str,quantity:int=1)->dict:
    """Add a dish to the authenticated user's cart; diet and allergen rules are enforced by the backend."""
    return await call("POST","/api/cart/items",{"dish_id":dish_id,"quantity":quantity})
@mcp.tool()
async def view_cart()->dict:
    """View the authenticated user's cart."""
    return await call("GET","/api/cart")
@mcp.tool()
async def preview_order(address:str="")->dict:
    """Validate the cart and create a short-lived confirmation ID."""
    return await call("POST","/api/orders/preview",{"address":address or None})
@mcp.tool()
async def place_order(confirmation_id:str,high_value_approved:bool=False)->dict:
    """Place the current preview only after the user explicitly confirms it. For totals above ₹2,000, high_value_approved must be true only after separate explicit user approval."""
    await call("POST","/api/orders/approve",{"confirmation_id":confirmation_id,"high_value_approved":high_value_approved})
    return await call("POST","/api/orders/place",{"confirmation_id":confirmation_id,"high_value_approved":high_value_approved})
@mcp.tool()
async def track_order(order_id:str)->dict:
    """Track an order belonging to the authenticated user."""
    return await call("GET",f"/api/orders/{order_id}")
@mcp.tool()
async def cancel_order(order_id:str)->dict:
    """Cancel an eligible order belonging to the authenticated user."""
    return await call("POST",f"/api/orders/{order_id}/cancel",{})

# Use the SDK's Streamable HTTP ASGI application and add per-request bearer middleware.
app=BearerMiddleware(mcp.streamable_http_app())
if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="0.0.0.0",port=MCP_PORT)
