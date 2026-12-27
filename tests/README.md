Run from the project root after installing `backend/requirements.txt` and `mcp_server/requirements.txt`:

```cmd
pip install pytest
pytest -q
```

The automated API tests cover authentication, per-user cart isolation, profile updates, restaurant/menu lookup, dietary and allergen guardrails, delivery-address validation, cart quantity updates, preview expiry/single-use/approval rules, the extra approval required above ₹2,000, order tracking, simulator progression, cancellation and password hashing.

For a live MCP transport/tool check, start the MCP server and use MCP Inspector or your target MCP client against `http://127.0.0.1:8001/mcp`, passing `Authorization: Bearer <token>`. Before calling `place_order`, the client must obtain explicit approval through `POST /api/orders/approve`; orders above ₹2,000 need `high_value_approved: true` in that approval request.
