import { useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowRight,
  Bot,
  CalendarCheck,
  CheckCheck,
  CheckCircle2,
  Clock,
  MapPin,
  Pencil,
  Plus,
  Printer,
  RefreshCw,
  Search,
  Send,
  Wallet,
  XCircle,
} from 'lucide-react';
import { api, useData } from './api';
import { Globe3D } from './Globe3D';
import { DestinationPhoto, KNOWN_DESTINATION_NAMES } from './photos';
import { Plane, State, mad } from './ui';

const today = () => new Date().toLocaleDateString('sv');

const TYPE_LABELS = {
  hebergement: 'Hébergement',
  transport: 'Transport',
  activite: 'Activité',
};

const SUGGESTIONS = [
  'Que visiter à Fès en 2 jours quand on aime l’artisanat ?',
  'Suggère une destination familiale au Maroc ou en Europe.',
  'Planifie 3 jours à Marrakech pour 2 personnes avec 6000 MAD.',
];

const CATEGORIES = [
  ['', 'Toutes'],
  ['culture', 'Culture'],
  ['nature', 'Nature'],
  ['plage', 'Plage'],
  ['gastronomie', 'Gastronomie'],
  ['architecture', 'Ville & Architecture'],
];

function extractCityMention(text) {
  const lower = (text || '').toLowerCase();
  return KNOWN_DESTINATION_NAMES.find((city) => {
    const clean = city.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    return lower.includes(city.toLowerCase()) || lower.includes(clean);
  });
}

