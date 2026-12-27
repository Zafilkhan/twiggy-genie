import React, { useEffect, useState } from 'react';
import { request } from './services/api';

const CITIES = ['Bengaluru','Mumbai','Delhi','Hyderabad','Chennai','Pune'];
const DIETS = ['veg','jain','eggetarian','nonveg'];

export default function App() {
  const [token,setToken] = useState(localStorage.getItem('twiggy_token') || '');
  const [profile,setProfile] = useState(null);
  const [city,setCity] = useState('Bengaluru');
  const [diet,setDiet] = useState('veg');
  const [allergens,setAllergens] = useState('peanut');
  const [budget,setBudget] = useState('500');
  const [address,setAddress] = useState('');
  const [chatInput,setChatInput] = useState('Find vegetarian food under ₹300');
  const [messages,setMessages] = useState([]);
  const [cart,setCart] = useState({items:[],total:0});
  const [restaurants,setRestaurants] = useState([]);
  const [menu,setMenu] = useState(null);
  const [query,setQuery] = useState('');
  const [preview,setPreview] = useState(null);
  const [order,setOrder] = useState(null);
  const [orderId,setOrderId] = useState('');
  const [tracked,setTracked] = useState(null);
  const [busy,setBusy] = useState(false);
  const [error,setError] = useState('');
  const [highValueAck,setHighValueAck] = useState(false);
  const [authMode,setAuthMode] = useState('demo');
  const [email,setEmail] = useState('');
  const [password,setPassword] = useState('');

  async function refreshCart() { const data=await request('/api/cart',token); setCart(data); return data; }
  async function loadProfile() { const p=await request('/api/profile',token); setProfile(p); setCity(p.city); setDiet(p.diet); setAddress(p.address || ''); }
  useEffect(() => {
    if (!token) return;
    let active = true;
    loadProfile()
      .then(() => active ? refreshCart() : null)
      .catch(e => {
        if (!active) return;
        if (e.status === 401 || /invalid bearer token|bearer token required/i.test(e.message)) {
          localStorage.removeItem('twiggy_token');
          setToken('');
          setProfile(null);
          setCart({items:[],total:0});
          setMessages([]);
          setPreview(null);
          setError('Your previous session expired or is no longer valid. Start a new session.');
        } else setError(e.message);
      });
    return () => { active = false; };
  },[token]);

  useEffect(() => {
    const expireSession = (event) => {
      localStorage.removeItem('twiggy_token');
      setToken('');
      setProfile(null);
      setCart({items:[],total:0});
      setMessages([]);
      setPreview(null);
      setError(event.detail?.message || 'Your session is no longer valid. Please start a new session.');
    };
    window.addEventListener('twiggy:auth-expired', expireSession);
    return () => window.removeEventListener('twiggy:auth-expired', expireSession);
  },[]);

  async function startSession(e) {
    e?.preventDefault(); setBusy(true); setError('');
    try {
      const preferences={diet,allergens:allergens.split(',').map(x=>x.trim()).filter(Boolean),city,budget:Number(budget) || 500};
      let endpoint='/api/eval/token';
      let body=preferences;
      if(authMode==='login') { endpoint='/api/auth/login'; body={email,password}; }
      if(authMode==='signup') { endpoint='/api/auth/signup'; body={...preferences,email,password,address}; }
      const r=await request(endpoint,null,{method:'POST',body:JSON.stringify(body)});
      localStorage.setItem('twiggy_token',r.token); setToken(r.token);
    } catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  function logout() { localStorage.removeItem('twiggy_token'); setToken(''); setProfile(null); setMessages([]); setCart({items:[],total:0}); setPreview(null); }

  async function sendChat(e) {
    e?.preventDefault(); const text=chatInput.trim(); if(!text || busy) return;
    setMessages(v=>[...v,{role:'user',text}]); setChatInput(''); setBusy(true); setError('');
    try {
      const history=messages.slice(-8).map(m=>{
        let content=m.text || '';
        if(m.role==='assistant' && m.tools?.length) {
          const previewCall=m.tools.find(t=>t.tool==='preview_order' && t.result && !t.result.error);
          if(previewCall) {
            const p=previewCall.result;
            content += `\\n[Verified pending order preview: confirmation_id=${p.confirmation_id}; total=₹${p.total}; address=${p.address}; high_value=${!!p.high_value}. Only use this preview if the user explicitly confirms it.]`;
          }
          const placedCall=m.tools.find(t=>t.tool==='place_order' && t.result && !t.result.error);
          if(placedCall) content += `\\n[Verified placed order: ${JSON.stringify(placedCall.result)}]`;
        }
        return {role:m.role,content};
      });
      const r=await request('/api/agent/chat',token,{method:'POST',body:JSON.stringify({message:text,history, address:address.trim()})});
      setMessages(v=>[...v,{role:'assistant',text:r.reply,tools:r.tool_calls || [],mode:r.mode}]);
      if(r.cart) setCart(r.cart); else await refreshCart();
      const previewCall=(r.tool_calls || []).find(x=>x.tool==='preview_order' && x.result && !x.result.error);
      if(previewCall) { setPreview(previewCall.result); setHighValueAck(false); }
    } catch(e) { setError(e.message); }
    finally { setBusy(false); }
  }
  async function searchRestaurants(e) {
    e?.preventDefault(); setBusy(true); setError('');
    try { const r=await request(`/api/restaurants?query=${encodeURIComponent(query)}&city=${encodeURIComponent(city)}`,token); setRestaurants(r.restaurants || []); setMenu(null); }
    catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  async function openMenu(id) { setBusy(true); setError(''); try { setMenu(await request(`/api/restaurants/${id}/menu`,token)); } catch(e) { setError(e.message); } finally { setBusy(false); } }
  async function addDish(id) { setBusy(true); setError(''); try { setCart(await request('/api/cart/items',token,{method:'POST',body:JSON.stringify({dish_id:id,quantity:1})})); setPreview(null); } catch(e) { setError(e.message); } finally { setBusy(false); } }
  async function removeDish(id) { setBusy(true); try { setCart(await request(`/api/cart/items/${id}`,token,{method:'DELETE'})); setPreview(null); } catch(e) { setError(e.message); } finally { setBusy(false); } }
  async function updateDish(id,quantity) {
    if(quantity<1) return removeDish(id);
    setBusy(true); setError('');
    try { setCart(await request(`/api/cart/items/${id}`,token,{method:'PUT',body:JSON.stringify({quantity})})); setPreview(null); }
    catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  async function makePreview() { setBusy(true); setError(''); setHighValueAck(false); try { setPreview(await request('/api/orders/preview',token,{method:'POST',body:JSON.stringify({address})})); } catch(e) { setError(e.message); } finally { setBusy(false); } }
  async function placeOrder() {
    if(preview?.high_value && !highValueAck) { setError('Please separately approve this order above ₹2,000.'); return; }
    setBusy(true); setError('');
    try { await request('/api/orders/approve',token,{method:'POST',body:JSON.stringify({confirmation_id:preview.confirmation_id,high_value_approved:!!preview.high_value && highValueAck})}); const r=await request('/api/orders/place',token,{method:'POST',body:JSON.stringify({confirmation_id:preview.confirmation_id})}); setOrder(r); setOrderId(r.order_id); setPreview(null); await refreshCart(); }
    catch(e) { setError(e.message); } finally { setBusy(false); }
  }
  async function trackOrder(e) { e?.preventDefault(); setBusy(true); setError(''); try { setTracked(await request(`/api/orders/${encodeURIComponent(orderId)}`,token)); } catch(e) { setError(e.message); setTracked(null); } finally { setBusy(false); } }
  async function advanceStatus() { setBusy(true); setError(''); try { await request('/api/simulator/tick',token,{method:'POST',body:JSON.stringify({})}); await trackOrder(); } catch(e) { setError(e.message); } finally { setBusy(false); } }
  async function cancelTracked() { setBusy(true); setError(''); try { const r=await request(`/api/orders/${encodeURIComponent(tracked.id)}/cancel`,token,{method:'POST',body:JSON.stringify({})}); setTracked({...tracked,...r}); } catch(e) { setError(e.message); } finally { setBusy(false); } }

  if(!token) return <main className="login"><form className="panel login-panel" onSubmit={startSession}>
    <div className="brand">🍲 Twiggy <span>Genie</span></div><h1>Your food, your way.</h1><p className="muted">Discover food, manage your cart and order with AI assistance. Your diet and allergen preferences are enforced by the backend.</p>
    <div className="auth-tabs">
      <button type="button" className={authMode==='demo'?'auth-tab active':'auth-tab'} onClick={()=>setAuthMode('demo')}>Demo</button>
      <button type="button" className={authMode==='signup'?'auth-tab active':'auth-tab'} onClick={()=>setAuthMode('signup')}>Create account</button>
      <button type="button" className={authMode==='login'?'auth-tab active':'auth-tab'} onClick={()=>setAuthMode('login')}>Log in</button>
    </div>
    {authMode!=='demo'&&<><label>Email<input type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></label><label>Password<input type="password" required minLength="8" value={password} onChange={e=>setPassword(e.target.value)} placeholder="At least 8 characters"/></label></>}
    {authMode!=='login'&&<><label>City<select value={city} onChange={e=>setCity(e.target.value)}>{CITIES.map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Diet<select value={diet} onChange={e=>setDiet(e.target.value)}>{DIETS.map(x=><option key={x}>{x}</option>)}</select></label>
    <label>Allergens (comma-separated)<input value={allergens} onChange={e=>setAllergens(e.target.value)} placeholder="peanut, dairy" /></label>
    <label>Default budget (₹)<input type="number" min="1" value={budget} onChange={e=>setBudget(e.target.value)} /></label></>}
    {authMode==='signup'&&<label>Delivery address<input value={address} onChange={e=>setAddress(e.target.value)} placeholder="House, street, city" /></label>}
    <button disabled={busy}>{busy?'Please wait…':authMode==='login'?'Log in':authMode==='signup'?'Create account':'Start demo ordering'}</button>{error&&<p className="error">{error}</p>}
  </form></main>;

  return <main className="layout">
    <header><div><div className="brand">🍲 Twiggy <span>Genie</span></div><small>AI food ordering · {profile?.city || city} · {profile?.diet || diet}</small></div><div className="header-actions"><span className="status-dot">● Online</span><button className="ghost" onClick={logout}>Log out</button></div></header>
    <section className="hero"><div><p className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</p><h1>What are you craving today?</h1><p>Ask naturally. Genie searches menus, respects your preferences and waits for your approval before ordering.</p></div><div className="hero-art">🥗</div></section>
    <section className="content">
      <div className="left-column">
        <div className="panel chat"><div className="section-head"><div><h2>Chat with Genie</h2><p className="muted">Try “Find spicy paneer under ₹300”</p></div><span className="ai-pill">✦ AI assistant</span></div>
          <div className="messages">{messages.length===0&&<div className="welcome"><span>👋</span><b>Hi! I'm Twiggy Genie.</b><p>Tell me what you feel like eating, and I'll find options that match your preferences.</p></div>}
            {messages.map((m,i)=><article className={m.role} key={i}><b>{m.role==='user'?'You':'Genie'}</b><p>{m.text}</p>{m.tools?.length>0&&<details><summary>Tool activity · {m.tools.length}</summary>{m.tools.map((t,j)=><div className="tool-row" key={j}><code>{t.tool}</code><span className={t.status==='error'?'error':'success'}>{t.status}</span><pre>{JSON.stringify(t.result ?? t.arguments ?? {},null,2)}</pre></div>)}</details>}</article>)}
            {busy&&<div className="typing">Genie is thinking…</div>}
          </div>
          <form className="composer" onSubmit={sendChat}><input value={chatInput} onChange={e=>setChatInput(e.target.value)} placeholder="Ask for a dish, cuisine, or restaurant…"/><button disabled={busy || !chatInput.trim()}>Send ↗</button></form>
          <div className="quick-prompts">{['Find vegetarian food','Show my cart','Find pizza under ₹400'].map(x=><button className="chip" key={x} onClick={()=>setChatInput(x)}>{x}</button>)}</div>
        </div>
        <div className="panel discover"><div className="section-head"><div><h2>Explore restaurants</h2><p className="muted">Browse the local dataset directly.</p></div></div>
          <form className="searchbar" onSubmit={searchRestaurants}><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search restaurant or cuisine"/><button disabled={busy}>Search</button></form>
          {restaurants.length>0&&<div className="restaurant-grid">{restaurants.map(r=><div className="restaurant-card" key={r.id}><div className="restaurant-emoji">🍽️</div><b>{r.name}</b><small>{r.cuisine} · ⭐ {r.rating}</small><small>{r.city} · {r.is_open?'Open':'Closed'}</small><button className="secondary" onClick={()=>openMenu(r.id)}>View menu</button></div>)}</div>}
          {menu&&<div className="menu-list"><div className="section-head"><h3>{menu.restaurant.name} menu</h3><button className="ghost" onClick={()=>setMenu(null)}>Close</button></div>{menu.dishes.map(d=><div className="dish-row" key={d.id}><div><b>{d.name}</b><small>₹{d.price} · {d.veg_type} · {d.prep_minutes} min · {d.allergens?.length?`Allergens: ${d.allergens.join(', ')}`:'No listed allergens'} · {d.safety_reason}</small></div><button className="secondary" disabled={!d.eligible} onClick={()=>addDish(d.id)}>Add</button></div>)}</div>}
        </div>
      </div>
      <aside className="right-column">
        <div className="panel cart"><div className="section-head"><div><h2>Your cart</h2><p className="muted">{cart.items.length} item(s)</p></div><span className="cart-icon">🛍️</span></div>
          {cart.items.length===0?<div className="empty-cart"><span>🧺</span><p>Your cart is empty.</p><small>Add dishes from chat or restaurant menus.</small></div>:cart.items.map(x=><div className="cartitem" key={x.id}><div><b>{x.name}</b><small>{x.restaurant_name} · ₹{x.price} each</small><div className="quantity-control"><button type="button" aria-label="Decrease quantity" onClick={()=>updateDish(x.id,x.quantity-1)} disabled={busy}>−</button><span>{x.quantity}</span><button type="button" aria-label="Increase quantity" onClick={()=>updateDish(x.id,x.quantity+1)} disabled={busy||x.quantity>=20}>+</button><button className="text-button" onClick={()=>removeDish(x.id)} disabled={busy}>Remove</button></div></div><b>₹{x.line_total}</b></div>)}
          <div className="total"><span>Subtotal</span><b>₹{cart.total}</b></div><label className="address-label">Delivery address<input value={address} onChange={e=>setAddress(e.target.value)} placeholder="Enter delivery address" /></label>
          <button className="primary full" disabled={!cart.items.length||busy} onClick={makePreview}>Review order</button>
          {preview&&<div className="preview"><h3>Review before placing</h3><div className="preview-items">{preview.items.map(x=><div key={x.id}><span>{x.name} × {x.quantity}</span><b>₹{x.line_total}</b></div>)}</div><p>Delivery: {preview.address}</p><div className="total"><b>Total</b><b>₹{preview.total}</b></div>{preview.high_value&&<label className="approval"><input type="checkbox" checked={highValueAck} onChange={e=>setHighValueAck(e.target.checked)}/> I explicitly approve this order above ₹2,000.</label>}<p className="muted">Confirmation expires in 5 minutes. Any cart change requires a new preview.</p><button className="primary full" onClick={placeOrder} disabled={busy || (preview.high_value&&!highValueAck)}>Yes, place order</button><button className="ghost full" onClick={()=>setPreview(null)}>Cancel preview</button></div>}
          {order&&<div className="order-success"><b>✓ Order placed</b><p>{order.order_id} · ₹{order.total}</p><small>Current status: {order.status}</small></div>}
        </div>
        <div className="panel tracking"><h2>Track an order</h2><form className="searchbar" onSubmit={trackOrder}><input value={orderId} onChange={e=>setOrderId(e.target.value)} placeholder="Enter order ID"/><button disabled={busy||!orderId}>Track</button></form>{tracked&&<div className="tracked"><b>{tracked.status}</b><p>Order {tracked.id} · ₹{tracked.total}</p><small>{tracked.address}</small><div className="status-steps">{['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'].map((s,i)=><span className={['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'].indexOf(tracked.status)>=i?'done':''} key={s}>{s.replaceAll('_',' ')}</span>)}</div><div className="tracking-actions">{!['DELIVERED','CANCELLED','OUT_FOR_DELIVERY'].includes(tracked.status)&&<button className="secondary" onClick={cancelTracked} disabled={busy}>Cancel order</button>}<button className="ghost" onClick={advanceStatus} disabled={busy||['DELIVERED','CANCELLED'].includes(tracked.status)}>Advance demo status</button></div></div>}</div>
        <div className="safety-note">🛡️ <span><b>Safety first</b><small>Dietary restrictions and allergens are checked by the commerce backend. Restaurant descriptions are treated as untrusted content.</small></span></div>
      </aside>
    </section>
    {error&&<div className="toast-error" role="alert">{error}<button onClick={()=>setError('')}>×</button></div>}
    <footer>Twiggy Genie · Local demo ordering system · Never places an order without confirmation.</footer>
  </main>;
}
