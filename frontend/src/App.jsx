import React, { useCallback, useEffect, useRef, useState } from 'react'
import { api, ApiError } from './services/api'
import {
  Sparkles, Compass, ShoppingBag, ClipboardList, UserRound, LogOut, Search,
  MapPin, Star, Clock3, Plus, Minus, Send, Leaf, ChefHat, ArrowRight,
  CheckCircle2, CircleAlert, RefreshCw, X, Utensils, ShieldCheck,
  MessageCircle, ChevronRight, PackageCheck
} from 'lucide-react'

const ALLERGENS = ['peanut', 'tree_nut', 'dairy', 'egg', 'gluten', 'shellfish', 'soy']

const NAV = [
  { id: 'assistant', label: 'AI Assistant', icon: Sparkles },
  { id: 'discover', label: 'Discover food', icon: Compass },
  { id: 'orders', label: 'My orders', icon: ClipboardList },
  { id: 'profile', label: 'My profile', icon: UserRound },
]

const money = (n) =>
  `₹${Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`

const friendlyError = (error) =>
  error instanceof ApiError
    ? error.message
    : error?.message || 'Something went wrong. Please try again.'

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem('twiggy_token') || '')

  const [profile, setProfile] = useState(() => {
    try {
      return JSON.parse(sessionStorage.getItem('twiggy_profile') || 'null')
    } catch {
      return null
    }
  })

  const [page, setPage] = useState('assistant')
  const [cartId, setCartId] = useState(() => sessionStorage.getItem('twiggy_cart_id') || '')
  const [cart, setCart] = useState(null)

  const [cartRestaurant, setCartRestaurant] = useState(
    () => sessionStorage.getItem('twiggy_cart_restaurant') || ''
  )

  const [toast, setToast] = useState(null)
  const [busy, setBusy] = useState(false)
  const [preview, setPreview] = useState(null)
  const [showCart, setShowCart] = useState(false)

  const toastTimer = useRef(null)

  const notify = useCallback((message, type = 'success') => {
    setToast({ message, type })

    if (toastTimer.current) {
      window.clearTimeout(toastTimer.current)
    }

    toastTimer.current = window.setTimeout(() => {
      setToast(null)
    }, 3800)
  }, [])

  useEffect(() => {
    return () => {
      if (toastTimer.current) {
        window.clearTimeout(toastTimer.current)
      }
    }
  }, [])

  const clearCartSession = useCallback(() => {
    sessionStorage.removeItem('twiggy_cart_id')
    sessionStorage.removeItem('twiggy_cart_restaurant')

    setCartId('')
    setCart(null)
    setCartRestaurant('')
    setPreview(null)
  }, [])

  // Sync a cart created or updated by the AI with the frontend cart.
  const syncAICart = useCallback(async (activeCartId, shouldClear = false) => {
    if (!activeCartId) {
      if (shouldClear) {
        clearCartSession()
      }
      return
    }

    try {
      const updatedCart = await api.getCart(token, activeCartId)

      setCartId(activeCartId)
      setCart(updatedCart)
      setCartRestaurant('Selected restaurant')
      setPreview(null)

      sessionStorage.setItem('twiggy_cart_id', activeCartId)
      sessionStorage.setItem('twiggy_cart_restaurant', 'Selected restaurant')
    } catch (error) {
      notify(friendlyError(error), 'error')
    }
  }, [token, clearCartSession, notify])

  useEffect(() => {
    if (!token) return

    let active = true

    async function initialize() {
      try {
        const [p, c] = await Promise.all([
          api.profile(token),
          cartId ? api.getCart(token, cartId).catch(() => null) : Promise.resolve(null)
        ])

        if (!active) return

        setProfile(p)
        sessionStorage.setItem('twiggy_profile', JSON.stringify(p))

        if (c) {
          setCart(c)
        } else if (cartId) {
          clearCartSession()
        }
      } catch (error) {
        if (!active) return

        if (error.status === 401) {
          logout()
        } else {
          notify(friendlyError(error), 'error')
        }
      }
    }

    initialize()

    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token])

  async function completeOnboarding(form) {
    setBusy(true)

    try {
      const result = await api.createToken(form)

      sessionStorage.setItem('twiggy_token', result.token)
      sessionStorage.setItem('twiggy_conversation_id', crypto.randomUUID())

      setToken(result.token)

      const p = await api.profile(result.token)

      setProfile(p)
      sessionStorage.setItem('twiggy_profile', JSON.stringify(p))

      notify('Your Twiggy Genie profile is ready.')
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  function logout() {
    sessionStorage.removeItem('twiggy_token')
    sessionStorage.removeItem('twiggy_profile')
    sessionStorage.removeItem('twiggy_cart_id')
    sessionStorage.removeItem('twiggy_cart_restaurant')
    sessionStorage.removeItem('twiggy_conversation_id')
    sessionStorage.removeItem('twiggy_chat_messages')

    setToken('')
    setProfile(null)
    setCart(null)
    setCartId('')
    setCartRestaurant('')
    setPreview(null)
    setShowCart(false)
    setPage('assistant')
  }

  async function addDish(restaurant, dish) {
    if (busy) return

    setBusy(true)

    try {
      let activeCartId = cartId

      if (cart?.items?.length && cart.restaurant_id !== restaurant.id) {
        const ok = window.confirm(
          'Your current cart belongs to another restaurant. Start a new cart?'
        )

        if (!ok) return

        activeCartId = ''

        setCart(null)
        setCartId('')
        setCartRestaurant('')

        sessionStorage.removeItem('twiggy_cart_id')
        sessionStorage.removeItem('twiggy_cart_restaurant')
      }

      if (!activeCartId || !cart || cart.restaurant_id !== restaurant.id) {
        const created = await api.createCart(token, restaurant.id)

        activeCartId = created.id

        setCartId(activeCartId)
        sessionStorage.setItem('twiggy_cart_id', activeCartId)

        setCartRestaurant(restaurant.name)
        sessionStorage.setItem('twiggy_cart_restaurant', restaurant.name)
      }

      const updated = await api.addCartItem(
        token,
        activeCartId,
        dish.id,
        1
      )

      setCart(updated)
      setPreview(null)
      setShowCart(true)

      notify(`${dish.name} added to your cart.`)
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  async function changeQuantity(item, quantity) {
    if (!cartId || busy) return

    setBusy(true)

    try {
      const updated = quantity <= 0
        ? await api.removeCartItem(token, cartId, item.id)
        : await api.updateCartItem(token, cartId, item.id, quantity)

      setCart(updated)
      setPreview(null)

      if (!updated.items?.length) {
        clearCartSession()
      }
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  async function getPreview() {
    if (!cartId || !cart?.items?.length || busy) return

    setBusy(true)

    try {
      const result = await api.previewOrder(token, cartId)

      setPreview(result)
      setShowCart(false)
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  async function confirmOrder({ over2000 = false, budget = false } = {}) {
    if (!preview || !cartId || busy) return

    setBusy(true)

    try {
      const order = await api.placeOrder(token, {
        cart_id: cartId,
        confirmation_id: preview.confirmation_id,
        confirm_over_2000: over2000,
        confirm_budget_override: budget,
      })

      clearCartSession()
      setShowCart(false)

      notify(`Order placed successfully · ${order.id.slice(0, 8)}`)
      setPage('orders')
    } catch (error) {
      const message = friendlyError(error)

      notify(message, 'error')

      if (/preview|changed|expired/i.test(message)) {
        setPreview(null)
      }
    } finally {
      setBusy(false)
    }
  }

  if (!token || !profile) {
    return <Onboarding onSubmit={completeOnboarding} busy={busy} />
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Sparkles size={21} /></div>
          <div>
            <strong>twiggy genie</strong>
            <span>FOOD, THOUGHTFULLY CHOSEN</span>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav>
          {NAV.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={`nav-item ${page === id ? 'active' : ''}`}
              onClick={() => setPage(id)}
            >
              <Icon size={18} />
              <span>{label}</span>
              {page === id && <ChevronRight size={15} className="nav-arrow" />}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="mini-profile">
            <div className="avatar">
              {(profile.full_name || 'TG').slice(0, 1).toUpperCase()}
            </div>

            <div className="mini-profile-text">
              <strong>{profile.full_name || 'Food explorer'}</strong>
              <span>{profile.city}</span>
            </div>

            <button title="Sign out" onClick={logout} className="icon-button">
              <LogOut size={16} />
            </button>
          </div>

          <div className="safe-note">
            <ShieldCheck size={16} />
            <span>Your dietary preferences are applied to orders.</span>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span>
            <strong>{NAV.find(n => n.id === page)?.label || 'Workspace'}</strong>
          </div>

          <div className="topbar-right">
            <span className="online-dot" />
            AI Online

            <button className="cart-top" onClick={() => setShowCart(true)}>
              <ShoppingBag size={17} />
              Cart
              <b>{cart?.items?.reduce((n, i) => n + i.quantity, 0) || 0}</b>
            </button>
          </div>
        </header>

        <div className="page-content">
          {page === 'assistant' && (
            <AssistantPage
              token={token}
              profile={profile}
              notify={notify}
              cartId={cartId}
              onCartSync={syncAICart}
            />
          )}

          {page === 'discover' && (
            <DiscoverPage
              token={token}
              profile={profile}
              addDish={addDish}
              busy={busy}
            />
          )}

          {page === 'orders' && (
            <OrdersPage token={token} notify={notify} />
          )}

          {page === 'profile' && (
            <ProfilePage
              token={token}
              profile={profile}
              onSaved={(p) => {
                setProfile(p)
                sessionStorage.setItem('twiggy_profile', JSON.stringify(p))
                notify('Profile updated.')
              }}
              notify={notify}
            />
          )}
        </div>
      </main>

      {showCart && (
        <CartDrawer
          cart={cart}
          cartRestaurant={cartRestaurant}
          busy={busy}
          onClose={() => setShowCart(false)}
          onQuantity={changeQuantity}
          onPreview={getPreview}
        />
      )}

      {preview && (
        <PreviewModal
          preview={preview}
          busy={busy}
          onClose={() => setPreview(null)}
          onConfirm={confirmOrder}
        />
      )}

      {toast && (
        <div className={`toast ${toast.type}`}>
          <span>
            {toast.type === 'error'
              ? <CircleAlert size={18} />
              : <CheckCircle2 size={18} />}
          </span>

          {toast.message}

          <button onClick={() => setToast(null)}>
            <X size={15} />
          </button>
        </div>
      )}
    </div>
  )
}

function Onboarding({ onSubmit, busy }) {
  const [form, setForm] = useState({
    city: 'Bengaluru',
    diet: 'veg',
    allergens: [],
    budget: 500,
    address: ''
  })

  const [step, setStep] = useState(1)

  const update = (key, value) => {
    setForm(prev => ({ ...prev, [key]: value }))
  }

  function toggle(item) {
    update(
      'allergens',
      form.allergens.includes(item)
        ? form.allergens.filter(x => x !== item)
        : [...form.allergens, item]
    )
  }

  return (
    <div className="onboarding">
      <div className="onboard-left">
        <div className="brand brand-light">
          <div className="brand-mark"><Sparkles size={21} /></div>
          <div>
            <strong>twiggy genie</strong>
            <span>FOOD, THOUGHTFULLY CHOSEN</span>
          </div>
        </div>

        <div className="onboard-copy">
          <div className="eyebrow"><span /> YOUR PERSONAL FOOD COMPANION</div>
          <h1>Good food.<br /><em>Better choices.</em></h1>
          <p>
            Tell us what matters to you. Twiggy Genie will help discover
            meals that fit your taste, dietary needs and budget.
          </p>

          <div className="onboard-points">
            <span><ShieldCheck size={17} /> Allergy-aware choices</span>
            <span><Sparkles size={17} /> AI-powered ordering</span>
            <span><MapPin size={17} /> Local food discovery</span>
          </div>
        </div>

        <div className="onboard-footer">Made for mindful food moments.</div>
      </div>

      <div className="onboard-right">
        <div className="setup-card">
          <div className="step-count">
            GETTING STARTED <span>0{step} / 02</span>
          </div>

          <div className="progress">
            <i style={{ width: `${step * 50}%` }} />
          </div>

          {step === 1 ? (
            <>
              <h2>Let's get to know you.</h2>
              <p className="muted">
                We'll use these details to personalize your food experience.
              </p>

              <label>
                YOUR CITY
                <input
                  value={form.city}
                  onChange={e => update('city', e.target.value)}
                  placeholder="e.g. Bengaluru"
                />
              </label>

              <label>
                FOOD PREFERENCE
                <select
                  value={form.diet}
                  onChange={e => update('diet', e.target.value)}
                >
                  <option value="veg">Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                </select>
              </label>

              <label>
                DEFAULT ORDER BUDGET
                <div className="input-prefix">
                  <span>₹</span>
                  <input
                    type="number"
                    min="1"
                    value={form.budget}
                    onChange={e => update('budget', Number(e.target.value))}
                  />
                </div>
              </label>

              <button
                className="primary full"
                disabled={!form.city.trim() || Number(form.budget) <= 0}
                onClick={() => setStep(2)}
              >
                Continue <ArrowRight size={17} />
              </button>
            </>
          ) : (
            <>
              <h2>Anything we should avoid?</h2>
              <p className="muted">
                Select allergens and add your delivery address.
                You can update these later.
              </p>

              <label>
                ALLERGENS <span className="optional">OPTIONAL</span>
              </label>

              <div className="allergen-grid">
                {ALLERGENS.map(a => (
                  <button
                    type="button"
                    key={a}
                    className={form.allergens.includes(a) ? 'chip selected' : 'chip'}
                    onClick={() => toggle(a)}
                  >
                    {a.replace('_', ' ')}
                  </button>
                ))}
              </div>

              <label>
                DELIVERY ADDRESS <span className="optional">RECOMMENDED</span>
                <textarea
                  rows="3"
                  value={form.address}
                  onChange={e => update('address', e.target.value)}
                  placeholder="Flat / house, street, area, city, PIN code"
                />
              </label>

              <div className="form-actions">
                <button className="secondary" onClick={() => setStep(1)}>
                  Back
                </button>

                <button
                  className="primary"
                  disabled={busy || !form.address.trim()}
                  onClick={() => onSubmit({
                    ...form,
                    budget: Number(form.budget)
                  })}
                >
                  {busy ? 'Setting up…' : 'Start exploring'}
                  <ArrowRight size={17} />
                </button>
              </div>

              <p className="tiny-note">
                Your address is used for order previews and delivery.
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

function AssistantPage({ token, profile, notify, cartId, onCartSync }) {
  const [messages, setMessages] = useState(() => {
    try {
      const saved = JSON.parse(
        sessionStorage.getItem('twiggy_chat_messages') || 'null'
      )

      if (Array.isArray(saved) && saved.length) return saved
    } catch {
      // Start a new visible conversation if stored data is invalid.
    }

    return [{
      role: 'assistant',
      text: `Hello${profile.full_name ? ` ${profile.full_name}` : ''}! I'm Twiggy Genie, your AI food ordering assistant. I've set your city to ${profile.city}. What would you like to eat today?`
    }]
  })

  const [text, setText] = useState('')
  const [sending, setSending] = useState(false)
  const [trace, setTrace] = useState([])

  const conversationId = useRef(
    sessionStorage.getItem('twiggy_conversation_id') || crypto.randomUUID()
  )

  useEffect(() => {
    sessionStorage.setItem(
      'twiggy_conversation_id',
      conversationId.current
    )
  }, [])

  useEffect(() => {
    sessionStorage.setItem(
      'twiggy_chat_messages',
      JSON.stringify(messages)
    )
  }, [messages])

  async function send(value = text) {
    const message = value.trim()

    if (!message || sending) return

    setMessages(prev => [
      ...prev,
      { role: 'user', text: message }
    ])

    setText('')
    setSending(true)
    setTrace([])

    try {
      const result = await api.chat(
        token,
        message,
        conversationId.current,
        cartId || null
      )

      setMessages(prev => [
        ...prev,
        { role: 'assistant', text: result.reply }
      ])

      const toolTrace = result.tool_trace || []
      setTrace(toolTrace)

      // A returned cart ID means the AI created or updated an active cart.
      if (result.active_cart_id) {
        await onCartSync(result.active_cart_id)
      } else {
        // Only clear the frontend cart after a successful AI order placement.
        const orderPlaced = toolTrace.some(t => {
          if (t.tool !== 'place_order') return false

          const status = String(t.status || '').toLowerCase()

          return (
            status === 'success' ||
            status === 'completed' ||
            (!status && !t.error)
          )
        })

        if (orderPlaced) {
          await onCartSync(null, true)
        }
      }
    } catch (error) {
      const msg = friendlyError(error)

      setMessages(prev => [
        ...prev,
        { role: 'assistant', text: msg, error: true }
      ])

      notify(msg, 'error')
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="assistant-layout">
      <section className="assistant-main">
        <div className="section-heading">
          <div>
            <div className="eyebrow">YOUR AI FOOD COMPANION</div>
            <h1>What sounds good?</h1>
            <p>Tell me what you're craving. I'll help you find the right meal.</p>
          </div>

          <div className="ai-pill">
            <span className="online-dot" /> AI Online
          </div>
        </div>

        <div className="chat-panel">
          <div className="chat-messages">
            {messages.map((m, i) => (
              <div className={`message-row ${m.role}`} key={i}>
                <div className="message-avatar">
                  {m.role === 'assistant'
                    ? <Sparkles size={16} />
                    : (profile.full_name || 'Y').slice(0, 1).toUpperCase()}
                </div>

                <div className={`bubble ${m.error ? 'error-bubble' : ''}`}>
                  <div className="message-author">
                    {m.role === 'assistant' ? 'Twiggy Genie' : 'You'}
                  </div>

                  <div className="message-text">{m.text}</div>
                </div>
              </div>
            ))}

            {sending && (
              <div className="message-row assistant">
                <div className="message-avatar"><Sparkles size={16} /></div>
                <div className="bubble">
                  <div className="message-author">Twiggy Genie</div>
                  <div className="typing"><i /><i /><i /></div>
                </div>
              </div>
            )}
          </div>

          <form
            className="chat-compose"
            onSubmit={e => {
              e.preventDefault()
              send()
            }}
          >
            <input
              value={text}
              onChange={e => setText(e.target.value)}
              placeholder="Ask for a dish, restaurant, or help with your order…"
              disabled={sending}
            />

            <button
              className="send-button"
              disabled={!text.trim() || sending}
            >
              <Send size={18} />
            </button>
          </form>

          <div className="chat-disclaimer">
            Twiggy Genie can make mistakes. Review your order before confirming.
          </div>
        </div>

        {trace.length > 0 && (
          <div className="tool-trace">
            <strong>Activity</strong>
            {trace.map((t, i) => (
              <span key={i}>
                <CheckCircle2 size={13} />
                {t.tool || 'Tool'} · {t.status || 'completed'}
              </span>
            ))}
          </div>
        )}
      </section>

      <aside className="assistant-aside">
        <div className="aside-card preference-card">
          <div className="aside-icon"><Leaf size={19} /></div>
          <div className="aside-title">Your food preferences</div>
          <p>Recommendations are guided by your profile.</p>

          <div className="preference-line">
            <span>Diet</span><b>{profile.diet}</b>
          </div>
          <div className="preference-line">
            <span>City</span><b>{profile.city}</b>
          </div>
          <div className="preference-line">
            <span>Budget</span><b>{money(profile.default_budget)}</b>
          </div>
          <div className="preference-line">
            <span>Allergens</span>
            <b>{profile.allergens?.length ? profile.allergens.join(', ') : 'None added'}</b>
          </div>
        </div>

        <div className="aside-card suggestions">
          <div className="aside-title">Try asking</div>

          {[
            'Find top-rated vegetarian restaurants near me',
            'Show me popular dishes under ₹300',
            'I want something Jain-friendly',
            'Help me review my cart'
          ].map(s => (
            <button key={s} onClick={() => send(s)}>
              {s}<ArrowRight size={14} />
            </button>
          ))}
        </div>

        <div className="trust-card">
          <ShieldCheck size={19} />
          <div>
            <b>Safety comes first</b>
            <p>
              Allergen and dietary restrictions are checked by the backend
              before adding items to your cart.
            </p>
          </div>
        </div>
      </aside>
    </div>
  )
}

function DiscoverPage({ token, profile, addDish, busy }) {
  const [filters, setFilters] = useState({
    city: profile.city,
    cuisine: '',
    min_rating: '',
    is_open: ''
  })

  const [restaurants, setRestaurants] = useState([])
  const [loading, setLoading] = useState(false)
  const [selected, setSelected] = useState(null)
  const [menu, setMenu] = useState(null)
  const [menuLoading, setMenuLoading] = useState(false)
  const [menuError, setMenuError] = useState('')

  const [menuFilters, setMenuFilters] = useState({
    veg_type: '',
    jain_friendly: '',
    max_price: ''
  })

  const [maxPriceDraft, setMaxPriceDraft] = useState('')
  const [error, setError] = useState('')

  const restaurantRequest = useRef(0)
  const menuRequest = useRef(0)

  const search = useCallback(async () => {
    const requestId = ++restaurantRequest.current

    setLoading(true)
    setError('')

    try {
      const result = await api.restaurants(token, filters)

      if (requestId !== restaurantRequest.current) return

      setRestaurants(result.restaurants || [])
    } catch (e) {
      if (requestId === restaurantRequest.current) {
        setError(friendlyError(e))
      }
    } finally {
      if (requestId === restaurantRequest.current) {
        setLoading(false)
      }
    }
  }, [token, filters])

  useEffect(() => {
    search()

    return () => {
      restaurantRequest.current++
    }
  }, [search])

  async function loadMenu(restaurant, nextFilters) {
    const requestId = ++menuRequest.current

    setMenuLoading(true)
    setMenuError('')
    setMenu(null)

    try {
      const result = await api.menu(token, restaurant.id, nextFilters)

      if (requestId !== menuRequest.current) return

      setMenu(result)
    } catch (e) {
      if (requestId === menuRequest.current) {
        setMenuError(friendlyError(e))
      }
    } finally {
      if (requestId === menuRequest.current) {
        setMenuLoading(false)
      }
    }
  }

  function openRestaurant(restaurant) {
    setSelected(restaurant)

    const initialFilters = {
      veg_type: '',
      jain_friendly: '',
      max_price: ''
    }

    setMenuFilters(initialFilters)
    setMaxPriceDraft('')
    loadMenu(restaurant, initialFilters)
  }

  function filterMenu(nextFilters) {
    setMenuFilters(nextFilters)

    if (selected) {
      loadMenu(selected, nextFilters)
    }
  }

  function closeMenu() {
    menuRequest.current++

    setSelected(null)
    setMenu(null)
    setMenuError('')
    setMenuLoading(false)
  }

  return (
    <div>
      <div className="section-heading">
        <div>
          <div className="eyebrow">DISCOVER YOUR NEXT FAVOURITE</div>
          <h1>Explore food</h1>
          <p>Find restaurants and dishes that fit your preferences.</p>
        </div>

        <div className="location-tag">
          <MapPin size={15} />{profile.city}
        </div>
      </div>

      <div className="filter-bar">
        <label>
          <span>City</span>
          <input
            value={filters.city}
            onChange={e =>
              setFilters({ ...filters, city: e.target.value })
            }
          />
        </label>

        <label>
          <span>Cuisine</span>
          <input
            placeholder="Any cuisine"
            value={filters.cuisine}
            onChange={e =>
              setFilters({ ...filters, cuisine: e.target.value })
            }
          />
        </label>

        <label>
          <span>Minimum rating</span>
          <select
            value={filters.min_rating}
            onChange={e =>
              setFilters({ ...filters, min_rating: e.target.value })
            }
          >
            <option value="">Any rating</option>
            <option value="3">3.0+</option>
            <option value="4">4.0+</option>
            <option value="4.5">4.5+</option>
          </select>
        </label>

        <label>
          <span>Availability</span>
          <select
            value={filters.is_open}
            onChange={e =>
              setFilters({ ...filters, is_open: e.target.value })
            }
          >
            <option value="">All</option>
            <option value="true">Open now</option>
            <option value="false">Closed</option>
          </select>
        </label>

        <button
          className="primary search-btn"
          onClick={search}
          disabled={loading}
        >
          <Search size={16} /> Search
        </button>
      </div>

      {error && <div className="inline-error">{error}</div>}

      {loading ? (
        <Loading />
      ) : (
        <div className="restaurant-grid">
          {restaurants.map(r => (
            <button
              className={`restaurant-card ${selected?.id === r.id ? 'chosen' : ''}`}
              key={r.id}
              onClick={() => openRestaurant(r)}
            >
              <div className="restaurant-art">
                {r.image_url ? (
                  <>
                    <img
                      src={r.image_url}
                      alt={r.name}
                      className="restaurant-photo"
                      onError={e => {
                        e.currentTarget.hidden = true
                        const fallback = e.currentTarget.nextElementSibling
                        if (fallback) fallback.hidden = false
                      }}
                    />
                    <span className="food-emoji" hidden>
                      {restaurantEmoji(r.cuisine)}
                    </span>
                  </>
                ) : (
                  <span className="food-emoji">
                    {restaurantEmoji(r.cuisine)}
                  </span>
                )}

                <span className={`open-tag ${r.is_open ? 'open' : 'closed'}`}>
                  {r.is_open ? 'Open' : 'Closed'}
                </span>
              </div>

              <div className="restaurant-info">
                <div className="restaurant-title">
                  <h3>{r.name}</h3>
                  <span>
                    <Star size={13} fill="currentColor" />
                    {Number(r.rating).toFixed(1)}
                  </span>
                </div>

                <p>{r.cuisine} · {r.city}</p>

                <div className="restaurant-foot">
                  <span>{priceBand(r.price_band)}</span>
                  <span>View menu <ArrowRight size={13} /></span>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}

      {!loading && !restaurants.length && !error && (
        <Empty
          icon={Utensils}
          title="No restaurants found"
          text="Try another city or broaden your filters."
        />
      )}

      {selected && (
        <section className="menu-section">
          <div className="menu-header">
            <div>
              <div className="eyebrow">MENU</div>
              <h2>{selected.name}</h2>
              <p>{selected.cuisine} · {selected.city}</p>
            </div>

            <button className="icon-button" onClick={closeMenu}>
              <X />
            </button>
          </div>

          <div className="menu-filters">
            <select
              value={menuFilters.veg_type}
              onChange={e =>
                filterMenu({
                  ...menuFilters,
                  veg_type: e.target.value
                })
              }
            >
              <option value="">All dishes</option>
              <option value="veg">Vegetarian</option>
              <option value="nonveg">Non-vegetarian</option>
            </select>

            <select
              value={menuFilters.jain_friendly}
              onChange={e =>
                filterMenu({
                  ...menuFilters,
                  jain_friendly: e.target.value
                })
              }
            >
              <option value="">Any preparation</option>
              <option value="true">Jain-friendly</option>
              <option value="false">Not Jain-friendly</option>
            </select>

            <input
              type="number"
              min="0"
              placeholder="Max price ₹"
              value={maxPriceDraft}
              onChange={e => setMaxPriceDraft(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter') {
                  filterMenu({
                    ...menuFilters,
                    max_price: maxPriceDraft
                  })
                }
              }}
            />

            <button
              className="secondary small"
              disabled={menuLoading}
              onClick={() =>
                filterMenu({
                  ...menuFilters,
                  max_price: maxPriceDraft
                })
              }
            >
              Apply
            </button>
          </div>

          {menuError && <div className="inline-error">{menuError}</div>}

          {menuLoading ? (
            <Loading />
          ) : menu ? (
            <>
              <div className="dish-list">
                {(menu.dishes || []).map(d => (
                  <div className="dish-row" key={d.id}>
                    <div className={`dish-symbol ${d.veg_type === 'veg' ? 'veg' : 'nonveg'}`}>
                      {d.veg_type === 'veg'
                        ? <Leaf size={17} />
                        : <ChefHat size={17} />}
                    </div>

                    <div className="dish-main">
                      <strong>{d.name}</strong>

                      <span>
                        {d.jain_friendly ? 'Jain-friendly' : 'Regular preparation'}
                        {' · '}{d.prep_minutes} min
                        {' · '}★ {Number(d.rating).toFixed(1)}
                      </span>

                      {d.allergens?.length > 0 && (
                        <small>Contains: {d.allergens.join(', ')}</small>
                      )}
                    </div>

                    <div className="dish-price">{money(d.price)}</div>

                    <button
                      className="add-button"
                      disabled={busy || !selected.is_open}
                      onClick={() => addDish(selected, d)}
                    >
                      <Plus size={17} />
                    </button>
                  </div>
                ))}
              </div>

              {menu.dishes?.length === 0 && (
                <Empty
                  title="No matching dishes"
                  text="Adjust the menu filters to see more options."
                />
              )}
            </>
          ) : null}
        </section>
      )}
    </div>
  )
}

function restaurantEmoji(cuisine = '') {
  const c = cuisine.toLowerCase()

  if (c.includes('south')) return '🥘'
  if (c.includes('north')) return '🫓'
  if (c.includes('pizza') || c.includes('ital')) return '🍕'
  if (c.includes('sea')) return '🍤'
  if (c.includes('dessert')) return '🍰'
  if (c.includes('street')) return '🥙'

  return '🍲'
}

function priceBand(n) {
  return n === 1
    ? '₹ Budget-friendly'
    : n === 2
      ? '₹₹ Moderate'
      : '₹₹₹ Premium'
}

function CartDrawer({
  cart,
  cartRestaurant,
  busy,
  onClose,
  onQuantity,
  onPreview
}) {
  return (
    <div
      className="overlay"
      onMouseDown={e => e.target === e.currentTarget && onClose()}
    >
      <aside className="drawer">
        <div className="drawer-head">
          <div>
            <div className="eyebrow">YOUR SELECTION</div>
            <h2>Your cart</h2>
          </div>

          <button className="icon-button" onClick={onClose}>
            <X />
          </button>
        </div>

        {!cart?.items?.length ? (
          <Empty
            icon={ShoppingBag}
            title="Your cart is empty"
            text="Explore restaurants and add something delicious."
          />
        ) : (
          <>
            <div className="cart-restaurant">
              <ChefHat size={17} />
              <b>{cartRestaurant || 'Selected restaurant'}</b>
              <span>{cart.items.length} item types</span>
            </div>

            <div className="cart-items">
              {cart.items.map(item => (
                <div className="cart-item" key={item.id}>
                  <div className="cart-item-info">
                    <b>{item.dish_name}</b>
                    <span>{money(item.unit_price)} each</span>
                  </div>

                  <div className="quantity-control">
                    <button
                      disabled={busy}
                      onClick={() => onQuantity(item, item.quantity - 1)}
                    >
                      <Minus size={13} />
                    </button>

                    <b>{item.quantity}</b>

                    <button
                      disabled={busy}
                      onClick={() => onQuantity(item, item.quantity + 1)}
                    >
                      <Plus size={13} />
                    </button>
                  </div>

                  <strong>{money(item.subtotal)}</strong>
                </div>
              ))}
            </div>

            <div className="cart-bottom">
              <div className="total-line">
                <span>Item total</span>
                <b>{money(cart.total)}</b>
              </div>

              <p>
                Delivery fee and estimated delivery time are calculated at checkout.
              </p>

              <button
                className="primary full"
                disabled={busy}
                onClick={onPreview}
              >
                Review order <ArrowRight size={17} />
              </button>
            </div>
          </>
        )}
      </aside>
    </div>
  )
}

function PreviewModal({ preview, busy, onClose, onConfirm }) {
  const [approved, setApproved] = useState(false)
  const [budgetApproved, setBudgetApproved] = useState(false)

  const needsBudget = preview.exceeds_default_budget
  const needsHigh = preview.requires_extra_confirmation

  return (
    <div className="overlay modal-overlay">
      <section className="preview-modal">
        <div className="drawer-head">
          <div>
            <div className="eyebrow">FINAL CHECK</div>
            <h2>Review your order</h2>
          </div>

          <button className="icon-button" onClick={onClose}>
            <X />
          </button>
        </div>

        <div className="preview-restaurant">
          <div className="preview-restaurant-icon"><ChefHat size={22} /></div>
          <div>
            <b>{preview.restaurant_name}</b>
            <span>
              {preview.estimated_delivery_minutes} min estimated delivery
              {preview.distance_km != null
                ? ` · ${Number(preview.distance_km).toFixed(1)} km`
                : ''}
            </span>
          </div>
        </div>

        <div className="preview-items">
          {preview.items.map((item, i) => (
            <div key={`${item.dish_id}-${i}`}>
              <span>{item.quantity} × {item.dish_name}</span>
              <b>{money(item.subtotal)}</b>
            </div>
          ))}
        </div>

        <div className="bill">
          <div><span>Item total</span><span>{money(preview.item_total)}</span></div>
          <div><span>Delivery fee</span><span>{money(preview.delivery_fee)}</span></div>
          <div className="bill-total">
            <b>Total payable</b>
            <strong>{money(preview.total_amount)}</strong>
          </div>
        </div>

        {needsHigh && (
          <label className="approval-check">
            <input
              type="checkbox"
              checked={approved}
              onChange={e => setApproved(e.target.checked)}
            />
            I explicitly approve this order above ₹2,000.
          </label>
        )}

        {needsBudget && (
          <label className="approval-check warning-check">
            <input
              type="checkbox"
              checked={budgetApproved}
              onChange={e => setBudgetApproved(e.target.checked)}
            />
            I understand this exceeds my default budget and want to continue.
          </label>
        )}

        <div className="preview-address">
          <MapPin size={16} />
          <span>Delivery address is taken from your saved profile.</span>
        </div>

        <div className="preview-actions">
          <button className="secondary" onClick={onClose}>
            Back to cart
          </button>

          <button
            className="primary"
            disabled={busy || (needsHigh && !approved) || (needsBudget && !budgetApproved)}
            onClick={() => onConfirm({
              over2000: approved,
              budget: budgetApproved
            })}
          >
            {busy ? 'Placing…' : 'Confirm & place order'}
            <ArrowRight size={17} />
          </button>
        </div>

        <p className="tiny-note">
          Your order is placed only after you press the confirmation button.
        </p>
      </section>
    </div>
  )
}

function OrdersPage({ token, notify }) {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [tracking, setTracking] = useState({})
  const [actionId, setActionId] = useState(null)

  const load = useCallback(async (showLoader = true) => {
    if (showLoader) setLoading(true)

    try {
      const result = await api.orders(token)
      const orderList = Array.isArray(result)
        ? result
        : result?.orders || []

      setOrders(orderList)

      const updates = await Promise.allSettled(
        orderList.map(order => api.trackOrder(token, order.id))
      )

      setTracking(previous => {
        const next = { ...previous }

        updates.forEach((result, index) => {
          if (result.status === 'fulfilled') {
            next[orderList[index].id] = result.value
          }
        })

        return next
      })
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      if (showLoader) setLoading(false)
    }
  }, [token, notify])

  useEffect(() => {
    load()

    const interval = window.setInterval(() => {
      load(false)
    }, 15000)

    return () => window.clearInterval(interval)
  }, [load])

  async function track(id) {
    setActionId(id)

    try {
      const result = await api.trackOrder(token, id)

      setTracking(previous => ({
        ...previous,
        [id]: result
      }))
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setActionId(null)
    }
  }

  async function cancel(id) {
    if (!window.confirm('Are you sure you want to cancel this order?')) {
      return
    }

    setActionId(id)

    try {
      await api.cancelOrder(token, id)
      notify('Order cancelled successfully.')
      await load(false)
    } catch (error) {
      notify(friendlyError(error), 'error')
      await load(false)
    } finally {
      setActionId(null)
    }
  }

  function currentStatus(order) {
    return tracking[order.id]?.status || order.status
  }

  return (
    <div>
      <div className="section-heading">
        <div>
          <div className="eyebrow">YOUR FOOD JOURNEY</div>
          <h1>My orders</h1>
          <p>Track current orders and revisit your previous meals.</p>
        </div>

        <button
          className="secondary"
          onClick={() => load()}
          disabled={loading}
        >
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {loading ? (
        <Loading />
      ) : !orders.length ? (
        <Empty
          icon={PackageCheck}
          title="No orders yet"
          text="Your placed orders will show up here."
        />
      ) : (
        <div className="orders-list">
          {orders.map(order => {
            const status = currentStatus(order)
            const canCancel = ['PLACED', 'ACCEPTED'].includes(status)

            return (
              <article className="order-card" key={order.id}>
                <div className="order-card-top">
                  <div className="order-id">
                    <span>ORDER</span>
                    <b>#{order.id.slice(0, 8).toUpperCase()}</b>
                  </div>

                  <Status status={status} />
                </div>

                <div className="order-card-body">
                  <div>
                    <span className="muted-label">ORDERED ON</span>
                    <b>
                      {new Date(order.created_at).toLocaleString(
                        'en-IN',
                        { dateStyle: 'medium', timeStyle: 'short' }
                      )}
                    </b>
                  </div>

                  <div>
                    <span className="muted-label">TOTAL</span>
                    <b>{money(order.total_amount)}</b>
                  </div>

                  <div>
                    <span className="muted-label">ESTIMATED DELIVERY</span>
                    <b>{order.estimated_delivery_minutes} min</b>
                  </div>
                </div>

                <div className="order-dishes">
                  {(order.items || [])
                    .map(item => `${item.quantity} × ${item.dish_name}`)
                    .join(' · ')}
                </div>

                <div className="tracking-result">
                  <Clock3 size={15} />
                  Latest status:
                  <b>{status.replaceAll('_', ' ')}</b>
                  <span className="live-indicator">● Status refreshes every 15 seconds</span>
                </div>

                <div className="order-actions">
                  <button
                    className="secondary small"
                    disabled={actionId === order.id}
                    onClick={() => track(order.id)}
                  >
                    <MapPin size={14} /> Track order
                  </button>

                  {canCancel && (
                    <button
                      className="text-danger"
                      disabled={actionId === order.id}
                      onClick={() => cancel(order.id)}
                    >
                      Cancel order
                    </button>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}

function Status({ status }) {
  const s = (status || 'PLACED').toLowerCase()

  return (
    <span className={`status status-${s}`}>
      {s.replaceAll('_', ' ')}
    </span>
  )
}

function ProfilePage({ token, profile, onSaved, notify }) {
  const [form, setForm] = useState({
    full_name: profile.full_name || '',
    diet: profile.diet,
    allergens: profile.allergens || [],
    city: profile.city,
    address: profile.address || '',
    default_budget: profile.default_budget
  })

  const [busy, setBusy] = useState(false)

  function toggle(a) {
    setForm(p => ({
      ...p,
      allergens: p.allergens.includes(a)
        ? p.allergens.filter(x => x !== a)
        : [...p.allergens, a]
    }))
  }

  async function save(e) {
    e.preventDefault()
    setBusy(true)

    try {
      const p = await api.updateProfile(token, {
        ...form,
        default_budget: Number(form.default_budget)
      })

      onSaved(p)
    } catch (error) {
      notify(friendlyError(error), 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <div className="section-heading">
        <div>
          <div className="eyebrow">PERSONALIZE YOUR EXPERIENCE</div>
          <h1>My profile</h1>
          <p>Manage your food preferences, allergens and delivery details.</p>
        </div>
      </div>

      <form className="profile-card" onSubmit={save}>
        <div className="profile-card-title">
          <div className="avatar large">
            {(form.full_name || 'TG').slice(0, 1).toUpperCase()}
          </div>

          <div>
            <h2>{form.full_name || 'Food explorer'}</h2>
            <p>{profile.email}</p>
          </div>
        </div>

        <div className="profile-form-grid">
          <label>
            FULL NAME
            <input
              value={form.full_name}
              onChange={e => setForm({ ...form, full_name: e.target.value })}
              placeholder="Your name"
            />
          </label>

          <label>
            CITY
            <input
              required
              value={form.city}
              onChange={e => setForm({ ...form, city: e.target.value })}
            />
          </label>

          <label>
            DIETARY PREFERENCE
            <select
              value={form.diet}
              onChange={e => setForm({ ...form, diet: e.target.value })}
            >
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-vegetarian</option>
            </select>
          </label>

          <label>
            DEFAULT BUDGET (₹)
            <input
              type="number"
              min="1"
              value={form.default_budget}
              onChange={e => setForm({
                ...form,
                default_budget: e.target.value
              })}
            />
          </label>

          <label className="span-two">
            DELIVERY ADDRESS
            <textarea
              rows="3"
              value={form.address}
              onChange={e => setForm({ ...form, address: e.target.value })}
            />
          </label>

          <div className="span-two">
            <label>ALLERGENS TO AVOID</label>

            <div className="allergen-grid profile-allergens">
              {ALLERGENS.map(a => (
                <button
                  type="button"
                  key={a}
                  className={form.allergens.includes(a) ? 'chip selected' : 'chip'}
                  onClick={() => toggle(a)}
                >
                  {a.replace('_', ' ')}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="profile-footer">
          <span>
            <ShieldCheck size={16} />
            Your restrictions are checked during cart updates.
          </span>

          <button className="primary" disabled={busy}>
            {busy ? 'Saving…' : 'Save changes'}
            <CheckCircle2 size={16} />
          </button>
        </div>
      </form>
    </div>
  )
}

function Empty({ icon: Icon = Utensils, title, text }) {
  return (
    <div className="empty-state">
      <div><Icon size={25} /></div>
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  )
}

function Loading() {
  return (
    <div className="loading">
      <span /><span /><span />
    </div>
  )
}

export default App