export function Home({ user, navigate }) {
  const [searchText, setSearchText] = useState('');
  const dests = useData('/destinations?with_offers=true&limit=8');
  const res = useData('/reservations');
  const firstName = user.full_name?.split(' ')[0] || 'Voyageur';
  const activeCount = (res.data || []).filter((r) => r.statut !== 'annulee').length;

  const submitSearch = (e) => {
    e.preventDefault();
    navigate('Destinations', { query: searchText.trim() });
  };

  return (
    <div className="stack-lg">
      <section className="hero-banner">
        <div className="hero-banner-bg" aria-hidden="true" />
        <div className="hero-banner-content">
          <div className="founders-logo-pill">
            <img src="/founders.jpg" alt="Marwa et Zeineb" className="founders-logo-img" />
            <div>
              <b>MarZeitrip Studio</b>
              <span>Marwa & Zeineb</span>
            </div>
          </div>
          <h1>Bonjour {firstName}</h1>
          <p>Où souhaitez-vous partir aujourd’hui ?</p>

          <form className="hero-search" onSubmit={submitSearch}>
            <span className="search-ico" aria-hidden="true"><Search size={17} /></span>
            <input
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Rechercher une destination ou un pays (Marrakech, Paris, Japan...)"
            />
            <button className="search-btn" aria-label="Rechercher">
              <Search size={17} />
            </button>
          </form>
        </div>

        <div className="hero-banner-globe">
          <Globe3D size={275} showHint={false} />
        </div>
      </section>

      <section className="quick-cards">
        <button type="button" className="q-card" onClick={() => navigate('Assistant IA')}>
          <span className="q-ico q-photo"><img src="/founders.jpg" alt="Marwa et Zeineb" /></span>
          <b>Discuter avec nous</b>
          <small>Itinéraire & conseils sur mesure</small>
        </button>

        <button type="button" className="q-card" onClick={() => navigate('Destinations', { query: '' })}>
          <span className="q-ico q-rose"><MapPin size={22} /></span>
          <b>Explorer les destinations</b>
          <small>Photos & offres par pays</small>
        </button>

        <button type="button" className="q-card" onClick={() => navigate('Mes voyages', { tripTab: 'upcoming' })}>
          <span className="q-ico q-indigo"><CalendarCheck size={22} /></span>
          <b>Gérer mes réservations</b>
          <small>{activeCount} dossier(s) actif(s)</small>
        </button>

        <button type="button" className="q-card" onClick={() => navigate('Mes voyages', { tripTab: 'budget' })}>
          <span className="q-ico q-mint"><Wallet size={22} /></span>
          <b>Vérifier mon budget</b>
          <small>Simulation transparente en MAD</small>
        </button>
      </section>

      <section className="section-block">
        <div className="section-head">
          <h2>Destinations populaires</h2>
          <button type="button" className="btn-link icon-inline" onClick={() => navigate('Destinations', { query: '' })}>
            <span>Tout voir</span> <ArrowRight size={15} />
          </button>
        </div>

        <State q={dests} empty="Aucune destination disponible." />
        <div className="popular-grid">
          {dests.data?.slice(0, 8).map((d) => (
            <button
              key={d.id}
              type="button"
              className="photo-card"
              onClick={() => navigate('Destinations', { query: d.name })}
            >
              <DestinationPhoto city={d.name} country={d.country} className="photo-card-img" />
              <div className="photo-card-overlay">
                <b>{d.name}</b>
                <span>{d.country}</span>
              </div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}

export function Destinations({ user, initialQuery = '' }) {
  const [query, setQuery] = useState(initialQuery);
  const [tripType, setTripType] = useState('');
  const [countryFilter, setCountryFilter] = useState('');
  const [selectedDest, setSelectedDest] = useState(initialQuery || '');
  const [pick, setPick] = useState(null);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    setQuery(initialQuery || '');
    if (initialQuery) setSelectedDest(initialQuery);
  }, [initialQuery]);

  const destParams = useMemo(() => {
    const p = new URLSearchParams({ limit: '120' });
    if (tripType) p.set('trip_type', tripType);
    if (countryFilter) p.set('country', countryFilter);
    return p.toString();
  }, [tripType, countryFilter]);

  const dests = useData('/destinations?' + destParams);

  const countries = useMemo(() => {
    const set = new Set((dests.data || []).map((d) => d.country).filter(Boolean));
    return Array.from(set).sort();
  }, [dests.data]);

  const filteredDests = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = dests.data || [];
    if (!q) return list;
    return list.filter(
      (d) => d.name.toLowerCase().includes(q) || d.country.toLowerCase().includes(q)
    );
  }, [dests.data, query]);

  const offerQuery = selectedDest
    ? '/offers?' + new URLSearchParams({ destination: selectedDest })
    : '/offers?limit=24';
  const offers = useData(offerQuery);
  const staff = user.role !== 'voyageur';
  const [bookingBusy, setBookingBusy] = useState(false);

  async function bookOffer(e) {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(e.target));
    setBookingBusy(true);
    try {
      if (staff) {
        await api(`/offers/${pick.id}/availability`, {
          method: 'PUT',
          body: { day: d.day, capacity: +d.capacity, confirm: true },
        });
      } else {
        await api('/reservations', {
          method: 'POST',
          body: {
            offer: pick.reference,
            start_date: d.start,
            end_date: d.end,
            travelers: +d.travelers,
            confirm: true,
          },
        });
      }
      setMsg(staff ? 'Capacité mise à jour.' : 'Réservation enregistrée avec succès.');
      setPick(null);
    } catch (x) {
      setMsg(x.message);
    }
    setBookingBusy(false);
  }

  return (
    <div className="stack-lg">
      <section className="page-hero-mini">
        <div>
          <h1>Explorer les destinations</h1>
          <p className="muted">Découvrez les pays du catalogue avec leurs photos et offres associées.</p>
          <div className="mini-search-row">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Rechercher une ville ou un pays (Morocco, France, Japan, Brazil...)"
            />
            <select
              aria-label="Filtrer par pays"
              value={countryFilter}
              onChange={(e) => setCountryFilter(e.target.value)}
            >
              <option value="">Tous les pays</option>
              {countries.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div className="type-pills">
            {CATEGORIES.map(([val, label]) => (
              <button
                key={val}
                type="button"
                className={tripType === val ? 'pill-filter on' : 'pill-filter'}
                onClick={() => setTripType(val)}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <Globe3D size={150} interactive={false} showHint={false} />
      </section>

      {msg && <p className="status-banner" role="status">{msg}</p>}

      {pick && (
        <form className="card pop booking-drawer" onSubmit={bookOffer}>
          <div className="drawer-head">
            <div>
              <span className="tag">{TYPE_LABELS[pick.type] || pick.type}</span>
              <h3>{pick.nom}</h3>
              <p className="muted">{pick.destination} · Référence {pick.reference}</p>
            </div>
            <b className="price-big">{mad(pick.prix_mad)}</b>
          </div>

          <div className="row">
            {staff ? (
              <>
                <label className="field">
                  <span>Jour</span>
                  <input name="day" type="date" required />
                </label>
                <label className="field">
                  <span>Capacité</span>
                  <input name="capacity" type="number" min="0" required />
                </label>
              </>
            ) : (
              <>
                <label className="field">
                  <span>Début</span>
                  <input name="start" type="date" min={today()} required />
                </label>
                <label className="field">
                  <span>Fin</span>
                  <input name="end" type="date" min={today()} required />
                </label>
                <label className="field">
                  <span>Voyageurs</span>
                  <input name="travelers" type="number" min="1" defaultValue="1" />
                </label>
              </>
            )}
          </div>

          <div className="drawer-actions">
            <button className="btn-violet" disabled={bookingBusy}>
              {bookingBusy ? 'Enregistrement…' : staff ? 'Mettre à jour' : 'Confirmer la réservation'}
            </button>
            <button type="button" className="btn-outline" onClick={() => setPick(null)}>Fermer</button>
          </div>
        </form>
      )}

      <section>
        <div className="section-head">
          <h2>Pays & Destinations ({filteredDests.length})</h2>
          {selectedDest && (
            <button type="button" className="btn-link" onClick={() => setSelectedDest('')}>
              Afficher toutes les offres
            </button>
          )}
        </div>
        <State q={dests} empty="Aucune destination trouvée." />
        <div className="dest-photo-grid">
          {filteredDests.slice(0, 24).map((d) => (
            <button
              key={d.id}
              type="button"
              className={`photo-card tall ${selectedDest.toLowerCase() === d.name.toLowerCase() ? 'selected' : ''}`}
              onClick={() => {
                setSelectedDest(d.name);
                setMsg('');
              }}
            >
              <DestinationPhoto city={d.name} country={d.country} className="photo-card-img" />
              <div className="photo-card-overlay">
                <b>{d.name}</b>
                <span>{d.country}</span>
              </div>
            </button>
          ))}
        </div>
      </section>

      <section>
        <div className="section-head">
          <h2>{selectedDest ? `Offres à ${selectedDest}` : 'Offres disponibles'}</h2>
        </div>
        <State q={offers} empty="Aucune offre enregistrée pour cette destination." />
        <div className="grid">
          {offers.data?.map((o) => (
            <article className="ticket" key={o.id}>
              <div>
                <div className="ticket-badges">
                  <span className={`badge badge-${o.type}`}>{TYPE_LABELS[o.type] || o.type}</span>
                  {o.accessible && <span className="badge badge-acc">Accessible</span>}
                </div>
                <h3>{o.nom}</h3>
                <p className="muted">{o.destination} · {o.reference}</p>
              </div>
              <footer>
                <div>
                  <small className="muted">Tarif simulé</small>
                  <b>{mad(o.prix_mad)}</b>
                </div>
                <button
                  className="btn-violet"
                  onClick={() => {
                    setPick(o);
                    setMsg('');
                    scrollTo({ top: 0, behavior: 'smooth' });
                  }}
                >
                  {staff ? 'Capacité' : 'Réserver'}
                </button>
              </footer>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}

export function Trips({ user, navigate, initialTab = 'upcoming' }) {
  const [subTab, setSubTab] = useState(initialTab);
  const res = useData('/reservations');
  const it = useData('/itineraries');
  const allOffers = useData('/offers?limit=30');
  const [msg, setMsg] = useState('');
  const [cancelQuote, setCancelQuote] = useState(null);
  const [budgetOut, setBudgetOut] = useState(null);
  const [selectedRefs, setSelectedRefs] = useState(['HTL-01', 'TRN-01', 'ACT-01']);

  useEffect(() => {
    setSubTab(initialTab);
  }, [initialTab]);

  async function askCancel(ref) {
    try {
      const q = await api(`/reservations/${ref}/cancellation-fees`);
      setCancelQuote({ ref, ...q });
    } catch (x) {
      setMsg(x.message);
    }
  }

  async function confirmCancel() {
    if (!cancelQuote) return;
    try {
      await api(`/reservations/${cancelQuote.ref}/cancel`, { method: 'POST', body: { confirm: true } });
      setMsg(`${cancelQuote.ref} annulée.`);
      setCancelQuote(null);
      res.reload();
    } catch (x) {
      setMsg(x.message);
    }
  }

  async function computeBudget(e) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try {
      const out = await api('/budget', {
        method: 'POST',
        body: {
          offers: selectedRefs,
          travelers: +f.travelers,
          start_date: f.start,
          end_date: f.end,
          budget: f.budget ? +f.budget : null,
        },
      });
      setBudgetOut(out);
      setMsg('');
    } catch (x) {
      setMsg(x.message);
    }
  }

  const toggleRef = (ref) => {
    setSelectedRefs((prev) => (prev.includes(ref) ? prev.filter((x) => x !== ref) : [...prev, ref]));
  };

  const todayStr = today();
  const filteredRes = (res.data || []).filter((r) => {
    if (subTab === 'cancelled') return r.statut === 'annulee';
    if (subTab === 'past') return r.statut !== 'annulee' && r.fin < todayStr;
    return r.statut !== 'annulee' && r.fin >= todayStr;
  });

  return (
    <div className="stack-lg">
      <div className="page-head">
        <div>
          <h1>{user.role === 'voyageur' ? 'Mes voyages' : 'Dossiers voyageurs'}</h1>
          <p className="muted">Gérez vos réservations, vos itinéraires et votre budget.</p>
        </div>
        <button className="btn-violet icon-inline" onClick={() => navigate('Destinations')}>
          <Plus size={16} /> <span>Nouvelle réservation</span>
        </button>
      </div>

      <div className="subtabs">
        {[
          ['upcoming', 'À venir'],
          ['past', 'Passés'],
          ['cancelled', 'Annulées'],
          ['itineraries', 'Mon itinéraire'],
          ['budget', 'Budget'],
        ].map(([k, label]) => (
          <button
            key={k}
            type="button"
            className={subTab === k ? 'subtab on' : 'subtab'}
            onClick={() => setSubTab(k)}
          >
            {label}
          </button>
        ))}
      </div>

      {msg && <p className="status-banner" role="status">{msg}</p>}

      {cancelQuote && (
        <div className="card pop row" role="alertdialog" aria-label="Confirmer l'annulation">
          <div style={{ flex: 1 }}>
            <b>Annuler {cancelQuote.ref} ?</b>
            <p className="muted small">
              Frais estimés : {mad(cancelQuote.frais_mad)} · {cancelQuote.regle}
            </p>
          </div>
          <button type="button" className="btn-violet" onClick={confirmCancel}>Confirmer l’annulation</button>
          <button type="button" className="btn-outline" onClick={() => setCancelQuote(null)}>Garder</button>
        </div>
      )}

      {['upcoming', 'past', 'cancelled'].includes(subTab) && (
        <>
          <State q={res} empty="Aucune réservation." />
          {res.data && filteredRes.length === 0 && (
            <p className="empty-state">Aucune réservation dans cet onglet.</p>
          )}
          <div className="stack">
            {filteredRes.map((r) => (
              <div className="res-card" key={r.reference}>
                <DestinationPhoto city={r.destination} className="res-thumb" />
                <div className="res-info">
                  <b>{r.nom}</b>
                  <p className="muted">
                    {r.destination} · {r.debut} → {r.fin} · {r.voyageurs} voyageur(s) · {r.reference}
                  </p>
                </div>
                <em className={`status-pill ${r.statut}`}>{r.statut}</em>
                <b className="line-price">{mad(r.montant_mad)}</b>
                {r.statut !== 'annulee' && (
                  <button className="btn-outline danger" onClick={() => askCancel(r.reference)}>
                    Annuler
                  </button>
                )}
              </div>
            ))}
          </div>
        </>
      )}

      {subTab === 'itineraries' && (
        <div className="stack">
          <State q={it} empty="Aucun itinéraire enregistré. Demandez à l’Assistant IA d’en générer un !" />
          {it.data?.map((i) => {
            const total = i.etapes.reduce((s, e) => s + (e.cout_estime_mad || 0), 0);
            return (
              <div className="itinerary-layout card" key={i.id}>
                <div className="itinerary-main">
                  <div className="itinerary-head">
                    <DestinationPhoto city={i.destination} className="itinerary-cover" />
                    <div>
                      <h3>{i.titre}</h3>
                      <p className="muted">{i.destination} · du {i.debut} au {i.fin}</p>
                      <button type="button" className="btn-violet icon-inline" onClick={() => window.print()}>
                        <Printer size={15} /> <span>Imprimer / PDF</span>
                      </button>
                    </div>
                  </div>

                  <div className="day-list">
                    {i.etapes.map((s, k) => (
                      <div className="day-card" key={k}>
                        <span className="day-num">Jour {s.jour}</span>
                        <div>
                          <b>{s.activite}</b>
                          <p className="muted">{s.duree} · {mad(s.cout_estime_mad)} · {s.source}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <aside className="summary-box">
                  <h4>Résumé du voyage</h4>
                  <div className="summary-row">
                    <span>Coût estimé</span>
                    <b>{mad(total)}</b>
                  </div>
                  <div className="summary-row">
                    <span>Étapes</span>
                    <b>{i.etapes.length}</b>
                  </div>
                  <div className="summary-row">
                    <span>Destination</span>
                    <b>{i.destination}</b>
                  </div>
                </aside>
              </div>
            );
          })}
        </div>
      )}

      {subTab === 'budget' && (
        <div className="card stack-lg">
          <h3>Calculateur de budget voyage</h3>
          <form className="row" onSubmit={computeBudget}>
            <label className="field">
              <span>Début</span>
              <input name="start" type="date" min={todayStr} defaultValue={todayStr} required />
            </label>
            <label className="field">
              <span>Fin</span>
              <input name="end" type="date" min={todayStr} defaultValue={todayStr} required />
            </label>
            <label className="field">
              <span>Voyageurs</span>
              <input name="travelers" type="number" min="1" defaultValue="2" required />
            </label>
            <label className="field">
              <span>Budget cible (MAD)</span>
              <input name="budget" type="number" min="0" defaultValue="9000" />
            </label>
            <button className="btn-violet">Calculer</button>
          </form>

          <div>
            <p className="muted small">Sélectionnez les offres à inclure ({selectedRefs.length} choisie(s)) :</p>
            <div className="type-pills">
              {(allOffers.data || []).slice(0, 12).map((o) => (
                <button
                  key={o.reference}
                  type="button"
                  className={selectedRefs.includes(o.reference) ? 'pill-filter on' : 'pill-filter'}
                  onClick={() => toggleRef(o.reference)}
                >
                  {o.reference} · {o.destination} ({mad(o.prix_mad)})
                </button>
              ))}
            </div>
          </div>

          {budgetOut && (
            <div className="summary-box">
              <div className="summary-row"><span>Total estimé</span><b>{mad(budgetOut.total_mad)}</b></div>
              <div className="summary-row"><span>Par personne</span><b>{mad(budgetOut.par_personne_mad)}</b></div>
              {budgetOut.ecart_mad !== null && (
                <div className="summary-row"><span>Écart vs budget</span><b>{mad(budgetOut.ecart_mad)}</b></div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function Assistant({ user, navigate }) {
  const hist = useData('/conversations');
  const [id, setId] = useState(null);
  const [msgs, setMsgs] = useState([]);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState(null);
  const end = useRef();

  useEffect(() => {
    end.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }, [msgs, busy]);

  const add = (m) => setMsgs((a) => [...a, m]);
  const fail = (x) => add({ role: 'error', content: x.message });

  async function open(c) {
    setPending(null);
    setId(c);
    try {
      setMsgs(c ? await api('/conversations/' + c) : []);
    } catch (x) {
      fail(x);
    }
  }

  async function sendText(message) {
    if (!message.trim() || busy) return;
    setText('');
    add({ role: 'user', content: message });
    setBusy(true);
    setPending(null);
    try {
      const r = await api('/assistant/chat', {
        method: 'POST',
        body: { message, conversation_id: id },
      });
      setId(r.conversation_id);
      setPending(r.pending_action);
      add({ role: 'assistant', content: r.answer, sources: r.sources, tool_calls: r.tool_calls });
      hist.reload();
    } catch (x) {
      fail(x);
    }
    setBusy(false);
  }

  async function decide(d) {
    setBusy(true);
    try {
      const r = await api(`/assistant/actions/${pending.id}/${d}`, { method: 'POST' });
      add({ role: 'assistant', content: r.answer });
      setPending(null);
    } catch (x) {
      fail(x);
    }
    setBusy(false);
  }

  const show = (v) => (typeof v === 'string' ? v : JSON.stringify(v, null, 1));

  return (
    <div className="chat">
      <aside className="card chat-sidebar">
        <button className="btn-violet icon-inline" onClick={() => open(null)}>
          <Plus size={16} /> <span>Nouvelle discussion</span>
        </button>
        <div className="conv-list">
          {hist.data?.map((c) => (
            <button
              key={c.id}
              className={'conv-item' + (c.id === id ? ' on' : '')}
              onClick={() => open(c.id)}
            >
              {c.title}
            </button>
          ))}
        </div>
      </aside>

      <section className="card chat-main">
        <div className="chat-header">
          <img src="/founders.jpg" alt="Marwa et Zeineb" className="bot-badge-photo" />
          <div>
            <h3>Marwa & Zeineb · MarZeitrip</h3>
            <p className="muted small">Posez-nous vos questions, nous organisons votre prochain voyage</p>
          </div>
        </div>

        <div className="feed" aria-live="polite">
          {!msgs.length && (
            <div className="chat-welcome">
              <p className="muted">Choisissez une idée ou écrivez votre propre question :</p>
              <div className="suggest-list">
                {SUGGESTIONS.map((s) => (
                  <button key={s} type="button" className="chip" onClick={() => sendText(s)}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {msgs.map((m, i) => {
            const mentionedCity = m.role === 'assistant' ? extractCityMention(m.content) : null;
            return (
              <div key={i} className={`msg-row ${m.role}`}>
                {m.role === 'assistant' && <img src="/founders.jpg" alt="Marwa et Zeineb" className="msg-avatar photo" />}
                <div className={'bubble ' + m.role}>
                  <div>{m.content}</div>
                  {mentionedCity && (
                    <div className="chat-dest-card">
                      <DestinationPhoto city={mentionedCity} className="chat-dest-img" />
                      <div>
                        <b>{mentionedCity}</b>
                        <button
                          type="button"
                          className="btn-violet sm icon-inline"
                          onClick={() => navigate('Destinations', { query: mentionedCity })}
                        >
                          <span>Voir les détails</span> <ArrowRight size={14} />
                        </button>
                      </div>
                    </div>
                  )}
                  {m.sources?.length > 0 && (
                    <details className="meta-details">
                      <summary>Sources ({m.sources.length})</summary>
                      {m.sources.map((s, k) => (
                        <p key={k}>{show(s)}</p>
                      ))}
                    </details>
                  )}
                  {m.tool_calls?.length > 0 && (
                    <details className="meta-details">
                      <summary>Outils appelés ({m.tool_calls.length})</summary>
                      {m.tool_calls.map((t, k) => (
                        <pre key={k}>{show(t)}</pre>
                      ))}
                    </details>
                  )}
                </div>
                {m.role === 'user' && (
                  <span className="msg-avatar user">{user.full_name?.[0]?.toUpperCase() || 'U'}</span>
                )}
              </div>
            );
          })}

          {busy && (
            <div className="msg-row assistant">
              <img src="/founders.jpg" alt="Marwa et Zeineb" className="msg-avatar photo" />
              <div className="bubble assistant typing-bubble">
                <Plane className="loader" />
                <span>Marwa & Zeineb préparent votre réponse…</span>
              </div>
            </div>
          )}

          {pending && (
            <div className="card pop confirm-box">
              <p><b>Confirmation requise :</b> {pending.summary}</p>
              <div className="row">
                <button className="btn-violet" disabled={busy} onClick={() => decide('confirm')}>Confirmer</button>
                <button className="btn-outline" disabled={busy} onClick={() => decide('reject')}>Refuser</button>
              </div>
            </div>
          )}
          <div ref={end} />
        </div>

        <form className="chat-input" onSubmit={(e) => { e.preventDefault(); sendText(text); }}>
          <input
            aria-label="Message"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Écrivez votre message..."
          />
          <button className="btn-violet" disabled={busy} aria-label="Envoyer"><Send size={17} /></button>
        </form>
      </section>
    </div>
  );
}

export function NotificationsPage({ onUpdated }) {
  const q = useData('/notifications');

  async function markOne(id) {
    await api(`/notifications/${id}/read`, { method: 'POST' });
    q.reload();
    onUpdated?.();
  }

  async function markAll() {
    await api('/notifications/read-all', { method: 'POST' });
    q.reload();
    onUpdated?.();
  }

  const iconFor = (type) => {
    if (type === 'travel_reminder') return <Clock size={18} />;
    if (type === 'reservation_cancelled') return <XCircle size={18} />;
    if (type === 'reservation_modified') return <Pencil size={18} />;
    return <CheckCircle2 size={18} />;
  };

  return (
    <div className="stack-lg">
      <div className="page-head">
        <div>
          <h1>Notifications</h1>
          <p className="muted">Restez informé de l’activité de vos voyages et réservations.</p>
        </div>
        <button className="btn-violet icon-inline" onClick={markAll}>
          <CheckCheck size={16} /> <span>Tout marquer comme lu</span>
        </button>
      </div>

      <State q={q} empty="Aucune notification pour le moment." />
      <div className="stack">
        {q.data?.map((n) => (
          <div key={n.id} className={`notif-card ${n.read ? 'read' : 'unread'}`}>
            <span className={`notif-ico type-${n.type}`}>{iconFor(n.type)}</span>
            <div className="notif-body">
              <b>{n.title}</b>
              <p className="muted">{n.body}</p>
            </div>
            {!n.read && (
              <button className="btn-outline" onClick={() => markOne(n.id)}>
                Marquer lu
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export function Profile({ user }) {
  const pref = useData('/me/preferences');
  const [msg, setMsg] = useState('');

  async function save(e) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try {
      await api('/me/preferences', {
        method: 'PUT',
        body: {
          ...pref.data,
          pace: f.pace,
          accessibility: f.accessibility,
          budget: f.budget ? +f.budget : null,
          interests: f.interests.split(',').map((s) => s.trim()).filter(Boolean),
        },
      });
      setMsg('Modifications enregistrées.');
      pref.reload();
    } catch (x) {
      setMsg(x.message);
    }
  }

  const p = pref.data;
  return (
    <div className="stack-lg">
      <div className="page-head">
        <div>
          <h1>Mon Profil</h1>
          <p className="muted">Gérez vos informations et vos préférences de voyage.</p>
        </div>
      </div>

      <div className="profile-grid">
        <div className="card profile-card">
          <div className="profile-avatar-box">
            <div className="profile-avatar">{user.full_name?.[0]?.toUpperCase() || 'M'}</div>
            <b>{user.full_name}</b>
            <span className="tag">{user.role}</span>
            <small className="muted">{user.email}</small>
          </div>

          <State q={pref} />
          {p && (
            <form className="profile-form" onSubmit={save}>
              <label className="field">
                <span>Centres d’intérêt</span>
                <input name="interests" defaultValue={p.interests.join(', ')} />
              </label>
              <label className="field">
                <span>Rythme de voyage</span>
                <select name="pace" defaultValue={p.pace}>
                  <option>calme</option>
                  <option>modéré</option>
                  <option>intense</option>
                </select>
              </label>
              <label className="field">
                <span>Budget cible (MAD)</span>
                <input name="budget" type="number" min="0" defaultValue={p.budget ?? ''} />
              </label>
              <label className="field">
                <span>Accessibilité</span>
                <input name="accessibility" defaultValue={p.accessibility} placeholder="Aucune contrainte particulière" />
              </label>
              <div className="row">
                <button className="btn-violet">Enregistrer</button>
                {msg && <span className="status-ok" role="status">{msg}</span>}
              </div>
            </form>
          )}
        </div>

        <div className="profile-visual card">
          <DestinationPhoto city="Casablanca" country="Morocco" className="profile-visual-img" />
          <div className="profile-visual-caption">
            <b>MarZeitrip</b>
            <span className="muted">Fuseau horaire : Africa/Casablanca</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Documents() {
  const q = useData('/documents');
  const [msg, setMsg] = useState('');

  async function run(path, body) {
    setMsg('Indexation en cours…');
    try {
      await api(path, { method: 'POST', body });
      setMsg('Index mis à jour.');
      q.reload();
    } catch (x) {
      setMsg(x.message);
    }
  }

  return (
    <div className="stack-lg">
      <div className="page-head">
        <div>
          <h1>Documents RAG</h1>
          <p className="muted">Importez des guides touristiques pour enrichir l’assistant.</p>
        </div>
      </div>

      <div className="card row">
        <label className="field">
          <span>Importer (PDF, DOCX, TXT, MD)</span>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              const f = new FormData();
              f.append('file', file);
              run('/documents', f);
            }}
          />
        </label>
        <button className="btn-violet icon-inline" onClick={() => run('/documents/reindex')}>
          <RefreshCw size={15} /> <span>Réindexer</span>
        </button>
      </div>

      {msg && <p className="status-banner" role="status">{msg}</p>}
      <State q={q} empty="Aucun document indexé." />
      <div className="stack">
        {q.data?.map((d) => (
          <div className="line" key={d.id}>
            <b>{d.filename}</b>
            <span className="tag">{d.chunks} fragments</span>
          </div>
        ))}
      </div>
    </div>
  );
}
